#!/usr/bin/env python3
"""
Identity variables for brain repeats — the owner's OWN details only.

What this does:
  - Username VARIES deterministically on every repeat, from the owner's
    own base handle:  nazmulairdrop, nazmulairdrop1, nazmulairdrop2, ...
    (same order every time — no randomness, runs are reproducible and
    a taken username is easy to trace to its run number.)
  - Date of birth does NOT vary and is NEVER invented. It is the owner's
    real DOB, supplied once by the owner (CLI --dob or OWNER_DOB env,
    ideally from a local profile file that is never committed). Every
    repeat fills the same real value — that is what account recovery
    and any later verification expect.

Why no random/fake DOBs: a made-up DOB is invented personal data. Sites
ban for it, and a wrong DOB permanently breaks account recovery for the
owner's own accounts. This module refuses to generate one by design:
there is no random-DOB function here, on purpose.
"""

import os
import re

_BASE_RE = re.compile(r"^[A-Za-z0-9_.-]+$")


def username_sequence(base: str, count: int) -> list[str]:
    """[base, base1, base2, ...] — deterministic, changes every repeat."""
    base = (base or "").strip()
    if not base or not _BASE_RE.match(base):
        raise ValueError("username base must be letters/digits/_.- only")
    if count < 1:
        raise ValueError("count must be >= 1")
    return [base] + [f"{base}{i}" for i in range(1, count)]


def build_repeat_values(base_values: dict, count: int,
                        username_base: str | None = None,
                        dob: str | None = None,
                        username_key: str = "username",
                        dob_key: str = "dob") -> list[dict]:
    """Build the values_list for BrainRunner.run_repeat.

    - username_key gets the next username from the sequence each repeat
      (when username_base is given).
    - dob_key is set to the owner's real DOB, IDENTICAL in every repeat
      (when dob is given — pass the real one, from OWNER_DOB or --dob).
    All other base values are copied unchanged into every repeat.
    """
    dob = dob if dob is not None else os.environ.get("OWNER_DOB", "")
    names = username_sequence(username_base, count) if username_base else [None] * count
    out = []
    for i in range(count):
        values = dict(base_values)
        if names[i] is not None:
            values[username_key] = names[i]
        if dob:
            values[dob_key] = dob
        out.append(values)
    return out
