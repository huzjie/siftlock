"""语义边界分块：按 Markdown 标题层级切，而不是按固定字符数硬切。

为什么不能按固定长度切：
- 固定 512 字符会把一个 `## 小节` 的标题和正文切开，标题掉到上一个块里
  → 检索时「标题词」命不中正文，召回直接掉一截；
- 切点落在句子中间，引文会出现半句话。

所以：先按标题边界切（层级越深越优先），超长小节再按「句末标点」二次切；
chunk_id 由「文档 id + 标题归一化 + 出现序号」推出（内容改动时 id 仍稳定）。
"""
import re
from typing import List

from ..contract.canonical import digest
from ..contract.models import Chunk, Document, Sentence
from .reader import read_file, count_external_links

HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.M)
SENT_END = re.compile(r"[。！？!?；;.\n]")
MAX_CHUNK_CHARS = 900


def split_sentences(text: str) -> List[Sentence]:
    """句级切片：在中文句末标点 / 换行处断开，返回带偏移的句子。"""
    out: List[Sentence] = []
    buf_start = 0
    n = len(text)
    i = 0
    while i < n:
        ch = text[i]
        if ch in "。！？!?":
            j = i + 1
            while j < n and text[j] in "”’」』)）":
                j += 1
            seg = text[buf_start:j].strip()
            if seg:
                out.append(Sentence(seg, buf_start, j))
            buf_start = j
            i = j
            continue
        if ch == "\n":
            seg = text[buf_start:i].strip()
            if seg:
                out.append(Sentence(seg, buf_start, i))
            buf_start = i + 1
        i += 1
    tail = text[buf_start:].strip()
    if tail:
        out.append(Sentence(tail, buf_start, n))
    return [s for s in out if s.text]


def _norm_heading(h: str) -> str:
    """标题归一化成 id 片段：小写、空白压成 '-'、去标点。"""
    h = re.sub(r"[^\w\u4e00-\u9fff]+", "-", h.strip().lower())
    return re.sub(r"-+", "-", h).strip("-") or "untitled"


def _split_long(text: str, limit: int) -> List[str]:
    """超长小节按句末标点二次切（不切在句子中间）。"""
    if len(text) <= limit:
        return [text]
    sentences = split_sentences(text)
    parts, cur = [], []
    size = 0
    for s in sentences:
        if size + len(s.text) > limit and cur:
            parts.append("\n".join(cur))
            cur, size = [], 0
        cur.append(s.text)
        size += len(s.text) + 1
    if cur:
        parts.append("\n".join(cur))
    return parts


def chunk_document(doc: Document, max_chars: int = MAX_CHUNK_CHARS) -> List[Chunk]:
    """按 `## ` 边界切分文档，返回 Chunk 列表。"""
    text = doc.text
    marks = [(m.start(), m.end(), len(m.group(1)), m.group(2).strip())
             for m in HEADING.finditer(text)]
    sections = []
    if not marks:
        sections.append(("", 0, 0, len(text)))
    else:
        if marks[0][0] > 0:
            head = text[:marks[0][0]].strip()
            if head:
                sections.append(("", 0, 0, marks[0][0]))
        for i, (s, e, lvl, title) in enumerate(marks):
            nxt = marks[i + 1][0] if i + 1 < len(marks) else len(text)
            sections.append((title, lvl, e, nxt))

    chunks: List[Chunk] = []
    seq = {}
    for title, lvl, body_start, body_end in sections:
        body = text[body_start:body_end].strip()
        if not body:
            continue
        key = _norm_heading(title)
        base_id = "%s/%s" % (doc.doc_id, key)
        pieces = _split_long(body, max_chars)
        for k, piece in enumerate(pieces):
            cid = base_id if len(pieces) == 1 else "%s-%d" % (base_id, k + 1)
            seq[cid] = seq.get(cid, 0) + 1
            # 找偏移：body 在 text 里的起点 + 片段在 body 里的位置
            off = text.find(piece)
            start = off if off >= 0 else body_start
            end = start + len(piece)
            sents = split_sentences(piece)
            chunks.append(Chunk(
                chunk_id=cid, doc_id=doc.doc_id, heading=title,
                level=lvl or 0, text=piece, start=start, end=end,
                sentences=tuple(sents),
                parent="", w=max(1, len(piece)),
                hash=digest({"doc": doc.doc_id, "heading": title,
                             "text": piece}, 16)))
    return chunks


def load_document(path: str, doc_id: str = "") -> Document:
    title, text, fmt = read_file(path)
    if not doc_id:
        doc_id = digest({"path": path.replace("\\", "/")}, 12)
    links, unknown = count_external_links(text)
    doc = Document(doc_id=doc_id, title=title or path.rsplit("/", 1)[-1],
                   path=path, text=text, size=len(text),
                   external_links=links, has_unknown_link=unknown)
    chunks = chunk_document(doc)
    doc = Document(doc_id=doc.doc_id, title=doc.title, path=doc.path,
                   text=doc.text, size=doc.size, chunks=tuple(chunks),
                   external_links=links, has_unknown_link=unknown)
    return doc
