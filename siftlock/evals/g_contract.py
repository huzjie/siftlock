"""自检组 contract：数据模型 / 裁决 / token 估算 / 切分。"""
from ..contract.canonical import canonical_json, digest
from ..contract.models import Chunk, Query, Sentence
from ..contract.text import cjk_bigrams, cjk_chars, tokenize_terms
from ..contract.tokens import estimate_tokens
from ..contract.verdict import Verdict, combine, combine_all, is_fail_closed
from . import registry as reg

G = "contract"


@reg.check(G, "canonical 稳定")
def canonical_stable():
    a = digest({"b": 1, "a": 2})
    b = digest({"a": 2, "b": 1})
    return {"ok": a == b and len(a) == 16, "detail": a[:8]}


@reg.check(G, "四值合并律")
def verdict_combine():
    ok = (combine("allow", "ask") is Verdict.ASK
          and combine("ask", "deny") is Verdict.DENY
          and combine("deny", "error") is Verdict.ERROR)
    return {"ok": ok, "detail": "ERROR > DENY > ASK > ALLOW"}


@reg.check(G, "ASK 默认 fail-closed")
def fail_closed():
    return {"ok": is_fail_closed("ask") and not is_fail_closed("allow"),
            "detail": ""}


@reg.check(G, "token 估算（中英混排）")
def tokens_estimate():
    n = estimate_tokens("中文测试 hello world")
    return {"ok": 3 <= n <= 20, "detail": str(n)}


@reg.check(G, "中文 1-gram / bigram")
def cjk_terms():
    b = cjk_bigrams("缓存穿透")
    c = cjk_chars("缓存穿透")
    return {"ok": len(b) == 3 and len(c) == 4, "detail": "%d/%d" % (len(b), len(c))}


@reg.check(G, "chunk 偏移合法")
def chunk_span():
    s = Sentence("一句话。", 0, 4)
    return {"ok": s.start == 0 and s.end == 4, "detail": ""}
