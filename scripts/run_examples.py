#!/usr/bin/env python3
"""逐个运行 examples/*.py，任一失败即 FAIL。"""
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable


def main():
    ex_dir = os.path.join(ROOT, "examples")
    files = sorted(f for f in os.listdir(ex_dir) if f.endswith(".py"))
    if not files:
        print("FAIL: 没有示例")
        return 1
    failed = []
    for f in files:
        t0 = time.time()
        code = subprocess.call([PY, os.path.join(ex_dir, f)], cwd=ROOT)
        if code != 0:
            failed.append(f)
        print("%-34s %s %.2fs" % (f, "PASS" if code == 0 else "FAIL",
                                  time.time() - t0))
    print("示例 %d/%d 通过" % (len(files) - len(failed), len(files)))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
