#!/usr/bin/env python3
"""06 混合检索：四通道 + 确定性 tie-break。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from siftlock.contract.models import Query
    from siftlock.index.builder import build_from_texts
    from siftlock.retrieve.hybrid import hybrid_search
    from siftlock.retrieve.query import compile_query
    built = build_from_texts({
        "a.md": "## 缓存穿透\n\n缓存穿透是指查询不存在的数据，每次打到数据库。\n",
        "b.md": "## 缓存击穿\n\n热点 key 过期瞬间大量请求打进来。\n",
    })
    plan = compile_query(Query("缓存穿透怎么解决"))
    hits = hybrid_search(built.chunks, built.inverted, built.positional,
                         plan, top_k=3)
    for h in hits:
        print("%-28s score=%.4f parts=%s" % (
            h.chunk.chunk_id, h.score,
            {k: round(v, 2) for k, v in h.parts.items()}))
    hits2 = hybrid_search(built.chunks, built.inverted, built.positional,
                          plan, top_k=3)
    assert [h.chunk.chunk_id for h in hits] == [h.chunk.chunk_id for h in hits2]
    print("OK: 两次同序（确定性 tie-break）")


if __name__ == "__main__":
    main()
