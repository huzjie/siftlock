"""覆盖分：多维度查询要求「都答到了」，只命中一半不算好命中。

`require_all` 里的每一项都是一个答案维（如「怎么落地的」「增量」「失败」）。
对每个 chunk：
  cover = 命中维数 / 总维数
  - 命中全部 → 1.0
  - 只命中部分 → 0.5 * cover（部分覆盖只能拿一半的加成，
    防止「只答一半」的块把「答全」的块挤下去 —— 这是实测中的典型错误）
  - 一个都没命中 → 0
"""
from typing import Dict, List

from ..contract.models import QueryPlan


def coverage_of(text: str, requires: List[str]) -> float:
    if not requires:
        return 0.0
    low = (text or "").lower()
    hit = sum(1 for r in requires if r and r.lower() in low)
    if hit == 0:
        return 0.0
    if hit == len(requires):
        return 1.0
    return round(0.5 * hit / len(requires), 4)


def coverage_scores(chunks, requires: List[str]) -> Dict[int, float]:
    out: Dict[int, float] = {}
    if not requires:
        return out
    for i, c in enumerate(chunks):
        s = coverage_of(c.get("text", "") + " " + c.get("heading", ""),
                        requires)
        if s > 0:
            out[i] = s
    return out


def unmet(plan: QueryPlan, chosen_texts: List[str]) -> List[str]:
    """在选中的证据里检查：哪些覆盖维度没被满足（回答完整性提示）。"""
    joined = " ".join(chosen_texts).lower()
    return [r for r in plan.requires if r.lower() not in joined]
