#!/usr/bin/env python3
"""门禁：CLI 子命令冒烟（doctor / index / sift / profile / render / simulate / version）。"""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable


def run(args):
    env = dict(os.environ)
    env["PYTHONPATH"] = ROOT + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run([PY, "-m", "siftlock"] + args, cwd=ROOT, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True)


def main():
    bad = []
    tmp_index = os.path.join(tempfile.mkdtemp(), "index.json")

    p = run(["doctor"])
    if p.returncode != 0:
        bad.append("doctor 返回 %d" % p.returncode)

    p = run(["index", "--docs", os.path.join(ROOT, "data", "docs"),
             "--out", tmp_index])
    if p.returncode != 0 or not os.path.isfile(tmp_index):
        bad.append("index 失败：%r %r" % (p.stdout[-80:], p.stderr[-80:]))

    p = run(["sift", "缓存穿透怎么解决", "--index", tmp_index, "--json"])
    if p.returncode != 0 or '"verdict"' not in p.stdout:
        bad.append("sift 输出异常：%r" % p.stdout[:80])

    p = run(["profile"])
    if p.returncode != 0 or "standard" not in p.stdout:
        bad.append("profile 输出异常")

    p = run(["render", "缓存穿透", "--index", tmp_index, "--format", "md"])
    if p.returncode != 0 or "裁决" not in p.stdout:
        bad.append("render md 异常：%r" % p.stdout[:80])

    p = run(["render", "缓存穿透", "--index", tmp_index, "--format", "html"])
    if p.returncode != 0 or "<html" not in p.stdout:
        bad.append("render html 异常")

    p = run(["simulate", "--index", tmp_index])
    if p.returncode != 0 or "simulate 6/6" not in p.stdout:
        bad.append("simulate 异常：%r" % p.stdout[-120:])

    p = run(["version"])
    if p.returncode != 0 or not p.stdout.strip():
        bad.append("version 无输出")

    if bad:
        for b in bad:
            print("  ✗ " + b)
        print("FAIL")
        return 1
    print("PASS: CLI 冒烟（doctor / index / sift / profile / render / "
          "simulate / version）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
