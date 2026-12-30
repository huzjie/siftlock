#!/usr/bin/env python3
"""17 基准回归：同一批用例两次运行，pass_rate 不退化。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from siftlock.bench.regression import compare, regression_report
    from siftlock.bench.runner import Case, run_bench
    from siftlock.index.builder import build_from_texts
    from siftlock.runtime.gateway import Gateway, IndexView

    built = build_from_texts({
        "a.md": "## 缓存穿透\n\n缓存穿透是指查询不存在的数据。\n",
        "b.md": "## 令牌桶\n\n令牌桶限流按 key 维度计数。\n",
    })
    gw = Gateway(IndexView.from_built(built))

    def retrieve(q):
        r = gw.run(type("Q", (), {"text": q, "top_k": 3, "max_tokens": 300,
                                  "tags": (), "filters": {}, "require_any": (),
                                  "require_all": (), "external": False})())
        return [e.hit.chunk.heading for e in r.evidence], r.verdict

    cases = [Case("B1", "缓存穿透怎么解决", ["缓存穿透"]),
             Case("B2", "令牌桶限流", ["令牌桶"])]
    before = run_bench(cases, retrieve).summary()
    after = run_bench(cases, retrieve).summary()
    diff = compare(before, after)
    print(regression_report(diff))
    print(before, after)
    assert diff.ok and after["pass_rate"] == 1.0
    print("OK: 无退化")


if __name__ == "__main__":
    main()
