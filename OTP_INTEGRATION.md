# OTP Collector — AutoBrain integration

`otp_collector.py` is added to AutoBrain AI as a **server-side, owner-only
module**. It is deliberately separate from the browser workflow engine:

- AutoBrain's Chromium context still blocks all network requests and only
  runs the bundled demo form. That restriction is unchanged.
- The OTP collector never runs inside the browser. It runs on the server,
  reads the **owner's own Gmail inbox** over read-only IMAP, extracts a
  verification code, and writes it to `latest_otp.json`.
- A human (or Muse, on the owner's instruction) reads that code and
  approves it at AutoBrain's existing **manual review** checkpoint.
  The collector does not auto-submit codes to any external site and does
  not automate account registration or verification challenges.

## One-time setup (owner only)

1. Turn ON 2-Step Verification on the Gmail account.
2. Create a Google **App Password** (Security > App passwords).
   The normal Gmail password does not work over IMAP.
3. Create `.env` next to `otp_collector.py` (see `.env.example` pattern):

```
GMAIL_ADDRESS=your-own@gmail.com
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx
```

Never commit `.env` — it is listed in `.gitignore` expectations and must
stay local. Never share the App Password in chat.

## Use

```bash
python3 otp_collector.py --test-sample     # offline extraction test
python3 otp_collector.py --once            # one inbox check
python3 otp_collector.py --wait-code --sender example.com --timeout 180
python3 otp_collector.py                   # poll continuously
```

As a library (for a future local endpoint or the review step):

```python
from otp_collector import extract_code, fetch_new_codes, connect
code = extract_code(subject, body)   # pure function, fully testable offline
```

## Flow inside AutoBrain

1. A workflow reaches the existing `review` step and pauses
   (`awaiting_review`).
2. The operator triggers a code mail to their own inbox from a service
   they are signing in to themselves.
3. `otp_collector.py` polls the inbox and saves the newest code to
   `latest_otp.json`.
4. The operator reads the code, types it where it belongs, and presses
   **Approve demo review** to continue the workflow.

## Tests

`tests/test_otp_extract.py` covers extraction offline — no login, no
network: normal 6-digit codes, hinted codes, alphanumeric codes, and
false positives (order numbers, years).
