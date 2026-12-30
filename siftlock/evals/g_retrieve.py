"""自检组 retrieve：查询编译 / BM25 / 混合排序 / 确定性。"""
from ..contract.models import Query
from ..index.builder import build_from_texts
from ..retrieve.bm25 import bm25_normalize, bm25_scores
from ..retrieve.coverage import coverage_of
from ..retrieve.hybrid import hybrid_search
from ..retrieve.query import compile_query
from . import registry as reg

G = "retrieve"

SAMPLE = {
    "a.md": "# 缓存\n\n## 缓存穿透\n\n缓存穿透是指查询不存在的数据，每次打到数据库。\n\n"
            "## 缓存击穿\n\n热点 key 过期瞬间大量请求打进来。\n",
    "b.md": "# 网关\n\n## 限流\n\n令牌桶限流按 key 维度计数。\n",
}


@reg.check(G, "查询编译权重分层")
def query_compile():
    plan = compile_query(Query('"缓存穿透" 怎么解决 gpt-4o'))
    weights = {t.word: t.weight for t in plan.terms}
    ok = weights.get("缓存穿透") == 2.0 and any(
        t.kind == "word" and t.weight == 1.5 for t in plan.terms)
    return {"ok": ok, "detail": "%d terms" % len(plan.terms)}


@reg.check(G, "BM25 归一化到 0-1")
def bm25_norm():
    b = build_from_texts(SAMPLE)
    plan = compile_query(Query("缓存穿透"))
    sc = bm25_scores(b.inverted, plan)
    norm = bm25_normalize(sc)
    ok = bool(norm) and max(norm.values()) <= 1.0 and min(norm.values()) >= 0
    return {"ok": ok, "detail": "n=%d" % len(norm)}


@reg.check(G, "混合检索命中正确小节")
def hybrid_hit():
    b = build_from_texts(SAMPLE)
    plan = compile_query(Query("缓存穿透怎么解决"))
    hits = hybrid_search(b.chunks, b.inverted, b.positional, plan, top_k=3)
    ok = bool(hits) and "缓存穿透" in hits[0].chunk.heading
    return {"ok": ok, "detail": hits[0].chunk.heading if hits else "none"}


@reg.check(G, "排序确定性（两次同序）")
def hybrid_deterministic():
    b = build_from_texts(SAMPLE)
    plan = compile_query(Query("令牌桶限流"))
    a = [h.chunk.chunk_id for h in hybrid_search(
        b.chunks, b.inverted, b.positional, plan, top_k=3)]
    c = [h.chunk.chunk_id for h in hybrid_search(
        b.chunks, b.inverted, b.positional, plan, top_k=3)]
    return {"ok": a == c, "detail": ",".join(a[:2])}


@reg.check(G, "覆盖分：全命中 1.0 / 半命中 <0.5")
def coverage():
    full = coverage_of("增量 失败 回滚", ["增量", "失败", "回滚"])
    half = coverage_of("增量", ["增量", "失败"])
    return {"ok": full == 1.0 and 0 < half < 0.5,
            "detail": "%.2f/%.2f" % (full, half)}
