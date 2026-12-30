"""常用配方：把「一次检索 + 校验 + 渲染」封成一步。"""
from typing import Dict, List, Optional

from ..contract.models import Query
from ..runtime.gateway import Gateway, RunResult
from ..render.citation import format_citation
from ..render.evidence import render_evidence_list


def ask(gw: Gateway, text: str, top_k: int = 5, max_tokens: int = 1000,
        now: float = 0.0) -> RunResult:
    return gw.run(Query(text, top_k=top_k, max_tokens=max_tokens), now=now)


def ask_external(gw: Gateway, text: str, top_k: int = 5,
                 max_tokens: int = 1000) -> RunResult:
    return gw.run(Query(text, top_k=top_k, max_tokens=max_tokens,
                        external=True))


def ask_with_cover(gw: Gateway, text: str, require_all: List[str],
                   top_k: int = 5, max_tokens: int = 1000) -> RunResult:
    """带覆盖维度的查询：返回结果里 unmet() 可检查是否答全。"""
    return gw.run(Query(text, top_k=top_k, max_tokens=max_tokens,
                        require_all=tuple(require_all)))


def citations(result: RunResult) -> List[Dict]:
    """结构化引文清单（可直接给下游做展示/校验）。"""
    return [{"n": i, "marker": format_citation(
        e.hit.chunk.doc_id, e.hit.chunk.chunk_id, e.start, e.end),
        "heading": e.hit.chunk.heading, "tokens": e.tokens,
        "tier": e.tier, "verdict": e.verdict}
        for i, e in enumerate(result.evidence, 1)]


def brief(result: RunResult) -> str:
    """一段式摘要：verdict + 证据数 + tokens + 前三条引文。"""
    head = "verdict=%s evidence=%d tokens=%d/%d" % (
        result.verdict, len(result.evidence),
        result.assembly.used_tokens, result.assembly.budget)
    body = render_evidence_list(result.evidence, max_chars=120)
    return head + "\n" + body


def evidence_texts(result: RunResult) -> List[str]:
    return [e.text for e in result.evidence]


def uncovered(result: RunResult, require_all: List[str]) -> List[str]:
    """在选中的证据里找出未覆盖的维度。"""
    joined = " ".join(e.text for e in result.evidence).lower()
    return [r for r in require_all if r.lower() not in joined]


def dedup_evidence(result: RunResult) -> List[str]:
    """对已选证据做近似去重（给调用方做二次校验）。"""
    seen, out = set(), []
    for e in result.evidence:
        key = e.text[:80]
        if key in seen:
            continue
        seen.add(key)
        out.append(e.text)
    return out
