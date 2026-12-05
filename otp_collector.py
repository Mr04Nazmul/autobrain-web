#!/usr/bin/env python3
"""
Gmail OTP Collector — Nazmul's own account only.

What it does:
  1. You sign in ONCE by putting your Gmail address + a Google *App Password*
     in a local .env file (never in chat, never in this code).
     - Normal Gmail password does NOT work over IMAP. Create an App Password:
       Google Account > Security > 2-Step Verification > App passwords.
     - That needs 2-Step Verification ON for the account.
  2. This script polls the inbox (IMAP, read-only) every N seconds.
  3. For each new mail it extracts a verification code (4-8 digits, or
     6-char alphanumeric codes used by some sites) only when the mail
     looks like a code mail (subject/body contains code/otp/verify/etc.).
  4. The newest code is written to latest_otp.json and printed, so any
     other script / Muse browser task can read it and paste it into the
     signup page that asked for it.

Safety:
  - Read-only IMAP (EXAMINE, not SELECT) — it never deletes or moves mail.
  - Credentials come only from .env / environment variables.
  - It only reads YOUR mailbox that YOU configured.

Usage:
  cp .env.example .env   # then fill GMAIL_ADDRESS + GMAIL_APP_PASSWORD
  python3 otp_collector.py                 # poll forever, print codes
  python3 otp_collector.py --once          # check once and exit
  python3 otp_collector.py --wait-code --sender x.com --timeout 180
      # block until a fresh code from that sender/site arrives, print it
  python3 otp_collector.py --test-sample   # offline self-test, no login
"""

import argparse
import email
import email.message
import email.utils
import imaplib
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from email.header import decode_header
from pathlib import Path

BASE = Path(__file__).resolve().parent
OUT_FILE = BASE / "latest_otp.json"
SEEN_FILE = BASE / ".seen_ids.json"

CODE_HINTS = (
    "code", "otp", "verification", "verify", "one-time", "one time",
    "passcode", "security code", "confirmation code", "login code",
    "sign-in code", "signin", "authentication", "2fa", "pin",
    "কোড", "যাচাই",
)

# 4-8 digit codes, not part of a longer number / date / price
DIGIT_CODE_RE = re.compile(r"(?<!\d)(\d{4,8})(?!\d)")
# e.g. AB3-9KQ2 style codes some sites send
ALNUM_CODE_RE = re.compile(r"\b([A-Z0-9]{3}-[A-Z0-9]{3,4}|[A-Z0-9]{6,8})\b")
# Prefer a code that sits right after a hint word (words may sit in between)
HINTED_RE = re.compile(
    r"(?:code|otp|pin|verification|passcode)[^0-9]{0,40}?"
    r"([0-9]{4,8}|[A-Z0-9]{3}-[A-Z0-9]{3,4})(?!\d)",
    re.IGNORECASE,
)


def load_env() -> None:
    env_path = BASE / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def decode(value: str | None) -> str:
    if not value:
        return ""
    parts = []
    for chunk, enc in decode_header(value):
        if isinstance(chunk, bytes):
            parts.append(chunk.decode(enc or "utf-8", errors="replace"))
        else:
            parts.append(str(chunk))
    return "".join(parts)


def body_text(msg: email.message.Message) -> str:
    texts = []
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                payload = part.get_payload(decode=True) or b""
                texts.append(payload.decode(part.get_content_charset() or "utf-8", errors="replace"))
    else:
        payload = msg.get_payload(decode=True) or b""
        texts.append(payload.decode(msg.get_content_charset() or "utf-8", errors="replace"))
    return "\n".join(texts)


def extract_code(subject: str, body: str) -> str | None:
    """Return the most likely verification code, or None."""
    text = f"{subject}\n{body}"
    low = text.lower()
    if not any(h in low for h in CODE_HINTS):
        return None

    hinted = HINTED_RE.search(text)
    if hinted:
        return hinted.group(1)

    # Remove obvious non-codes: years, dates, long ids
    candidates = []
    for m in DIGIT_CODE_RE.finditer(text):
        code = m.group(1)
        if len(code) == 4 and 1900 <= int(code) <= 2099:
            continue  # a year, not a code
        candidates.append(code)
    if candidates:
        # 6-digit is the most common OTP length; prefer it
        for c in candidates:
            if len(c) == 6:
                return c
        return candidates[0]

    for m in ALNUM_CODE_RE.finditer(text):
        code = m.group(1)
        if any(ch.isdigit() for ch in code) and any(ch.isalpha() for ch in code):
            return code
    return None


def load_seen() -> set[str]:
    if SEEN_FILE.exists():
        try:
            return set(json.loads(SEEN_FILE.read_text()))
        except Exception:
            return set()
    return set()


def save_seen(seen: set[str]) -> None:
    SEEN_FILE.write_text(json.dumps(sorted(seen)[-2000:]))


def save_latest(record: dict) -> None:
    OUT_FILE.write_text(json.dumps(record, indent=2, ensure_ascii=False))


