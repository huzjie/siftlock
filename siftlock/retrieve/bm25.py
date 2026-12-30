"""BM25 打分：在倒排索引上累加，返回 {chunk_index: score}。

参数选择：
- k1=1.5：词频饱和点（f 到 1.5 倍后收益递减）；
- b=0.75：长度归一化（长短文档都公平）；
- IDF 用 BM25+ 平滑，恒为正数 —— 经典 IDF 在 df > N/2 时为负，
  「的」这种高频字会让文档**得分变负**，排序直接错乱。
"""
from typing import Dict, List

from ..contract.models import QueryPlan, Term
from ..sift.benchmark import bm25_tf, idf
from ..index.postings import InvertedIndex


def score_chunk(index: InvertedIndex, chunk_i: int, plan: QueryPlan,
                k1: float = 1.5, b: float = 0.75) -> float:
    total = 0.0
    avgdl = index.avgdl
    dl = index.doc_terms.get(chunk_i, 0)
    for t in plan.terms:
        posting = index.postings.get(t.word.lower())
        if not posting:
            continue
        tf = posting.get(chunk_i, 0)
        if not tf:
            continue
        idf_val = idf(index.n_docs, len(posting))
        total += t.weight * idf_val * bm25_tf(tf, dl, avgdl, k1, b)
    return round(total, 6)


def bm25_scores(index: InvertedIndex, plan: QueryPlan,
                candidate_ids=None, k1: float = 1.5,
                b: float = 0.75) -> Dict[int, float]:
    """对候选（缺省全部 chunk）打 BM25 分。"""
    ids = range(index.n_docs) if candidate_ids is None else candidate_ids
    out: Dict[int, float] = {}
    for i in ids:
        s = score_chunk(index, i, plan, k1, b)
        if s > 0:
            out[i] = s
    return out


def bm25_normalize(scores: Dict[int, float]) -> Dict[int, float]:
    """把 BM25 分数压到 0-1（除以最大值），便于与其他通道加权合并。"""
    if not scores:
        return {}
    top = max(scores.values())
    if top <= 0:
        return {k: 0.0 for k in scores}
    return {k: round(v / top, 6) for k, v in scores.items()}


def explain(index: InvertedIndex, chunk_i: int, term: Term) -> Dict:
    """单分项解释：这个 chunk 为什么得分（可解释性用）。"""
    posting = index.postings.get(term.word.lower()) or {}
    tf = posting.get(chunk_i, 0)
    return {"term": term.word, "kind": term.kind, "weight": term.weight,
            "tf": tf, "df": len(posting),
            "idf": round(idf(index.n_docs, len(posting)), 6) if posting else 0.0}
