#!/usr/bin/env python3
"""05 覆盖维度：只答一半拿不到满分。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from siftlock.retrieve.coverage import coverage_of
    req = ["增量", "失败", "回滚"]
    full = coverage_of("增量 失败 回滚 都齐了", req)
    half = coverage_of("只提到了增量", req)
    none = coverage_of("完全不相关的文字", req)
    print("全命中=%.2f 半命中=%.2f 无命中=%.2f" % (full, half, none))
    assert full == 1.0 and 0 < half < 0.5 and none == 0.0
    print("OK: 分段覆盖分生效")


if __name__ == "__main__":
    main()
