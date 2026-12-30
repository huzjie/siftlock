"""倒排索引：词 → [(chunk_id, tf)]，带 df/N 统计。

设计选择：
- 词条统一小写（大小写不敏感），入索引前做正则切分；
- tf 是「出现次数」不是「是否出现」—— BM25 的饱和项需要频率；
- 倒排表里 chunk_id 用整数内部 id，检索结果映射回 chunk（省内存、可序列化）。
"""
from typing import Dict, Iterable, List, Optional

from ..contract.text import ascii_words, cjk_bigrams, cjk_chars


def extract_terms(text: str) -> List[str]:
    """索引侧词条：ASCII 词（小写）+ 中文 bigram + 汉字 1-gram。去重保序。"""
    out: List[str] = []
    seen = set()
    for w in ascii_words(text):
        if len(w) >= 2 and w not in seen:
            seen.add(w)
            out.append(w)
    for b in cjk_bigrams(text):
        if b not in seen:
            seen.add(b)
            out.append(b)
    for c in cjk_chars(text):
        if c not in seen:
            seen.add(c)
            out.append(c)
    return out


class InvertedIndex:
    """纯内存倒排索引；build 之后可序列化成 dict。"""

    def __init__(self) -> None:
        self.postings: Dict[str, Dict[int, int]] = {}   # term -> {doc: tf}
        self.doc_terms: Dict[int, int] = {}             # doc -> 词条总数（长度）
        self.n_docs: int = 0
        self.total_len: int = 0

    # -- 构建 ------------------------------------------------------------
    def add(self, doc_id: int, text: str) -> None:
        terms = extract_terms(text)
        self.doc_terms[doc_id] = len(terms)
        self.total_len += len(terms)
        self.n_docs = max(self.n_docs, doc_id + 1)
        for t in terms:
            row = self.postings.setdefault(t, {})
            row[doc_id] = row.get(doc_id, 0) + 1

    def add_chunks(self, texts: List[str]) -> None:
        for i, t in enumerate(texts):
            self.add(i, t)

    # -- 统计 ------------------------------------------------------------
    def df(self, term: str) -> int:
        return len(self.postings.get(term.lower(), {}))

    @property
    def avgdl(self) -> float:
        if self.n_docs <= 0:
            return 1.0
        return max(1.0, self.total_len / self.n_docs)

    def terms(self) -> Iterable[str]:
        return self.postings.keys()

    def postings_of(self, term: str) -> Dict[int, int]:
        return dict(self.postings.get(term.lower(), {}))

    # -- 序列化 ----------------------------------------------------------
    def to_dict(self) -> Dict:
        return {"postings": self.postings,
                "doc_terms": self.doc_terms,
                "n_docs": self.n_docs,
                "total_len": self.total_len}

    @classmethod
    def from_dict(cls, data: Dict) -> "InvertedIndex":
        idx = cls()
        idx.postings = {k: {int(d): int(tf) for d, tf in v.items()}
                        for k, v in data.get("postings", {}).items()}
        idx.doc_terms = {int(d): int(n) for d, n in data.get("doc_terms", {}).items()}
        idx.n_docs = int(data.get("n_docs", 0))
        idx.total_len = int(data.get("total_len", 0))
        return idx


def term_frequency(table: Dict[int, int], doc_id: int) -> int:
    return int(table.get(doc_id, 0))


def lookup(index: InvertedIndex, term: str) -> Optional[Dict[int, int]]:
    return index.postings.get(term.lower())
