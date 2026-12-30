"""结构分：标题/父标题命中权重高于正文（标题定义了这块讲什么）。

规则：
- 查询词出现在 chunk 标题里 → 结构分 +1（标题词是最强信号）；
- 出现在文档标题里 → +0.5（文档级主题，权重次之）；
- 标题层级越浅越重要（h1 > h3），按 1/(1+0.25*(level-1)) 衰减。
"""
from typing import Dict

from ..contract.models import QueryPlan
from ..index.postings import InvertedIndex


def heading_score(chunk: Dict, plan: QueryPlan) -> float:
    heading = (chunk.get("heading") or "").lower()
    if not heading:
        return 0.0
    best = 0.0
    for t in plan.terms:
        if t.word.lower() in heading:
            w = 1.0 if t.kind in ("phrase", "word") else 0.6
            best = max(best, w)
    if best <= 0:
        return 0.0
    lvl = max(1, int(chunk.get("level") or 1))
    decay = 1.0 / (1.0 + 0.25 * (lvl - 1))
    return round(best * decay, 4)


def title_hit(doc_title: str, plan: QueryPlan) -> float:
    """文档标题命中：只给 0.5 的辅助分（不是块级主题）。"""
    t = (doc_title or "").lower()
    if not t:
        return 0.0
    hits = sum(1 for x in plan.terms
               if x.kind in ("phrase", "word") and x.word.lower() in t)
    return 0.5 if hits else 0.0


def structural_scores(chunks, plan: QueryPlan) -> Dict[int, float]:
    """块级结构分（0-1）；不为 0 的才返回。"""
    out: Dict[int, float] = {}
    for i, c in enumerate(chunks):
        s = heading_score(c, plan)
        if s > 0:
            out[i] = s
    return out


def dedupe_structural(index: InvertedIndex, chunks, plan: QueryPlan) -> Dict:
    """结构分与 BM25 解耦：这里只做「标题是否命中」的事实判定。
    返回 {i: {"heading": str, "score": float}} 以便报告里展示。
    """
    out: Dict[int, Dict] = {}
    for i, c in enumerate(chunks):
        s = heading_score(c, plan)
        if s > 0:
            out[i] = {"heading": c.get("heading", ""), "score": s}
    return out
