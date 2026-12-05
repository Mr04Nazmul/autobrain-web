#!/usr/bin/env python3
"""
Generate a values.json for browser_brain.py --values-list.

  python make_values.py --base '{"site": "example.com"}' --count 5 \
      --username-base nazmulairdrop --out values.json

DOB: pass the owner's REAL date of birth once with --dob or the
OWNER_DOB environment variable (keep it in a local profile, never
commit it). It is copied unchanged into every repeat — never varied,
never invented (see identity_vars.py).
"""

import argparse
import json
from pathlib import Path

from identity_vars import build_repeat_values


def main() -> int:
    ap = argparse.ArgumentParser(description="Build repeat values with varying username + owner's real DOB")
    ap.add_argument("--base", default="{}", help="JSON object of shared values")
    ap.add_argument("--count", type=int, required=True)
    ap.add_argument("--username-base")
    ap.add_argument("--dob", help="owner's REAL date of birth (or set OWNER_DOB)")
    ap.add_argument("--out", default="values.json")
    args = ap.parse_args()

    values = build_repeat_values(
        json.loads(args.base), args.count,
        username_base=args.username_base, dob=args.dob,
    )
    Path(args.out).write_text(json.dumps(values, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {len(values)} value sets to {args.out}")
    for v in values:
        print(" ", v)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
