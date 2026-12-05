# AI Brain — roadmap (planned, not yet built)

Goal (owner, 2026-12-05): show a task **once**, and AutoBrain repeats
that same task **itself, again and again**.

## How it will work

1. **Demonstrate once** — the operator performs the task in the recorder.
   Every step is saved as a named workflow (already supported), with the
   variable parts marked: names, dates, amounts, recipients, site/sender.
2. **Learn the pattern** — the brain turns the recording into a reusable
   skill: fixed steps + variable slots + "what success looks like"
   (a result text/element to check after the run).
3. **Repeat on its own** — given just the new values for the slots, the
   brain replays the workflow by itself, checking each step's result
   before moving on. If a step's expected result is missing, it stops
   and reports instead of guessing.
4. **OTP inside a repeat** — when a repeated task needs a code from the
   owner's own inbox, `otp_collector.py` fetches it into
   `latest_otp.json`; the run pauses at the existing manual **review**
   checkpoint so a human approves before anything sensitive continues.
5. **Memory of runs** — every repeat is logged (already in `history`):
   what ran, with which values, success/fail, and why it stopped.

## Limits that stay

- The demo browser stays network-blocked until the owner explicitly
  chooses a real target and scope; the brain does not open that up
  by itself.
- No automating account registration or verification challenges on
  external sites; codes are only read from the owner's own mailbox
  and used with the owner's approval.
- A repeat that drifts from the demonstrated pattern (page changed,
  step missing) stops and asks — it never invents a new path silently.

## Build order

1. Variable slots in workflows (name the parts that change).
2. Success-check per step (expected result text).
3. Brain replay loop: fill slots -> run -> verify -> log.
4. OTP hook at the review checkpoint (collector already integrated).
5. Schedule/trigger repeats (e.g. daily at a set time).
