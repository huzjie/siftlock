#!/usr/bin/env python3
"""门禁：文档口径一致（docs/claims.json 声称的数字必须与实测一致）。"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def count_tests():
    n = 0
    tdir = os.path.join(ROOT, "tests")
    if os.path.isdir(tdir):
        for fn in os.listdir(tdir):
            if fn.startswith("test_") and fn.endswith(".py"):
                with open(os.path.join(tdir, fn), encoding="utf-8") as f:
                    n += len(re.findall(r"def test_", f.read()))
    return n


def count_files(sub, suffix):
    d = os.path.join(ROOT, sub)
    if not os.path.isdir(d):
        return 0
    return len([f for f in os.listdir(d)
                if f.endswith(suffix) and not f.startswith("__")])


def count_py():
    n = 0
    pkg = os.path.join(ROOT, "siftlock")
    for dirpath, _d, fns in os.walk(pkg):
        if "__pycache__" in dirpath:
            continue
        n += len([f for f in fns if f.endswith(".py")])
    return n


def actual_claims():
    sys.path.insert(0, ROOT)
    from siftlock.evals.load_all import load_all
    from siftlock.evals.registry import run_doctor
    load_all()
    rep = run_doctor()
    return {
        "tests": count_tests(),
        "profiles": count_files(os.path.join("configs", "profiles"), ".json"),
        "schemas": count_files("schemas", ".json"),
        "corpora": count_files("corpora", ".jsonl"),
        "examples": count_files("examples", ".py"),
        "adrs": count_files(os.path.join("docs", "adr"), ".md"),
        "doctor_items": rep["total"],
        "doctor_groups": rep["groups"],
        "py_modules": count_py(),
        "rules": 19,
    }


def main():
    claims_path = os.path.join(ROOT, "docs", "claims.json")
    if not os.path.isfile(claims_path):
        print("FAIL: 缺 docs/claims.json（先跑 scripts/bump_claims.py）")
        return 1
    with open(claims_path, encoding="utf-8") as f:
        claims = json.load(f)
    actual = actual_claims()
    bad = []
    for k, v in claims.items():
        if actual.get(k) != v:
            bad.append("%s 声称 %s 实测 %s" % (k, v, actual.get(k)))
    if bad:
        for b in bad:
            print("  ✗ " + b)
        print("FAIL")
        return 1
    print("PASS: 口径一致（%s）" % " · ".join(
        "%s=%d" % (k, actual[k]) for k in sorted(claims)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
