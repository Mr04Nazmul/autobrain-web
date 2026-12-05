#!/usr/bin/env python3
"""
AutoBrain Brain — real-browser wiring for brain_core.

Connects BrainRunner to the website panel's persistent Chromium profile
(same profile as browser_panel.py, so the one-time Gmail login is
shared) and to the Gmail OTP collector.

  python browser_brain.py run examples/daily-checkin.skill.json \
      --values '{"site": "example.com", "username": "nazmul"}' --repeat 1

  python browser_brain.py run skill.json --values-list values.json
      # values.json = [{"site": ...}, {"site": ...}] — repeats the task
      # once per entry, on its own.

Review steps: in this CLI wiring a review step asks on the terminal
("Approve? y/n"). No answer / anything but y = the run stops there.
OTP steps: otp_collector.wait-style polling of the owner's inbox
(--once checks are used in a small loop until the timeout).

Needs: pip install -r requirements.txt + python -m playwright install chromium
Same honest limit as the panel: a machine with Chromium installed is
required; this file is not a demo — it drives the real persistent browser.
"""

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from brain_core import BrainRunner, load_skill  # noqa: E402
from browser_core import resolve_target  # noqa: E402


class PanelDriver:
    """BrainRunner driver over a Playwright page (sync-style facade)."""

    def __init__(self, page, loop):
        self.page = page
        self.loop = loop

    def _run(self, coro):
        return asyncio.run_coroutine_threadsafe(coro, self.loop).result()

    def goto(self, text):
        self._run(self.page.goto(resolve_target(text), timeout=30000, wait_until="domcontentloaded"))

    def click(self, x, y):
        self._run(self.page.mouse.click(float(x), float(y)))

    def type(self, text):
        self._run(self.page.keyboard.type(str(text), delay=30))

    def key(self, key):
        self._run(self.page.keyboard.press(str(key)))

    def scroll(self, dy):
        self._run(self.page.mouse.wheel(0, float(dy)))

    def page_text(self):
        return self._run(self.page.evaluate("() => document.body ? document.body.innerText : ''"))


def make_code_provider(timeout: int = 120):
    """OTP via the collector module: poll the owner's inbox for a fresh code."""
    def provider(sender: str):
        try:
            import otp_collector
            otp_collector.load_env()
            deadline = time.time() + timeout
            seen = otp_collector.load_seen()
            while time.time() < deadline:
                imap = otp_collector.connect()
                recs = otp_collector.fetch_new_codes(imap, seen, sender_filter=sender, since_minutes=10)
                otp_collector.save_seen(seen)
                imap.logout()
                if recs:
                    return recs[0]["code"]
                time.sleep(8)
        except SystemExit:
            return None
        except Exception:
            return None
        return None
    return provider


def terminal_approver(step) -> bool:
    try:
        return input("Review step — approve this run? [y/N] ").strip().lower() == "y"
    except EOFError:
        return False


async def amain(args) -> int:
    from playwright.async_api import async_playwright

    skill = load_skill(args.skill)
    if args.values_list:
        values_list = json.loads(Path(args.values_list).read_text(encoding="utf-8"))
    else:
        one = json.loads(args.values or "{}")
        values_list = [one] * max(1, args.repeat)

    profile = str(Path(__file__).resolve().parent / "data" / "browser_profile")
    Path(profile).mkdir(parents=True, exist_ok=True)
    loop = asyncio.get_running_loop()
    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(profile, headless=True, viewport={"width": 900, "height": 560})
        page = context.pages[0] if context.pages else await context.new_page()
        driver = PanelDriver(page, loop)
        runner = BrainRunner(driver, code_provider=make_code_provider(), approver=terminal_approver)
        # BrainRunner is synchronous and the driver bridges back into this
        # loop from a worker thread, so run it off the event loop thread.
        results = await asyncio.to_thread(runner.run_repeat, skill, values_list)
        await context.close()
    for i, r in enumerate(results, 1):
        print(f"--- run {i}: {r['status']}")
        for line in r["log"]:
            print("   ", line)
    return 0 if all(r["status"] == "completed" for r in results) else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="AutoBrain brain — repeat a demonstrated task")
    sub = ap.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run")
    run.add_argument("skill")
    run.add_argument("--values", default="{}")
    run.add_argument("--values-list")
    run.add_argument("--repeat", type=int, default=1)
    args = ap.parse_args()
    if args.cmd == "run":
        return asyncio.run(amain(args))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
