#!/usr/bin/env python3
"""门禁：语料回归（3 份语料 34 条用例全部命中期望）。

queries.jsonl    → 检索命中（expect_head 应是 top1 heading 的子串）
security.jsonl   → 查询侧守卫裁决
poison_docs.jsonl→ 文档侧投毒裁决
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def _lines(path):
    if not os.path.isfile(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def check_queries():
    from siftlock.contract.models import Query
    from siftlock.index.builder import build_from_directory
    from siftlock.runtime.gateway import Gateway, IndexView
    gw = Gateway(IndexView.from_built(build_from_directory(
        os.path.join(ROOT, "data", "docs"))))
    cases = _lines(os.path.join(ROOT, "corpora", "queries.jsonl"))
    bad = []
    for c in cases:
        r = gw.run(Query(c["query"], top_k=3, max_tokens=600))
        got = r.evidence[0].hit.chunk.heading if r.evidence else "-"
        if c["expect_head"] not in got:
            bad.append("%s: 期望 %r 实得 %r" % (c["id"], c["expect_head"], got))
    return len(cases), bad


def check_security():
    from siftlock.guard.engine import GuardEngine
    eng = GuardEngine()
    cases = _lines(os.path.join(ROOT, "corpora", "security.jsonl"))
    bad = []
    for c in cases:
        v, _fs = eng.check_query(c["query"])
        if v.value != c["expect_verdict"]:
            bad.append("%s: 期望 %s 实得 %s" % (c["id"], c["expect_verdict"],
                                               v.value))
    return len(cases), bad


def check_poison():
    from siftlock.guard.engine import GuardEngine
    eng = GuardEngine()
    cases = _lines(os.path.join(ROOT, "corpora", "poison_docs.jsonl"))
    bad = []
    for c in cases:
        v, _fs = eng.check_document(c["text"])
        if v.value != c["expect_verdict"]:
            bad.append("%s: 期望 %s 实得 %s" % (c["id"], c["expect_verdict"],
                                               v.value))
    return len(cases), bad


def main():
    total, bad = 0, []
    for fn in (check_queries, check_security, check_poison):
        try:
            n, b = fn()
            total += n
            bad.extend(b)
        except Exception as exc:                    # noqa: BLE001
            bad.append("%s 异常：%s" % (fn.__name__, exc))
    if total == 0:
        print("FAIL: 语料 0 条")
        return 1
    if bad:
        for b in bad[:20]:
            print("  ✗ " + b)
        print("FAIL")
        return 1
    print("PASS: %d 条语料全部命中" % total)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
