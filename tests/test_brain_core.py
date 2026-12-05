"""Offline end-to-end tests for the AutoBrain brain — fake driver, no browser.
Demonstrates: record once (a skill), repeat many times with new values,
OTP step, review gate, and stop-on-failed-expect.
Run from repo root: python -m unittest discover -s tests -v
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from brain_core import BrainError, BrainRunner, fill_steps, list_variables, validate_skill

SKILL = {
    "name": "daily check-in",
    "steps": [
        {"action": "goto", "text": "{site}"},
        {"action": "type", "text": "{username}"},
        {"action": "key", "key": "Enter"},
        {"action": "otp", "sender": "example.com"},
        {"action": "review"},
        {"action": "expect", "text": "Check-in complete"},
    ],
}


class FakeDriver:
    def __init__(self, page="Welcome — Check-in complete"):
        self.calls = []
        self._page = page

    def goto(self, text): self.calls.append(("goto", text))
    def click(self, x, y): self.calls.append(("click", x, y))
    def type(self, text): self.calls.append(("type", text))
    def key(self, key): self.calls.append(("key", key))
    def scroll(self, dy): self.calls.append(("scroll", dy))
    def page_text(self): return self._page


class TestBrain(unittest.TestCase):
    def test_variables_found(self):
        self.assertEqual(list_variables(SKILL), ["site", "username"])

    def test_missing_value_is_error_not_guess(self):
        with self.assertRaises(BrainError):
            fill_steps(SKILL, {"site": "x.com"})

    def test_unknown_action_rejected(self):
        bad = {"name": "x", "steps": [{"action": "hack", "text": "y"}]}
        with self.assertRaises(BrainError):
            validate_skill(bad)

    def test_full_run_with_otp_and_review(self):
        d = FakeDriver()
        r = BrainRunner(d, code_provider=lambda sender: "482913",
                        approver=lambda step: True, sleeper=lambda s: None)
        out = r.run(SKILL, {"site": "example.com", "username": "nazmul"})
        self.assertEqual(out["status"], "completed")
        self.assertIn(("goto", "example.com"), d.calls)
        self.assertIn(("type", "482913"), d.calls)  # OTP typed by the brain

    def test_repeat_many_times(self):
        d = FakeDriver()
        r = BrainRunner(d, code_provider=lambda s: "111111",
                        approver=lambda step: True, sleeper=lambda s: None)
        outs = r.run_repeat(SKILL, [
            {"site": "a.com", "username": "u1"},
            {"site": "b.com", "username": "u2"},
            {"site": "c.com", "username": "u3"},
        ])
        self.assertEqual([o["status"] for o in outs], ["completed"] * 3)

    def test_expect_failure_stops_run(self):
        d = FakeDriver(page="Something else entirely")
        r = BrainRunner(d, code_provider=lambda s: "111111",
                        approver=lambda step: True, sleeper=lambda s: None)
        out = r.run(SKILL, {"site": "a.com", "username": "u1"})
        self.assertEqual(out["status"], "failed")

    def test_review_not_approved_stops(self):
        d = FakeDriver()
        r = BrainRunner(d, code_provider=lambda s: "111111",
                        approver=lambda step: False, sleeper=lambda s: None)
        out = r.run(SKILL, {"site": "a.com", "username": "u1"})
        self.assertEqual(out["status"], "stopped")

    def test_no_code_stops(self):
        d = FakeDriver()
        r = BrainRunner(d, code_provider=lambda s: None,
                        approver=lambda step: True, sleeper=lambda s: None)
        out = r.run(SKILL, {"site": "a.com", "username": "u1"})
        self.assertEqual(out["status"], "stopped")


if __name__ == "__main__":
    unittest.main()
