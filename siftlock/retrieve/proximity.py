"""邻近度通道：把「查询词是否相邻出现」变成可加的分。

对 chunk 内每个 bigram 词条，取它在位置索引里的 offset，计算两两之间的
最小跨度；跨度越小分越高。窗口用 40 字符（一句中文大约 30-50 字）。

用途：混合打分里的第 2 项 weight，权重不高（0.15）但能纠正
「两个词都在、但不在同一句话」的误命中。
"""
from itertools import combinations
from typing import Dict, List

from ..contract.models import QueryPlan
from ..index.positional import PositionalIndex, proximity_score

WINDOW = 40


def proximity_of(index: PositionalIndex, chunk_i: int,
                 plan: QueryPlan) -> float:
    words = [t.word for t in plan.terms if t.kind in ("phrase", "word")]
    words = list(dict.fromkeys(words))
    if len(words) < 2:
        return 0.0
    best = 0.0
    for a, b in combinations(words, 2):
        span = index.min_span(chunk_i, a, b)
        if span < 0:
            continue
        best = max(best, proximity_score(span, WINDOW))
    return round(best, 4)


def proximity_scores(index: PositionalIndex, chunks, plan: QueryPlan) -> Dict[int, float]:
    out: Dict[int, float] = {}
    for i in range(len(chunks)):
        s = proximity_of(index, i, plan)
        if s > 0:
            out[i] = s
    return out
