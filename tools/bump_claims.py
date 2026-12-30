#!/usr/bin/env python3
"""把实测数字写入 docs/claims.json（口径门禁的另一半）。"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from check_claims import actual_claims  # noqa: E402


def main():
    actual = actual_claims()
    out = os.path.join(ROOT, "docs", "claims.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(actual, f, ensure_ascii=False, indent=2, sort_keys=True)
    print(json.dumps(actual, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
