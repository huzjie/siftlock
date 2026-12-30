#!/usr/bin/env python3
"""02 切块边界：标题是切块边界，不是字数。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from siftlock.index.builder import build_from_texts
    text = "# 手册\n\n## 缓存穿透\n\n缓存穿透是指查询不存在的数据。\n\n## 缓存击穿\n\n热点 key 过期。\n"
    built = build_from_texts({"m.md": text})
    for c in built.chunks:
        print("%-30s level=%d heading=%r text=%r" % (
            c["chunk_id"], c["level"], c["heading"], c["text"][:20]))
    assert all(c["heading"] for c in built.chunks), "每个块都应有 heading"
    print("OK: 标题词与正文在同一块")


if __name__ == "__main__":
    main()
