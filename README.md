# AutoBrain AI

Show a task **once** — AutoBrain repeats it on its own, again and again.

**Website:** https://mr04nazmul.github.io/autobrain-web/
**Run it:** open this repo in GitHub Codespaces (Code → Codespaces →
Create), then in the terminal:

```bash
pip install -r requirements.txt
python -m playwright install chromium
python browser_panel.py     # open forwarded port 8001
```

## What's inside

| Part | File | What it does |
|---|---|---|
| Website panel | `browser_panel.py` + `browser_core.py` | A real browser inside AutoBrain: open any site, search, click/type. One-time Gmail login persists in the saved profile. |
| OTP collector | `otp_collector.py` | Reads verification codes from your own Gmail (read-only IMAP, App Password in a local `.env`). |
| AI Brain | `brain_core.py` + `browser_brain.py` | Record a task once as a skill with `{variables}`; the brain repeats it with new values, verifying every step, stopping safely on any mismatch. |
| Identity vars | `identity_vars.py` + `make_values.py` | Username varies per repeat (base, base1, base2…); your real DOB is auto-filled unchanged — never invented. |

Docs: `START_HERE.md` · `BROWSER_PANEL.md` · `BRAIN.md` ·
`OTP_INTEGRATION.md` · `IDENTITY_VARS.md`

Tests (offline, no browser needed): `python -m unittest discover -s tests -v`
