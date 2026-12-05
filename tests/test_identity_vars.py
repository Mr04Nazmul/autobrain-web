"""Offline tests for identity_vars. Dummy DOB used here is a test fixture
only — production runs use the owner's real DOB via OWNER_DOB/--dob.
Run from repo root: python -m unittest discover -s tests -v
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from identity_vars import build_repeat_values, username_sequence

TEST_DOB = "2000-01-01"  # fixture, not a real person's DOB


class TestIdentityVars(unittest.TestCase):
    def test_username_changes_every_repeat(self):
        self.assertEqual(
            username_sequence("nazmulairdrop", 4),
            ["nazmulairdrop", "nazmulairdrop1", "nazmulairdrop2", "nazmulairdrop3"],
        )

    def test_sequence_is_deterministic(self):
        self.assertEqual(username_sequence("abc", 3), username_sequence("abc", 3))

    def test_dob_same_in_every_repeat(self):
        out = build_repeat_values({"site": "x.com"}, 3,
                                  username_base="nazmulairdrop", dob=TEST_DOB)
        self.assertEqual([v["dob"] for v in out], [TEST_DOB] * 3)
        self.assertEqual([v["username"] for v in out],
                         ["nazmulairdrop", "nazmulairdrop1", "nazmulairdrop2"])
        self.assertTrue(all(v["site"] == "x.com" for v in out))

    def test_bad_base_rejected(self):
        with self.assertRaises(ValueError):
            username_sequence("bad name!", 2)


if __name__ == "__main__":
    unittest.main()
