"""词法切分：中文按 1-gram（单字）+ 2-gram（近邻）双通道，ASCII 按词。

为什么中文不能只用一种：
- 纯 1-gram：单字重合率高，高频单字（的/是/在）把无关文档拉到同分；
- 纯 bigram：短查询（「配额」「降级」）切不出 bigram 时召回为 0。
所以：查询侧同时产出 1-gram 与 2-gram 词条，索引侧建倒排（1-gram 全量）。
"""
import re
from typing import List, Tuple

ASCII_WORD = re.compile(r"[A-Za-z0-9_]+(?:[.\-+/][A-Za-z0-9_]+)*")
CJK_RUN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]+")

CJK_STOP = set("的 了 和 与 在 是 就 都 而 及 或 一个 一下 这个 那个 我们 你们 "
               "他们 什么 怎么 怎样 如何 是否 可以 能够 进行 通过 以及 因为 所以 "
               "但是 然后 如果 虽然 对于 关于 并 且 也 很 把 被 让 给 到 从 向 对 "
               "上 下 中 里 外 后 前 时 地 得 着 过 吗 呢 吧 啊 哦 呀".split())


def is_cjk_text(text: str) -> bool:
    return bool(CJK_RUN.search(text or ""))


def cjk_chars(text: str) -> List[str]:
    """抽取中文单字（去停用字）。"""
    out = []
    for ch in text or "":
        if ("\u4e00" <= ch <= "\u9fff") or ("\u3400" <= ch <= "\u4dbf"):
            if ch not in CJK_STOP:
                out.append(ch)
    return out


def cjk_bigrams(text: str) -> List[str]:
    """中文近邻二元组（连续两个汉字）。"""
    out = []
    buf = []
    for ch in text or "":
        if ("\u4e00" <= ch <= "\u9fff") or ("\u3400" <= ch <= "\u4dbf"):
            buf.append(ch)
            if len(buf) == 2:
                out.append(buf[0] + buf[1])
                buf = [buf[1]]
        else:
            buf = []
    return out


def ascii_words(text: str) -> List[str]:
    return [m.group(0).lower() for m in ASCII_WORD.finditer(text or "")]


def tokenize_terms(text: str) -> List[Tuple[str, str]]:
    """查询侧的词条列表 [(word, kind)]：kind ∈ word|char|phrase。

    顺序有讲究：先 ASCII 词（确定性高），再 bigram（近邻），最后 1-gram。
    调用方按 weight 排序，这里只负责把三类都产出来。
    """
    terms: List[Tuple[str, str]] = []
    seen = set()
    for w in ascii_words(text):
        if len(w) < 2:
            continue
        if w not in seen:
            seen.add(w)
            terms.append((w, "word"))
    for b in cjk_bigrams(text):
        if b not in seen:
            seen.add(b)
            terms.append((b, "phrase"))
    for c in cjk_chars(text):
        if c not in seen:
            seen.add(c)
            terms.append((c, "char"))
    return terms


def count_overlaps(text: str, terms: List[str]) -> int:
    """统计命中词条数（区分大小写不敏感）。"""
    low = (text or "").lower()
    n = 0
    for t in terms:
        if t and t.lower() in low:
            n += 1
    return n


def find_spans(text: str, terms: List[str]) -> List[Tuple[int, int]]:
    """返回所有命中词在 text 中的 (start, end) 区间（按起始升序去重叠）。"""
    low = (text or "").lower()
    spans = []
    for t in terms:
        if not t:
            continue
        start = 0
        tl = t.lower()
        while True:
            p = low.find(tl, start)
            if p < 0:
                break
            spans.append((p, p + len(tl)))
            start = p + max(1, len(tl))
    spans.sort()
    out = []
    for s, e in spans:
        if out and s <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out
