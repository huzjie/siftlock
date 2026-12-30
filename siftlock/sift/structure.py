"""文档结构抽取：标题链、章节树、篇幅分布。

结构信号是混合打分里的那一维「结构分」：查询词命中的是文档标题链
（h1→h2→h3）时，比命正文字段的权重高 —— 因为标题定义了这个块的主题。
"""
import re
from typing import Dict, List, Tuple

from ..contract.models import Document

HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.M)


def heading_chain(doc: Document) -> List[Tuple[int, str, int]]:
    """返回 [(level, title, offset)]，offset 是标题行在全文中的起始位置。"""
    out = []
    for m in HEADING.finditer(doc.text):
        out.append((len(m.group(1)), m.group(2).strip(), m.start()))
    return out


def section_tree(doc: Document) -> Dict[str, List[str]]:
    """构建「父标题 → 子标题」的树（只到一层，足够做结构分与导航）。"""
    tree: Dict[str, List[str]] = {}
    stack: List[Tuple[int, str]] = []
    for lvl, title, _off in heading_chain(doc):
        while stack and stack[-1][0] >= lvl:
            stack.pop()
        parent = stack[-1][1] if stack else ""
        tree.setdefault(parent, []).append(title)
        stack.append((lvl, title))
    return tree


def document_outline(doc: Document) -> str:
    """生成 Markdown 大纲（文档结构报告用）。"""
    lines = ["# %s" % (doc.title or doc.doc_id)]
    for lvl, title, _off in heading_chain(doc):
        lines.append("%s %s" % ("  " * max(0, lvl - 1), title))
    return "\n".join(lines)


def chunk_density(doc: Document) -> float:
    """信息密度：标题数 / 千字符。太低说明文档几乎没结构。"""
    if not doc.text:
        return 0.0
    n = len(heading_chain(doc))
    return round(n / max(1.0, len(doc.text) / 1000.0), 4)


def stats(doc: Document) -> Dict[str, float]:
    heads = heading_chain(doc)
    lens = [len(c.text) for c in doc.chunks]
    return {
        "chars": len(doc.text),
        "chunks": len(doc.chunks),
        "headings": len(heads),
        "max_heading_level": max((h[0] for h in heads), default=0),
        "avg_chunk_chars": round(sum(lens) / len(lens), 1) if lens else 0,
        "density": chunk_density(doc),
    }
