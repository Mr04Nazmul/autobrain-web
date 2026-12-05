"""Offline tests for otp_collector.extract_code — no login, no network.
Run: python -m unittest discover -s tests -v  (from the repo root,
with otp_collector.py on the path) or: python tests/test_otp_extract.py
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from otp_collector import extract_code


class TestExtractCode(unittest.TestCase):
    def test_plain_six_digit(self):
        self.assertEqual(
            extract_code("Your verification code", "Your code is 482913. It expires in 10 minutes."),
            "482913",
        )

    def test_hinted_otp(self):
        self.assertEqual(
            extract_code("Asentum login", "OTP: 991204 — do not share it with anyone."),
            "991204",
        )

    def test_alphanumeric_code(self):
        self.assertEqual(
            extract_code("Security code", "Use code AB3-9KQ2 to verify your account."),
            "AB3-9KQ2",
        )

    def test_order_number_is_not_a_code(self):
        self.assertIsNone(
            extract_code("Order shipped", "Your order #123456 was shipped on 2026-05-01.")
        )

    def test_year_is_not_a_code(self):
        self.assertIsNone(
            extract_code("Welcome!", "Thanks for joining in 2025, we are happy to see you.")
        )


if __name__ == "__main__":
    unittest.main()
