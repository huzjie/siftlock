#!/usr/bin/env python3
"""13 MMR 去冗：重复的证据不该都进上下文。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from siftlock.contract.models import Chunk, Hit
    from siftlock.matrix.mmr import diversity_ratio, duplicates, mmr_select
    texts = ["缓存穿透是指查询不存在的数据，每次打到数据库。" * 2,
             "缓存穿透是指查询不存在的数据，每次打到数据库。" * 2,
             "令牌桶限流按 key 维度计数，桶容量可配置。" * 2]
    hits = [Hit(Chunk("d/a", "d", "a", 2, texts[0], 0, 10, hash="h1"), 0.9, {}),
            Hit(Chunk("d/b", "d", "b", 2, texts[1], 0, 10, hash="h2"), 0.88, {}),
            Hit(Chunk("d/c", "d", "c", 2, texts[2], 0, 10, hash="h3"), 0.7, {})]
    sel = mmr_select(hits, texts, 0.7, k=2)
    print("selected:", sel)
    print("diversity:", diversity_ratio(sel, texts))
    print("duplicates(>=0.8):", duplicates(list(range(len(texts))), texts, 0.8)[:2])
    assert 2 in sel or 1 in sel
    assert diversity_ratio(sel, texts) > 0.5
    print("OK: MMR 更偏好不重复的证据")


if __name__ == "__main__":
    main()
