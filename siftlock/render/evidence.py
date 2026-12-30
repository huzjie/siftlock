"""证据排版：把 Evidence 渲染成可读条目（引用块 / 列表 / 紧凑行）。

排版约束：
- 每条都带引文标记（不是「额外说明」而是构成条目的一部分）；
- 证据文本超过 `max_chars` 时截断并标记 `tier=truncated`，
  不静默丢内容（截断要可见）；
- 标题（heading）必须出现，读者要知道这段对应文档的哪个小节。
"""
from typing import Iterable, List

from .citation import format_citation

TRUNC_MARK = "…（截断）"


def trim_text(text: str, max_chars: int) -> str:
    if max_chars <= 0 or len(text) <= max_chars:
        return text
    return text[:max_chars] + TRUNC_MARK


def render_evidence_block(e, max_chars: int = 600) -> str:
    c = e.hit.chunk
    body = trim_text(e.text, max_chars)
    marker = format_citation(c.doc_id, c.chunk_id, e.start, e.end)
    head = "### %s" % (c.heading or c.chunk_id)
    return "%s\n\n> %s\n\n%s  \nscore=%.4f tier=%s" % (
        head, body.replace("\n", "\n> "), marker, e.hit.score,
        e.tier or "-")


def render_evidence_list(evidence: Iterable, max_chars: int = 400) -> str:
    lines: List[str] = []
    for i, e in enumerate(evidence, 1):
        c = e.hit.chunk
        lines.append("%d. %s —— %s" % (
            i, c.heading or c.chunk_id,
            format_citation(c.doc_id, c.chunk_id, e.start, e.end)))
        lines.append("   %s" % trim_text(e.text, max_chars).replace("\n", " "))
    return "\n".join(lines) if lines else "（无证据）"


def render_evidence_compact(evidence: Iterable) -> str:
    out = []
    for i, e in enumerate(evidence, 1):
        c = e.hit.chunk
        out.append("[%d] %s (%s) v=%s" % (
            i, c.chunk_id, format_citation(c.doc_id, c.chunk_id,
                                           e.start, e.end), e.verdict))
    return "\n".join(out) if out else ""


def evidence_brief(e, limit: int = 120) -> str:
    text = (e.text or "").replace("\n", " ")
    return "%s…" % text[:limit] if len(text) > limit else text
