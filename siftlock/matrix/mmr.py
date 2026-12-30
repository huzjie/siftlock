"""MMR 去冗：最大边际相关（Maximal Marginal Relevance）。

选证据时如果只贪心取高分，会把「同一段话的不同版本」全选进来 ——
上下文花掉了，信息量没增加。MMR 的权衡：

    score_i = λ · rel_i − (1 − λ) · max_j similarity(i, j)

λ=1 纯贪心（不看冗余），λ=0 纯多样性，默认 0.7。
相似度用「共享字面（bigram 集合）Jaccard」，纯确定性、可复算。
"""
from typing import List, Set

from ..contract.text import cjk_bigrams


def grams(text: str) -> Set[str]:
    return set(cjk_bigrams(text or ""))


def jaccard(a: Set[str], b: Set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return round(inter / union, 6) if union else 0.0


def mmr_select(candidates: List, texts: List[str], lam: float = 0.7,
               k: int = 8) -> List[int]:
    """返回按 MMR 顺序选出的候选下标列表（长度 ≤ k）。

    candidates[i].score 作为 rel_i；与已选证据两两算 Jaccard。
    """
    if lam < 0 or lam > 1:
        raise ValueError("lambda must be in [0, 1]")
    n = len(candidates)
    if n == 0 or k <= 0:
        return []
    gs = [grams(t) for t in texts]
    selected: List[int] = []
    remaining = list(range(n))
    while remaining and len(selected) < k:
        best_i, best_val = None, -1e9
        for i in remaining:
            rel = float(getattr(candidates[i], "score", 0.0))
            sim = 0.0
            for j in selected:
                s = jaccard(gs[i], gs[j])
                if s > sim:
                    sim = s
            val = lam * rel - (1.0 - lam) * sim
            # tie-break：分数相同取下标小的（确定性）
            if val > best_val or (val == best_val and (best_i is None or i < best_i)):
                best_val, best_i = val, i
        if best_i is None:
            break
        selected.append(best_i)
        remaining.remove(best_i)
    return selected


def diversity_ratio(selected: List[int], texts: List[str]) -> float:
    """已选集合的平均两两不相似度（1 = 完全不重复）。"""
    if len(selected) < 2:
        return 1.0
    gs = [grams(texts[i]) for i in selected]
    pairs, sim = 0, 0.0
    for a in range(len(gs)):
        for b in range(a + 1, len(gs)):
            pairs += 1
            sim += jaccard(gs[a], gs[b])
    return round(1.0 - (sim / pairs if pairs else 0.0), 4)


def duplicates(selected: List[int], texts: List[str], threshold: float = 0.8) -> List:
    """找出「几乎重复」的证据对（相似度 ≥ threshold）。"""
    out = []
    for a in range(len(selected)):
        for b in range(a + 1, len(selected)):
            s = jaccard(grams(texts[selected[a]]), grams(texts[selected[b]]))
            if s >= threshold:
                out.append((selected[a], selected[b], s))
    return out
