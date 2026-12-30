"""索引构建编排：目录 → 文档 → chunk → 倒排 + 位置 + 落盘。

构建是幂等的：同一批文件重复 build 得到同一份 fingerprint
（chunk 顺序按文件路径排序、hash 由内容推出，不依赖时间戳）。
"""
import os
from typing import Dict, List, Optional, Tuple

from ..contract.canonical import digest
from ..contract.errors import ParseError
from ..sift.chunker import load_document
from ..sift.reader import list_documents
from .postings import InvertedIndex
from .positional import PositionalIndex
from .store import index_fingerprint, save_index


class BuiltIndex:
    def __init__(self, chunks: List[Dict], inverted: InvertedIndex,
                 positional: PositionalIndex, documents: List[Dict],
                 fingerprint: str) -> None:
        self.chunks = chunks
        self.inverted = inverted
        self.positional = positional
        self.documents = documents
        self.fingerprint = fingerprint

    def as_payload(self) -> Dict:
        manifest = [{"i": i, "id": c["chunk_id"], "hash": c["hash"]}
                    for i, c in enumerate(self.chunks)]
        return {"chunks": self.chunks, "documents": self.documents,
                "manifest": manifest, "inverted": self.inverted.to_dict(),
                "positional": self.positional.to_dict(),
                "fingerprint": self.fingerprint}


def build_from_texts(texts: Dict[str, str],
                     doc_ids: Optional[Dict[str, str]] = None) -> BuiltIndex:
    """从 {path: text} 直接构建（测试/内存语料用；不读盘）。"""
    chunks: List[Dict] = []
    documents: List[Dict] = []
    inverted, positional = InvertedIndex(), PositionalIndex()
    for path in sorted(texts):
        did = (doc_ids or {}).get(path) or digest({"path": path}, 12)
        doc = _doc_from_text(did, path, texts[path])
        documents.append(doc.as_dict())
        for c in doc.chunks:
            chunks.append(c.as_dict())
    for i, c in enumerate(chunks):
        inverted.add(i, c["text"] + " " + c.get("heading", ""))
        positional.add(i, c["text"] + " " + c.get("heading", ""))
    fp = index_fingerprint(chunks)
    return BuiltIndex(chunks, inverted, positional, documents, fp)


def _doc_from_text(doc_id: str, path: str, text: str):
    """内存文本 → Document（走同一套 chunker，保证与读盘构建一致）。"""
    from ..contract.models import Document
    from ..sift.chunker import chunk_document
    title = ""
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("#"):
            title = s.lstrip("#").strip()
            break
    doc = Document(doc_id=doc_id, title=title or path, path=path, text=text,
                   size=len(text))
    chunks = chunk_document(doc)
    return Document(doc_id=doc_id, title=doc.title, path=path, text=text,
                    size=len(text), chunks=tuple(chunks))


def build_from_directory(root: str) -> BuiltIndex:
    files = list_documents(root)
    if not files:
        raise ParseError("目录下没有任何可索引文档：%s" % root)
    texts: Dict[str, str] = {}
    ids: Dict[str, str] = {}
    for p in files:
        rel = os.path.relpath(p, root) if os.path.isdir(root) else os.path.basename(p)
        doc = load_document(p)
        texts[rel] = doc.text
        ids[rel] = digest({"rel": rel.replace("\\", "/")}, 12)
    return build_from_texts(texts, ids)


def save(built: BuiltIndex, path: str) -> None:
    save_index(path, built.as_payload())


def stats(built: BuiltIndex) -> Dict:
    return {
        "documents": len(built.documents),
        "chunks": len(built.chunks),
        "terms": len(built.inverted.postings),
        "fingerprint": built.fingerprint,
        "avgdl": round(built.inverted.avgdl, 2),
    }
