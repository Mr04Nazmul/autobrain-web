"""Offline tests for browser_core.resolve_target — no browser, no network.
Run from repo root: python -m unittest discover -s tests -v
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from browser_core import is_url_like, make_search_url, resolve_target


class TestResolveTarget(unittest.TestCase):
    def test_full_url_passthrough(self):
        self.assertEqual(resolve_target("https://example.com/page"), "https://example.com/page")

    def test_bare_domain_gets_https(self):
        self.assertEqual(resolve_target("facebook.com"), "https://facebook.com")

    def test_domain_with_path(self):
        self.assertEqual(resolve_target("x.com/login"), "https://x.com/login")

    def test_words_become_search(self):
        self.assertEqual(
            resolve_target("best airdrop 2026"),
            "https://www.google.com/search?q=best+airdrop+2026",
        )

    def test_empty_is_blank(self):
        self.assertEqual(resolve_target("   "), "about:blank")

    def test_url_like(self):
        self.assertTrue(is_url_like("gmail.com"))
        self.assertFalse(is_url_like("amar gmail kholo"))


if __name__ == "__main__":
    unittest.main()
