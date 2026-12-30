#!/usr/bin/env python3
"""门禁：零第三方依赖（AST 扫 import，非标准库条目 >0 即 FAIL）。"""
import ast
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, "siftlock")

STDLIB = set(getattr(sys, "stdlib_module_names", ())) or {
    "os", "sys", "re", "json", "html", "time", "hashlib", "unicodedata",
    "dataclasses", "typing", "enum", "pathlib", "argparse", "subprocess",
    "importlib", "pkgutil", "http", "threading", "collections", "functools",
    "itertools", "io", "csv", "math", "copy", "string", "urllib", "base64",
    "secrets", "datetime", "textwrap", "shutil", "tempfile", "decimal",
    "socket", "email", "queue", "contextlib", "traceback", "random",
    "dataclasses", "pathlib", "itertools", "typing", "warnings", "unicodedata",
}
LOCAL = {"siftlock"}


def scan_file(path):
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read(), path)
    bad = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                name = a.name.split(".")[0]
                if name not in STDLIB and name not in LOCAL:
                    bad.append((path, name))
        elif isinstance(node, ast.ImportFrom):
            if node.level and node.level > 0:
                continue
            name = (node.module or "").split(".")[0]
            if name and name not in STDLIB and name not in LOCAL:
                bad.append((path, name))
    return bad


def main():
    files = []
    for dirpath, _d, fns in os.walk(PKG):
        if "__pycache__" in dirpath:
            continue
        for fn in fns:
            if fn.endswith(".py"):
                files.append(os.path.join(dirpath, fn))
    if not files:
        print("FAIL: 扫到 0 个文件（检查器沉默失效）")
        return 1
    bad = []
    for p in files:
        bad.extend(scan_file(p))
    if bad:
        for p, name in bad[:20]:
            print("  ✗ %s → %s" % (os.path.relpath(p, ROOT), name))
        print("FAIL")
        return 1
    print("PASS: %d 个文件零第三方依赖" % len(files))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
