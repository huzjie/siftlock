#!/usr/bin/env python3
"""15 SDK 客户端：一站式检索 + 渲染。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from siftlock.sdk.client import Siftlock
    from siftlock.sdk.recipes import brief, citations
    c = Siftlock.from_texts({
        "a.md": "## 缓存穿透\n\n缓存穿透是指查询不存在的数据，解法是缓存空值。\n",
        "b.md": "## 缓存击穿\n\n热点 key 过期瞬间大量请求。\n",
    })
    r = c.search("缓存穿透怎么解决", top_k=3, max_tokens=300)
    print(brief(r))
    print("citations:", citations(r))
    print("stats:", c.stats())
    assert r.verdict == "allow" and len(r.evidence) >= 1
    assert "缓存穿透" in r.evidence[0].hit.chunk.heading
    print("OK")


if __name__ == "__main__":
    main()
