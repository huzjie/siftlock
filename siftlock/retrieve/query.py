"""查询编译：自然语言查询 → 带权词条 + 覆盖维度。

三个确定性规则（不发模型调用）：
1. 引号里的词是**短语**，权重 2.0（用户明说要原样找）；
2. 长度 ≥ 4 的 ASCII 词是**技术词**（模型名/函数名），权重 1.5；
3. 中文 2-gram 权重 1.2、单字 0.8 —— 单字歧义大，权重低。

另外从查询里识别「覆盖维度」：多个并列名词意味着要求**同时覆盖**，
只命中一个是没答全。
"""
import re
from typing import List, Tuple

from ..contract.canonical import digest
from ..contract.models import Query, QueryPlan, Term
from ..contract.text import ascii_words, cjk_bigrams, cjk_chars

QUOTED = re.compile(r"[\"“”'‘’]([^\"“”'‘’]{1,40})[\"“”'‘’]")
SPLIT_WORDS = re.compile(r"[、,，/|]+")


def _quoted_phrases(text: str) -> List[Tuple[str, float, str]]:
    return [(m.group(1).strip(), 2.0, "phrase")
            for m in QUOTED.finditer(text) if m.group(1).strip()]


def _compiled(text: str) -> List[Term]:
    terms: List[Term] = []
    seen = set()

    def add(word: str, weight: float, kind: str) -> None:
        w = word.strip()
        if not w or w.lower() in seen:
            return
        seen.add(w.lower())
        terms.append(Term(w, weight, kind))

    for word, weight, kind in _quoted_phrases(text):
        add(word, weight, kind)

    for w in ascii_words(text):
        if len(w) >= 4:
            add(w, 1.5, "word")
        elif len(w) >= 2:
            add(w, 1.0, "word")

    for b in cjk_bigrams(text):
        add(b, 1.2, "phrase")
    for c in cjk_chars(text):
        add(c, 0.8, "char")

    terms.sort(key=lambda t: (-t.weight, t.word))
    return terms


def coerce_requires(require_any: Tuple[str, ...],
                    require_all: Tuple[str, ...]) -> List[str]:
    out = []
    for x in list(require_any) + list(require_all):
        x = x.strip()
        if x and x not in out:
            out.append(x)
    return out


def compile_query(q: Query) -> QueryPlan:
    """Query → QueryPlan（纯函数，可复现）。"""
    text = q.text or ""
    notes = []
    if not text.strip():
        notes.append("empty query")
    if not q.filters and q.require_all:
        pass
    terms = _compiled(text)
    if not terms and text.strip():
        notes.append("no terms extracted")
    if q.filters:
        notes.append("filters=%s" % ",".join(sorted(q.filters)))
    requires = coerce_requires(q.require_any, q.require_all)
    return QueryPlan(terms=tuple(terms), requires=tuple(requires),
                     source_hash=digest({"q": text}, 12), notes=tuple(notes))


def expanded_terms(plan: QueryPlan) -> List[str]:
    return [t.word for t in plan.terms]