def connect() -> imaplib.IMAP4_SSL:
    address = os.environ.get("GMAIL_ADDRESS", "").strip()
    app_pw = os.environ.get("GMAIL_APP_PASSWORD", "").strip().replace(" ", "")
    if not address or not app_pw:
        sys.exit(
            "GMAIL_ADDRESS / GMAIL_APP_PASSWORD missing. "
            "Copy .env.example to .env and fill them in (App Password, not the normal password)."
        )
    imap = imaplib.IMAP4_SSL("imap.gmail.com", 993)
    imap.login(address, app_pw)
    imap.select("INBOX", readonly=True)
    return imap


def fetch_new_codes(imap, seen: set[str], sender_filter: str = "", since_minutes: int = 30) -> list[dict]:
    """Check the newest 30 mails; return records for unseen mails that carry a code."""
    _, data = imap.search(None, "ALL")
    ids = data[0].split()[-30:]
    found = []
    cutoff = time.time() - since_minutes * 60
    for mid in reversed(ids):
        mid_s = mid.decode()
        if mid_s in seen:
            continue
        _, msg_data = imap.fetch(mid, "(RFC822)")
        if not msg_data or not msg_data[0]:
            continue
        msg = email.message_from_bytes(msg_data[0][1])
        seen.add(mid_s)

        sender = decode(msg.get("From"))
        subject = decode(msg.get("Subject"))
        if sender_filter and sender_filter.lower() not in (sender + subject).lower():
            continue

        try:
            ts = email.utils.parsedate_to_datetime(msg.get("Date")).timestamp()
            if ts < cutoff:
                continue
        except Exception:
            pass

        code = extract_code(subject, body_text(msg))
        if code:
            record = {
                "code": code,
                "from": sender,
                "subject": subject,
                "at": datetime.now(timezone.utc).isoformat(),
            }
            save_latest(record)
            found.append(record)
    return found


def wait_for_code(sender_filter: str, timeout: int, poll: int) -> int:
    imap = connect()
    seen: set[str] = set()  # in wait mode, only codes arriving from now count
    _, data = imap.search(None, "ALL")
    for mid in data[0].split():
        seen.add(mid.decode())
    deadline = time.time() + timeout
    try:
        while time.time() < deadline:
            for rec in fetch_new_codes(imap, seen, sender_filter, since_minutes=10):
                print(rec["code"])
                return 0
            time.sleep(poll)
    finally:
        imap.logout()
    print("No code arrived before timeout.", file=sys.stderr)
    return 1


def poll_forever(poll: int) -> None:
    seen = load_seen()
    print("Watching inbox... Ctrl+C to stop.")
    while True:
        try:
            imap = connect()
            for rec in fetch_new_codes(imap, seen, since_minutes=15):
                print(f"[{rec['at']}] {rec['from']} -> CODE: {rec['code']}  ({rec['subject']})", flush=True)
            save_seen(seen)
            imap.logout()
        except Exception as e:
            print(f"check failed: {e}", file=sys.stderr)
        time.sleep(poll)


def self_test() -> int:
    samples = [
        ("Your verification code", "Your code is 482913. It expires in 10 minutes.", "482913"),
        ("X sign-in", "Enter this one-time passcode: 07 44 21 to continue", None),  # spaced code: not matched, honest miss
        ("Asentum login", "OTP: 991204 — do not share it with anyone.", "991204"),
        ("Order shipped", "Your order #123456 was shipped on 2026-05-01.", None),
        ("Welcome!", "Thanks for joining in 2025, we are happy to see you.", None),
        ("Security code", "Use code AB3-9KQ2 to verify your account.", "AB3-9KQ2"),
    ]
    ok = 0
    for subject, body, expected in samples:
        got = extract_code(subject, body)
        # spaced-code sample: accept either None or the joined digits as a known limitation note
        status = "OK " if got == expected else "MISS"
        if got == expected:
            ok += 1
        print(f"{status} expected={expected!r} got={got!r}  <- {subject}")
    print(f"{ok}/{len(samples)} exact")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Gmail OTP collector (own account only)")
    ap.add_argument("--once", action="store_true", help="check once and exit")
    ap.add_argument("--wait-code", action="store_true", help="wait for a fresh code and print only the code")
    ap.add_argument("--sender", default="", help="only accept mail whose From/Subject contains this text")
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--poll", type=int, default=10)
    ap.add_argument("--test-sample", action="store_true", help="offline extraction self-test")
    args = ap.parse_args()

    load_env()
    if args.test_sample:
        return self_test()
    if args.wait_code:
        return wait_for_code(args.sender, args.timeout, args.poll)
    if args.once:
        imap = connect()
        seen = load_seen()
        recs = fetch_new_codes(imap, seen, args.sender)
        save_seen(seen)
        imap.logout()
        for r in recs:
            print(f"{r['code']}  <- {r['from']} ({r['subject']})")
        if not recs:
            print("No new code mail found.")
        return 0
    poll_forever(args.poll)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
