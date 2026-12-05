# AI Brain — record once, repeat on its own (BUILT)

Status: brain core built and offline-tested. Live repetition needs a
machine with Chromium installed (same limit as the panel).

## Parts

- `brain_core.py` — the brain itself (pure Python, no dependencies):
  skills, variables, the runner, run logging.
- `browser_brain.py` — wires the brain to the real persistent browser
  (same profile as the panel = same one-time Gmail login) and to the
  OTP collector.
- `examples/daily-checkin.skill.json` — an example demonstrated task.
- `tests/test_brain_core.py` — offline end-to-end tests with a fake
  driver: full run, OTP typing, repeat x3, stop conditions.

## How "show once, repeat forever" works

1. **Demonstrate once** — do the task in the website panel; save the
   steps as a skill JSON. Mark the changing parts as `{variables}`
   (site, username, amount — whatever differs next time).
2. **Repeat** — give only the new values:
   ```bash
   python browser_brain.py run examples/daily-checkin.skill.json \
     --values '{"site": "example.com", "username": "nazmul"}'
   ```
   Or many repeats at once with `--values-list values.json`
   (a JSON list of value sets) — the brain runs the task once per set,
   by itself.
3. **Verification built in** — `expect` steps check the page really
   shows the expected result text. Page changed / result missing =
   the run stops and reports the exact step. The brain never invents
   a new path.
4. **OTP + review inside a repeat** — an `otp` step fetches a fresh
   code from the owner's own Gmail via `otp_collector.py` and types it;
   a `review` step pauses for a human yes/no. No code or no approval =
   the run stops there, safely.

## Step actions

`goto` (URL or search words) · `click` (x, y) · `type` · `key` ·
`scroll` · `wait` · `otp` (sender filter) · `review` · `expect`
(success text that must appear).

## Limits that stay

- Codes are read only from the owner's own mailbox; no automating
  account registration or verification challenges on external sites —
  the review gate is where a human stays in charge.
- A drifted page stops the run; re-demonstrate the task to update
  the skill.
