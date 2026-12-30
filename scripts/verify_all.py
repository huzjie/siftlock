#!/usr/bin/env python3
"""一键验收：单测 → doctor → 8 门禁 → 示例（--fast 跳过单测/示例）。"""
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable

GATES = [
    ("check_deps", ["tools/check_deps.py"]),
    ("check_layers", ["tools/check_layers.py"]),
    ("check_profiles", ["tools/check_profiles.py"]),
    ("check_schema", ["tools/check_schema.py"]),
    ("check_corpus", ["tools/check_corpus.py"]),
    ("check_docs", ["tools/check_docs.py"]),
    ("check_claims", ["tools/check_claims.py"]),
    ("check_pipeline", ["tools/check_pipeline.py"]),
    ("check_cli", ["tools/check_cli.py"]),
    ("healthcheck", ["tools/healthcheck.py"]),
]


def run(label, args, timeout=600):
    t0 = time.time()
    env = dict(os.environ)
    env["PYTHONPATH"] = ROOT + os.pathsep + env.get("PYTHONPATH", "")
    code = subprocess.call([PY] + args, cwd=ROOT, env=env)
    ok = code == 0
    print("%-16s %-4s %6.1fs" % (label, "PASS" if ok else "FAIL",
                                 time.time() - t0))
    return ok


def main():
    fast = "--fast" in sys.argv
    all_ok = True
    if not fast:
        all_ok &= run("单元测试", ["-m", "unittest", "discover", "-s", "tests",
                                 "-q"])
    all_ok &= run("doctor", ["-m", "siftlock", "doctor"])
    for label, args in GATES:
        all_ok &= run(label, args)
    if not fast:
        all_ok &= run("示例", ["scripts/run_examples.py"])
    print("ALL PASS" if all_ok else "FAIL")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
