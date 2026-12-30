#!/usr/bin/env python3
"""01 建索引：目录 → chunk 列表 + 统计。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from siftlock.index.builder import build_from_directory, stats
    built = build_from_directory(os.path.join(ROOT, "data", "docs"))
    st = stats(built)
    print("文档 %d / chunk %d / 词条 %d / avgdl %s" % (
        st["documents"], st["chunks"], st["terms"], st["avgdl"]))
    for c in built.chunks[:5]:
        print("  %-28s [%s] %s" % (c["chunk_id"], c["heading"], c["text"][:30]))
    print("fingerprint:", built.fingerprint)


if __name__ == "__main__":
    main()
