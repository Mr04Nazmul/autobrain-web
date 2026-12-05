#!/usr/bin/env python3
"""
AutoBrain Brain core — record once, repeat on its own. Pure stdlib logic.

A SKILL is one demonstrated task, saved as JSON:

  {
    "name": "daily check-in",
    "steps": [
      {"action": "goto",  "text": "{site}"},
      {"action": "click", "x": 450, "y": 200},
      {"action": "type",  "text": "{username}"},
      {"action": "key",   "key": "Enter"},
      {"action": "otp",   "sender": "example.com"},
      {"action": "review"},
      {"action": "expect","text": "Check-in complete"}
    ]
  }

Step actions: goto, click, type, key, scroll, wait, otp, review, expect.
{text} placeholders are VARIABLES — the parts that change between repeats.
list_variables() finds them, fill_steps() substitutes real values, and a
missing value is an error, never a guess.

BrainRunner executes filled steps against a DRIVER (anything with the
methods used below — the real one wraps the website panel's Playwright
page; tests use a fake). Rules the runner never breaks:
  - "expect" checks the page really contains the expected text; if not,
    the run STOPS and reports the failed step. No invented new path.
  - "review" pauses for a human approval callback; no approval within
    the callback's own rules = the run stops.
  - "otp" asks the injected code-provider (the Gmail OTP collector in
    production) and types the code; no code = stop and report.
Every run returns a log: completed / stopped / failed + per-step lines.
"""

import json
import re
import time
from pathlib import Path

VAR_RE = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")
ACTIONS = {"goto", "click", "type", "key", "scroll", "wait", "otp", "review", "expect"}


class BrainError(Exception):
    pass


def validate_skill(skill: dict) -> dict:
    if not isinstance(skill, dict) or not str(skill.get("name", "")).strip():
        raise BrainError("Skill needs a name")
    steps = skill.get("steps")
    if not isinstance(steps, list) or not steps:
        raise BrainError("Skill needs at least one step")
    if len(steps) > 100:
        raise BrainError("Skill too long (max 100 steps)")
    for i, step in enumerate(steps):
        if not isinstance(step, dict) or step.get("action") not in ACTIONS:
            raise BrainError(f"Step {i + 1}: unknown action {step.get('action')!r}")
        if step["action"] in ("goto", "type", "expect") and not str(step.get("text", "")).strip():
            raise BrainError(f"Step {i + 1}: {step['action']} needs text")
        if step["action"] == "click" and ("x" not in step or "y" not in step):
            raise BrainError(f"Step {i + 1}: click needs x and y")
    return skill


def list_variables(skill: dict) -> list[str]:
    found: list[str] = []
    for step in skill["steps"]:
        for value in step.values():
            if isinstance(value, str):
                for name in VAR_RE.findall(value):
                    if name not in found:
                        found.append(name)
    return found


def fill_steps(skill: dict, values: dict) -> list[dict]:
    missing = [v for v in list_variables(skill) if v not in values]
    if missing:
        raise BrainError("Missing values for: " + ", ".join(missing))
    filled = []
    for step in skill["steps"]:
        new = {}
        for k, v in step.items():
            new[k] = VAR_RE.sub(lambda m: str(values[m.group(1)]), v) if isinstance(v, str) else v
        filled.append(new)
    return filled


def save_skill(skill: dict, path) -> Path:
    validate_skill(skill)
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(skill, indent=2, ensure_ascii=False), encoding="utf-8")
    return p


def load_skill(path) -> dict:
    return validate_skill(json.loads(Path(path).read_text(encoding="utf-8")))


class BrainRunner:
    """Executes filled steps against a driver, verifying as it goes.

    Driver protocol (all may be plain or async-free simple calls):
      goto(text), click(x, y), type(text), key(key), scroll(dy),
      page_text() -> str
    Callbacks:
      code_provider(sender: str) -> str | None   (OTP collector)
      approver(step_index: int, step: dict) -> bool  (manual review)
      sleeper(seconds) for wait steps (injectable for tests)
    """

    def __init__(self, driver, code_provider=None, approver=None, sleeper=time.sleep):
        self.driver = driver
        self.code_provider = code_provider
        self.approver = approver
        self.sleeper = sleeper

    def run(self, skill: dict, values: dict | None = None) -> dict:
        values = values or {}
        log: list[str] = []
        try:
            steps = fill_steps(validate_skill(skill), values)
        except BrainError as e:
            return {"status": "failed", "log": [str(e)]}
        for i, step in enumerate(steps):
            label = f"Step {i + 1}/{len(steps)} {step['action']}"
            try:
                note = self._do(step)
            except Exception as e:
                log.append(f"{label}: FAILED ({e})")
                return {"status": "failed", "log": log}
            if note == "STOP":
                log.append(f"{label}: stopped by review/no-code")
                return {"status": "stopped", "log": log}
            log.append(f"{label}: ok" + (f" ({note})" if note else ""))
        return {"status": "completed", "log": log}

    def _do(self, step: dict) -> str | None:
        action = step["action"]
        d = self.driver
        if action == "goto":
            d.goto(step["text"])
        elif action == "click":
            d.click(step["x"], step["y"])
        elif action == "type":
            d.type(step["text"])
        elif action == "key":
            d.key(step.get("key", "Enter"))
        elif action == "scroll":
            d.scroll(step.get("dy", 300))
        elif action == "wait":
            self.sleeper(float(step.get("seconds", 1)))
        elif action == "expect":
            text = d.page_text()
            if step["text"] not in text:
                raise BrainError(f"expected text not found: {step['text']!r}")
            return "verified"
        elif action == "otp":
            if not self.code_provider:
                return "STOP"
            code = self.code_provider(str(step.get("sender", "")))
            if not code:
                return "STOP"
            d.type(str(code))
            return "code entered"
        elif action == "review":
            if not self.approver or not self.approver(step):
                return "STOP"
            return "approved"
        return None

    def run_repeat(self, skill: dict, values_list: list[dict]) -> list[dict]:
        """The 'bar bar' part: same demonstrated task, many value sets."""
        return [self.run(skill, values) for values in values_list]
