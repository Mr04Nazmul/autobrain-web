# Username + DOB on repeats

Added at the owner's request: on every repeat the **username changes**,
and the **date of birth is filled automatically**.

## Username — varies, deterministically

From the owner's own base handle, in order:

```
nazmulairdrop, nazmulairdrop1, nazmulairdrop2, ...
```

Same order every run (no randomness), so run #3 always uses the same
username and a taken name is traceable to its run.

## DOB — auto-filled, never changed, never invented

The DOB is the owner's **real** date of birth, given once via
`--dob` or the `OWNER_DOB` environment variable (keep it in a local
profile file; do not commit it). Every repeat fills that same real
value. This module deliberately has **no** random/fake DOB generator:
invented personal data gets accounts banned and permanently breaks
account recovery — the owner's own standing rule for all his projects
is no invented personal data.

## Use

```bash
python make_values.py --base '{"site": "example.com"}' --count 5 \
    --username-base nazmulairdrop --out values.json
# OWNER_DOB set in your local environment/profile first

python browser_brain.py run skill.json --values-list values.json
```

Skill steps use `{username}` and `{dob}` placeholders like any other
variable (see BRAIN.md).
