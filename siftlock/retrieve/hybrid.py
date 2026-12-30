"""混合重排：四通道加权 + 稳定 tie-break。

权重（可由 profile 覆盖）：
  bm25  0.60  主信号
  struct 0.15  标题命中
  cover  0.15  覆盖维度
  prox   0.10  邻近度

总分 = Σ weight_i · 归一化分_i，**同分按 chunk_id 升序** —— 排序必须确定性，
否则同一查询两次跑出不同顺序，账本和回放都会抖。
"""
from typing import Dict, List, Optional

from ..contract.models import Chunk, Hit, QueryPlan
from ..index.positional import PositionalIndex
from .bm25 import bm25_normalize, bm25_scores
from .coverage import coverage_scores
from .proximity import proximity_scores
from .structural import structural_scores

DEFAULT_WEIGHTS = {"bm25": 0.60, "struct": 0.15, "cover": 0.15, "prox": 0.10}


def combine_weights(atoms: Dict[str, float], weights: Optional[Dict[str, float]] = None) -> float:
    w = dict(DEFAULT_WEIGHTS)
    if weights:
        w.update(weights)
    return sum(w.get(k, 0.0) * float(v) for k, v in atoms.items())


def hybrid_search(chunks: List[Dict], index, positional, plan: QueryPlan,
                  top_k: int = 8,
                  weights: Optional[Dict[str, float]] = None) -> List[Hit]:
    """四通道打分 → 加权 → 排序（确定性 tie-break）。"""
    if not chunks:
        return []
    bm = bm25_normalize(bm25_scores(index, plan))
    st = structural_scores(chunks, plan)
    cv = coverage_scores(chunks, plan.requires)
    px = proximity_scores(positional, chunks, plan)
    ids = set(bm) | set(st) | set(cv) | set(px)
    hits: List[Hit] = []
    for i in sorted(ids):
        atoms = {"bm25": bm.get(i, 0.0), "struct": st.get(i, 0.0),
                 "cover": cv.get(i, 0.0), "prox": px.get(i, 0.0)}
        score = combine_weights(atoms, weights)
        if score <= 0:
            continue
        hit = Hit(chunk=_as_chunk(chunks[i]), score=round(score, 6),
                  parts=atoms)
        hits.append(hit)
    hits.sort(key=lambda h: (-h.score, h.chunk.chunk_id))
    return hits[:max(1, top_k)]


def _as_chunk(d: Dict) -> Chunk:
    from ..contract.models import Sentence
    sents = tuple(Sentence(**s) for s in d.get("sentences", [])) \
        if d.get("sentences") else ()
    return Chunk(chunk_id=d["chunk_id"], doc_id=d["doc_id"],
                 heading=d.get("heading", ""), level=int(d.get("level") or 0),
                 text=d["text"], start=int(d.get("start") or 0),
                 end=int(d.get("end") or len(d["text"])),
                 sentences=sents, parent=d.get("parent", ""),
                 w=int(d.get("w") or len(d["text"])),
                 hash=d.get("hash", ""))
