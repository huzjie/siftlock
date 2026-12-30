#!/usr/bin/env python3
"""03 BM25：分数与分项解释。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from siftlock.contract.models import Query
    from siftlock.index.builder import build_from_texts
    from siftlock.retrieve.bm25 import bm25_scores
    from siftlock.retrieve.query import compile_query
    built = build_from_texts({
        "a.md": "## 缓存穿透\n\n缓存穿透是指查询不存在的数据，每次打到数据库。\n",
        "b.md": "## 限流\n\n令牌桶限流按 key 维度计数。\n",
    })
    plan = compile_query(Query("缓存穿透怎么解决"))
    scores = bm25_scores(built.inverted, plan)
    for i, s in sorted(scores.items(), key=lambda kv: -kv[1]):
        print("%-30s %.4f" % (built.chunks[i]["chunk_id"], s))
    print("avgdl:", round(built.inverted.avgdl, 2),
          "n_docs:", built.inverted.n_docs)


if __name__ == "__main__":
    main()
