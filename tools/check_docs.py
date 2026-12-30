#!/usr/bin/env python3
"""门禁：文档结构齐备（README / ADR 编号连续 / guides / recipes 非空）。"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")


def main():
    problems = []
    if not os.path.isfile(os.path.join(ROOT, "README.md")):
        problems.append("缺 README.md")
    for name in ("CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md", "LICENSE",
                 "Makefile"):
        if not os.path.isfile(os.path.join(ROOT, name)):
            problems.append("缺 %s" % name)
    adr_dir = os.path.join(DOCS, "adr")
    if not os.path.isdir(adr_dir):
        problems.append("缺 docs/adr")
    else:
        nums = sorted(int(m.group(1)) for f in os.listdir(adr_dir)
                      if (m := re.match(r"(\d+)-.*\.md$", f)))
        if not nums:
            problems.append("docs/adr 没有编号文件")
        elif nums != list(range(1, len(nums) + 1)):
            problems.append("ADR 编号不连续：%s" % nums)
    for sub in ("guides", "recipes"):
        d = os.path.join(DOCS, sub)
        if not os.path.isdir(d) or not [
                f for f in os.listdir(d) if f.endswith(".md")]:
            problems.append("docs/%s 无文档" % sub)
    if problems:
        for p in problems:
            print("  ✗ " + p)
        print("FAIL")
        return 1
    print("PASS: 文档结构齐备")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
