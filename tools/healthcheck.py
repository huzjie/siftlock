#!/usr/bin/env python3
"""健康检查：项目结构完整 + 索引可读 + doctor 能跑。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def check(name, cond, detail=""):
    print("%s %-34s %s" % ("✓" if cond else "✗", name, detail))
    return bool(cond)


def main():
    ok = True
    ok &= check("README.md", os.path.isfile(os.path.join(ROOT, "README.md")))
    ok &= check("LICENSE", os.path.isfile(os.path.join(ROOT, "LICENSE")))
    ok &= check("pyproject.toml",
                os.path.isfile(os.path.join(ROOT, "pyproject.toml")))
    ok &= check("siftlock 包", os.path.isdir(os.path.join(ROOT, "siftlock")))
    ok &= check("configs/profiles/",
                os.path.isdir(os.path.join(ROOT, "configs", "profiles")))
    ok &= check("schemas/", os.path.isdir(os.path.join(ROOT, "schemas")))
    ok &= check("corpora/", os.path.isdir(os.path.join(ROOT, "corpora")))
    ok &= check("examples/", os.path.isdir(os.path.join(ROOT, "examples")))
    ok &= check("tests/", os.path.isdir(os.path.join(ROOT, "tests")))
    ok &= check("docs/", os.path.isdir(os.path.join(ROOT, "docs")))
    ok &= check("deploy/", os.path.isdir(os.path.join(ROOT, "deploy")))
    ok &= check("Dockerfile", os.path.isfile(
        os.path.join(ROOT, "deploy", "docker", "Dockerfile")))
    ok &= check("CI workflow", os.path.isfile(
        os.path.join(ROOT, ".github", "workflows", "ci.yml")))
    from siftlock.evals.load_all import load_all
    from siftlock.evals.registry import run_doctor
    load_all()
    rep = run_doctor()
    ok &= check("doctor 自检", rep["ok"],
                "%d/%d" % (rep["passed"], rep["total"]))
    ok &= check("profiles 预设",
                len([f for f in os.listdir(os.path.join(
                    ROOT, "configs", "profiles")) if f.endswith(".json")]) >= 6)
    if not ok:
        print("FAIL")
        return 1
    print("PASS: 结构完整")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
