#!/usr/bin/env python3
"""04 近邻通道：两个词都在 ≠ 挨在一起。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from siftlock.index.positional import PositionalIndex, proximity_score
    p = PositionalIndex()
    p.add(0, "缓存穿透的解法是缓存空值")
    p.add(1, "缓存 200 行后 穿透 了")
    for doc in (0, 1):
        span = p.min_span(doc, "缓存", "穿透")
        print("doc%d span=%s prox=%.4f" % (doc, span,
                                            proximity_score(span)))
    assert p.min_span(0, "缓存", "穿透") < p.min_span(1, "缓存", "穿透")
    print("OK: 邻近的得分更高")


if __name__ == "__main__":
    main()
