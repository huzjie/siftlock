#!/usr/bin/env python3
"""门禁：分层单向依赖。

层号（越小越底层）：
  contract(0) → index/sift/guard(1) → retrieve/matrix/bench(2)
  → runtime/render/report(3) → config/httpapi/sdk/ops(4) → cli(5)
evals 是旁路层：不得被生产代码 import（cli 是入口，doctor 子命令例外）。
"""
import ast
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, "siftlock")

RANK = {
    "contract": 0,
    "index": 1,
    "sift": 1,
    "guard": 1,
    "retrieve": 2,
    "matrix": 2,
    "bench": 2,
    "runtime": 3,
    "render": 3,
    "report": 3,
    "config": 4,
    "httpapi": 4,
    "sdk": 4,
    "ops": 4,
    "cli": 5,
    "evals": 99,
}
BYPASS = {"evals"}
BYPASS_ALLOWED = {"cli.py"}


def layer_of_rel(rel):
    parts = rel.split("/")
    if len(parts) == 1:
        return 5        # 顶层模块（cli/config）按最高层算
    return RANK.get(parts[0], 5)


def resolve_targets(node, rel):
    """把一个 ImportFrom 节点解析成「包内模块路径片段」（如 contract.models）。"""
    parts = rel.split("/")
    if node.level == 0:
        if node.module and node.module.startswith("siftlock."):
            return node.module.split(".")
        if node.module == "siftlock":
            return ["siftlock"]
        return []
    # 相对导入：level=1 → 当前所在包（或文件所在目录）
    base = parts[:-1] if len(parts) > 1 else []
    up = node.level - 1
    if up > len(base):
        return []
    base = base[:len(base) - up] if up else base
    if not node.module:
        # from . import xxxx：目标是同包内的兄弟模块
        return []
    return (["siftlock"] + base + node.module.split("."))


def main():
    imports = 0
    bad = []
    for dirpath, _d, fns in os.walk(PKG):
        if "__pycache__" in dirpath:
            continue
        for fn in fns:
            if not fn.endswith(".py"):
                continue
            p = os.path.join(dirpath, fn)
            rel = os.path.relpath(p, PKG).replace("\\", "/")
            src_layer = layer_of_rel(rel)
            with open(p, encoding="utf-8") as f:
                tree = ast.parse(f.read(), p)
            for node in ast.walk(tree):
                targets = []
                if isinstance(node, ast.Import):
                    for a in node.names:
                        if a.name.startswith("siftlock."):
                            targets.append(a.name.split(".")[1])
                elif isinstance(node, ast.ImportFrom):
                    full = resolve_targets(node, rel)
                    if len(full) >= 2:
                        targets.append(full[1])
                for t in targets:
                    imports += 1
                    if t in BYPASS and src_layer < 99:
                        if rel in BYPASS_ALLOWED:
                            continue
                        bad.append((rel, t, "旁路层被生产层 import"))
                        continue
                    if src_layer < 99 and RANK.get(t, 5) > src_layer:
                        bad.append((rel, t, "逆流 %d→%d" % (
                            src_layer, RANK.get(t, 5))))
    if imports == 0:
        print("FAIL: 扫描到 0 条 import（检查器沉默失效）")
        return 1
    if bad:
        for b in bad[:30]:
            print("  ✗ %s → %s (%s)" % b)
        print("FAIL")
        return 1
    print("PASS: %d 条包内 import，分层单向" % imports)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
