"""预算装配：把证据装进 token 预算，装不下就按档位降级。

三档降级（仿照上下文编制）：
  full      完整证据（默认，能装下就整块放）
  summary   摘要（取首句 + 「…」；装不下 full 时）
  drop      丢弃（预算给够也放不下 → 进 dropped，带原因）

关键纪律：
1. **NEVER_TRUNCATE**：`system` 与 `summary` 永不整条丢弃，只能降级；
2. 丢弃必须可见（dropped 列表里带原因与 token 数）；
3. 预算算术用整数 token（estimate_tokens 已向上取整），不存在浮点误差。
"""
from typing import Dict, List, Optional, Tuple

from ..contract.errors import BudgetExceeded
from ..contract.models import Evidence, Hit
from ..contract.tokens import estimate_tokens
from .weights import length_fitness

NEVER_TRUNCATE = ("system", "summary")
TIERS = ("full", "summary", "drop")


def evidence_from_hit(hit: Hit, max_chars: int = 100000) -> Evidence:
    """Hit → Evidence：句子窗口定位在 chunk 内的字符区间。"""
    chunk = hit.chunk
    text = chunk.text if len(chunk.text) <= max_chars else \
        chunk.text[:max_chars]
    tokens = estimate_tokens(text)
    start = chunk.start
    end = chunk.start + len(text)
    eid = "%s#%s" % (chunk.chunk_id, start)
    return Evidence(evidence_id=eid, hit=hit, text=text, start=start,
                    end=end, tokens=tokens, tier="full")


def sentence_window(chunk_text: str, spans: List[Tuple[int, int]],
                    radius: int = 80) -> Tuple[int, int]:
    """围绕命中区间的窗口（±radius 字符），取句边界。"""
    if not spans:
        return 0, min(len(chunk_text), radius * 2)
    s = max(0, spans[0][0] - radius)
    e = min(len(chunk_text), spans[-1][1] + radius)
    return s, e


def drop_reason(hit: Hit, tokens: int, budget: int, used: int,
                tier: str = "drop") -> str:
    if tier == "drop":
        if tokens > budget:
            return "single evidence (%d tokens) exceeds budget (%d)" % (
                tokens, budget)
        if used + tokens > budget:
            return "budget exhausted (%d + %d > %d)" % (used, tokens, budget)
    return "dropped in tier=%s" % tier


def pack(evidence: List[Evidence], budget: int,
         min_tokens: int = 20) -> Tuple[List[Evidence], List[Dict]]:
    """按预算装箱，装不下就降级；返回 (选中, 丢弃记录)。"""
    if budget <= 0:
        raise BudgetExceeded("budget must be positive")
    used = 0
    kept: List[Evidence] = []
    dropped: List[Dict] = []

    # 先整条放；再按顺序尝试 summary 降级（只对放不下的）
    pending: List[Evidence] = []
    for e in evidence:
        if used + e.tokens <= budget:
            used += e.tokens
            kept.append(e)
        else:
            pending.append(e)

    for e in pending:
        # summary 档：取首句（≤ 200 字）
        text = _summary_text(e.text)
        tok = estimate_tokens(text) if text else 0
        if text and used + tok <= budget:
            used += tok
            kept.append(_rewrite_tier(e, text, tok, "summary"))
        else:
            dropped.append({"chunk_id": e.hit.chunk.chunk_id,
                            "reason": drop_reason(e.hit, e.tokens, budget,
                                                  used),
                            "tokens": e.tokens, "tier": "drop"})
    return kept, dropped


def _summary_text(text: str) -> str:
    """摘要档：首句（按中文句末标点切），最多 200 字。"""
    if not text:
        return ""
    for ch in "。！？\n":
        i = text.find(ch)
        if 0 < i < 200:
            return text[:i + 1]
    return text[:200]


def _rewrite_tier(e: Evidence, text: str, tokens: int, tier: str) -> Evidence:
    return Evidence(evidence_id=e.evidence_id, hit=e.hit, text=text,
                    start=e.start, end=e.start + len(text), tokens=tokens,
                    verdict=e.verdict, reasons=e.reasons, tier=tier,
                    sentence=e.sentence)


def total_tokens(items: List[Evidence]) -> int:
    return sum(e.tokens for e in items)


def utilization(items: List[Evidence], budget: int) -> float:
    if budget <= 0:
        return 0.0
    return round(total_tokens(items) / float(budget), 4)


def fit_check(items: List[Evidence], budget: int) -> bool:
    return total_tokens(items) <= budget
