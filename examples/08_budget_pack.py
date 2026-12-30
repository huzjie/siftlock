#!/usr/bin/env python3
"""08 预算装配：full → summary → drop（丢弃必须可见）。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from siftlock.contract.models import Chunk, Evidence, Hit
    from siftlock.matrix.assembly import pack
    chunks = [
        Chunk("d/a", "d", "a", 2, "第一句是摘要。后面还有很长的内容。" * 8, 0, 200, hash="h1"),
        Chunk("d/b", "d", "b", 2, "这是一句很长的话没有句号" * 20, 0, 300, hash="h2"),
    ]
    evs = [Evidence("e%d" % i, Hit(c, 0.9 - i * 0.1, {}), c.text, 0,
                    len(c.text), 100) for i, c in enumerate(chunks)]
    for budget in (400, 30, 5):
        kept, dropped = pack(evs, budget)
        print("budget=%-4d kept=%s dropped=%s" % (
            budget, [(k.tier, k.tokens) for k in kept],
            [d["reason"][:30] for d in dropped]))


if __name__ == "__main__":
    main()
