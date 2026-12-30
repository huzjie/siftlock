#!/usr/bin/env python3
"""14 profile 切换：换权重不改一行代码。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from siftlock.config import list_profiles, load_profile, profile_to_weights
    names = list_profiles()
    print("profiles:", ",".join(names))
    for n in ("standard", "strict-security", "coverage-first"):
        p = load_profile(n)
        w = profile_to_weights(p)
        print("%-16s %s" % (n, {k: round(v, 2) for k, v in sorted(w.items())}))
    assert len(names) >= 6
    assert load_profile("strict-security")["block_on_poison"] is True
    assert load_profile("permissive")["block_on_poison"] is False
    print("OK: 预设即数据")


if __name__ == "__main__":
    main()
