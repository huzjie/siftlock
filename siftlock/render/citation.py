"""引文格式：`[doc_id#chunk_id Lstart-Lend]`，可点击、可回溯、可校验。

为什么引文必须有位置：只写「来自某文档」在审计里等于没写 ——
无法知道是文档的哪一段，也无法在文档改版后判断引文是否还成立。
"""
import re
from typing import Optional, Tuple

CITE_RE = re.compile(r"\[([^\]\s#]+)#([^\]\s]+)\s+L(\d+)-L(\d+)\]")
QUOTE_RE = re.compile(r"^>\s?(.*)$")


def format_citation(doc_id: str, chunk_id: str, start: int, end: int) -> str:
    """生成引文标记。"""
    if not doc_id or not chunk_id:
        raise ValueError("doc_id/chunk_id required")
    return "[%s#%s L%d-L%d]" % (doc_id, chunk_id, max(0, int(start)),
                                max(0, int(end)))


def parse_citation(marker: str) -> Optional[Tuple[str, str, int, int]]:
    m = CITE_RE.search(marker or "")
    if not m:
        return None
    return m.group(1), m.group(2), int(m.group(3)), int(m.group(4))


def quote_block(text: str, doc_id: str, chunk_id: str, start: int,
                end: int, indent: int = 0) -> str:
    """把证据渲染成 Markdown 引用块 + 引文标记。"""
    pad = " " * indent
    body = "\n".join("%s> %s" % (pad, ln) for ln in text.splitlines()) \
        if text else "%s>" % pad
    marker = format_citation(doc_id, chunk_id, start, end)
    return "%s\n%s%s" % (body, pad, marker)


def render_citations(evidence) -> str:
    """给一组 Evidence 生成「引用清单」小节。"""
    lines = ["引用来源："]
    for i, e in enumerate(evidence, 1):
        lines.append("[%d] %s %s" % (i, format_citation(
            e.hit.chunk.doc_id, e.hit.chunk.chunk_id, e.start, e.end),
            e.hit.chunk.heading))
    if len(lines) == 1:
        lines.append("（无）")
    return "\n".join(lines)


def strip_citation(text: str) -> str:
    return CITE_RE.sub("", text or "")


def validate_citation(citation: str, evidence) -> bool:
    """校验引文确实指向一条证据（防伪造引用）。"""
    parsed = parse_citation(citation)
    if not parsed:
        return False
    doc_id, chunk_id, start, end = parsed
    for e in evidence:
        c = e.hit.chunk
        if (c.doc_id == doc_id and c.chunk_id == chunk_id
                and e.start == start and e.end == end):
            return True
    return False
