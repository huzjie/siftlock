"""近邻索引：词的位置表（用于邻近度重排与短语命中）。

BM25 只统计「词出现了几次」，不关心「两个词是不是挨在一起」。
「缓存 穿透」和「缓存 200 行后 穿透」在 BM25 里同分，但只有前者是同一件事。
位置表记录每个词在文本里的字符偏移，用来算最小跨度。

⚠️ 偏移记的是「字符偏移」，不是 token 位置 —— 中文没有原生分词，
用字符偏移可以同时兼容 1-gram（汉字）和 ASCII 词。
"""
import re
from typing import Dict, List, Tuple

WORD_RE = re.compile(r"[A-Za-z0-9_]+(?:[.\-+/][A-Za-z0-9_]+)*")


def _offsets(text: str) -> List[Tuple[str, int]]:
    """返回 [(词, 字符偏移)]：ASCII 词 + 中文 bigram。"""
    out: List[Tuple[str, int]] = []
    for m in WORD_RE.finditer(text):
        out.append((m.group(0).lower(), m.start()))
    buf = ""
    for i, ch in enumerate(text):
        if ("\u4e00" <= ch <= "\u9fff") or ("\u3400" <= ch <= "\u4dbf"):
            buf += ch
            if len(buf) == 2:
                out.append((buf, i - 1))
                buf = buf[1:]
        else:
            buf = ""
    return out


class PositionalIndex:
    def __init__(self) -> None:
        self.positions: Dict[int, Dict[str, List[int]]] = {}

    def add(self, doc_id: int, text: str) -> None:
        pos: Dict[str, List[int]] = {}
        for term, off in _offsets(text):
            pos.setdefault(term, []).append(off)
        self.positions[doc_id] = pos

    def positions_of(self, doc_id: int, term: str) -> List[int]:
        return self.positions.get(doc_id, {}).get(term.lower(), [])

    def min_span(self, doc_id: int, a: str, b: str) -> int:
        """两词的最小字符跨度；任一不存在返回 -1。"""
        pa = self.positions_of(doc_id, a)
        pb = self.positions_of(doc_id, b)
        if not pa or not pb:
            return -1
        best = 1 << 30
        for x in pa:
            for y in pb:
                d = abs(x - y)
                if d < best:
                    best = d
        return best

    def has_phrase(self, doc_id: int, a: str, b: str, max_gap: int = 2) -> bool:
        """两词是否在 max_gap 个字符内相邻出现（近似短语命中）。"""
        return 0 <= self.min_span(doc_id, a, b) <= max_gap

    def to_dict(self) -> Dict:
        return {"positions": {str(k): v for k, v in self.positions.items()}}

    @classmethod
    def from_dict(cls, data: Dict) -> "PositionalIndex":
        idx = cls()
        idx.positions = {int(k): v for k, v in data.get("positions", {}).items()}
        return idx


def proximity_score(min_span: int, window: int = 40) -> float:
    """邻近度分：跨度越小分越高，超出窗口为 0。"""
    if min_span < 0 or min_span > window:
        return 0.0
    return round(1.0 - (min_span / float(window)), 4)
