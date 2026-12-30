#!/usr/bin/env python3
"""门禁：profile 预设可加载、name 与文件名一致、权重维度合法、和归一。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from siftlock.config import list_profiles, load_profile, profile_to_weights
    from siftlock.matrix.weights import WEIGHT_ROWS
    names = list_profiles()
    if not names:
        print("FAIL: 预设目录为空")
        return 1
    bad = []
    for n in names:
        try:
            p = load_profile(n)
            w = profile_to_weights(p)
        except Exception as exc:                    # noqa: BLE001
            bad.append("%s 加载失败：%s" % (n, exc))
            continue
        if p.get("name") != n:
            bad.append("%s name=%r 与文件名不一致" % (n, p.get("name")))
        if not w:
            bad.append("%s 没有权重" % n)
        known = {r.name for r in WEIGHT_ROWS}
        extra = set(w) - known
        if extra:
            bad.append("%s 未知维度 %s" % (n, ",".join(sorted(extra))))
        total = sum(w.values())
        if total <= 0:
            bad.append("%s 权重和为 0" % n)
        lam = p.get("mmr_lambda")
        if lam is not None and not (0 <= float(lam) <= 1):
            bad.append("%s mmr_lambda 越界：%s" % (n, lam))
    if bad:
        for b in bad:
            print("  ✗ " + b)
        print("FAIL")
        return 1
    print("PASS: %d 份 profile 预设" % len(names))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
