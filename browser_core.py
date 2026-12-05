#!/usr/bin/env python3
"""
Browser core for AutoBrain's website panel — pure logic, no dependencies.

The address bar accepts three kinds of input:
  - a full URL          "https://example.com/page"  -> opened as-is
  - a bare domain       "facebook.com" / "x.com/login" -> https:// added
  - anything else       "best airdrop 2026"         -> a web search
"""

import re
from urllib.parse import quote_plus

SEARCH_URL = "https://www.google.com/search?q={q}"

_URL_RE = re.compile(r"^https?://", re.IGNORECASE)
_DOMAIN_RE = re.compile(
    r"^[\w-]+(\.[\w-]+)+(:\d+)?([/?#]\S*)?$"
)  # something.tld, optionally with port/path


def is_url_like(text: str) -> bool:
    text = text.strip()
    if not text or " " in text:
        return False
    if _URL_RE.match(text):
        return True
    return bool(_DOMAIN_RE.match(text))


def make_search_url(query: str) -> str:
    return SEARCH_URL.format(q=quote_plus(query.strip()))


def resolve_target(text: str) -> str:
    """Turn address-bar input into the URL to open."""
    text = (text or "").strip()
    if not text:
        return "about:blank"
    if _URL_RE.match(text):
        return text
    if is_url_like(text):
        return "https://" + text
    return make_search_url(text)
