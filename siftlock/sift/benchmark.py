"""基准摘要：BM25 里的文档长度归一化项（b 需要 avgdl）。

公式：score = Σ IDF(qi) · (f · (k1 + 1)) / (f + k1 · (1 - b + b · dl / avgdl))
  k1 控制词频饱和（默认 1.5），b 控制长度归一化（默认 0.75）。
avgdl 必须用「语料实际平均长度」，拍一个 512 会让短文档被系统性压低。
"""
import math
from typing import List, Sequence


def doc_length(chunk_text: str) -> int:
    """块长度：中文按字数、英文按词数（统一口径，避免混排字符数失衡）。"""
    n = 0
    for token in chunk_text.replace("\n", " ").split(" "):
        if not token:
            continue
        ascii_run = 0
        for ch in token:
            if "\u4e00" <= ch <= "\u9fff" or "\u3400" <= ch <= "\u4dbf":
                n += 1
            else:
                ascii_run += 1
        n += (ascii_run + 3) // 4 if ascii_run else 0
    return max(1, n)


def average_length(chunks: Sequence) -> float:
    if not chunks:
        return 1.0
    total = sum(doc_length(c.text) for c in chunks)
    return max(1.0, total / len(chunks))


def idf(N: int, df: int) -> float:
    """BM25+ 平滑 IDF：log((N - df + 0.5) / (df + 0.5) + 1)，恒为正。"""
    if N <= 0:
        return 0.0
    df = max(1, min(df, N))
    return max(0.0, math.log((N - df + 0.5) / (df + 0.5) + 1.0))


def bm25_tf(f: int, dl: int, avgdl: float, k1: float = 1.5,
            b: float = 0.75) -> float:
    if f <= 0:
        return 0.0
    denom = f + k1 * (1.0 - b + b * dl / max(1.0, avgdl))
    return (f * (k1 + 1.0)) / max(1e-9, denom)
