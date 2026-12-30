"""自检组 matrix：权重 / 预算装配 / MMR / 打分。"""
from ..contract.models import Chunk, Evidence, Hit
from ..matrix.assembly import pack
from ..matrix.mmr import jaccard, mmr_select, grams
from ..matrix.scorer import rank_by_matrix, score_hits
from ..matrix.weights import PROFILES, length_fitness, weights_for
from . import registry as reg

G = "matrix"


@reg.check(G, "权重矩阵归一化")
def weights_norm():
    ok = all(abs(sum(weights_for(p).values()) - 1.0) < 1e-6 for p in PROFILES)
    return {"ok": ok, "detail": "%d profiles" % len(PROFILES)}


@reg.check(G, "长度适中度：短<长<适中")
def len_fitness():
    return {"ok": length_fitness(50) > length_fitness(2000)
            and length_fitness(300) == 1.0,
            "detail": "%.2f" % length_fitness(300)}


@reg.check(G, "预算装配降级为 summary")
def pack_summary():
    c = Chunk("d/x", "d", "x", 2, "第一句是摘要。后面还有很长的一段内容。" * 8,
              0, 200, hash="h")
    e = Evidence("e1", Hit(c, 0.9, {}), c.text, 0, len(c.text), 120)
    kept, dropped = pack([e], 30)
    return {"ok": (not dropped) and bool(kept)
            and kept[0].tier == "summary", "detail": kept[0].tier if kept else "none"}


@reg.check(G, "预算不足则丢弃且可见")
def pack_drop():
    # 摘要档也装不下：首句 300 字，预算只有 5 token
    c = Chunk("d/x", "d", "x", 2, "这是一句很长的话没有句号" * 30, 0, 300,
              hash="h")
    e = Evidence("e1", Hit(c, 0.9, {}), c.text, 0, len(c.text), 600)
    kept, dropped = pack([e], 5)
    return {"ok": not kept and len(dropped) == 1,
            "detail": str(dropped[:1])}


@reg.check(G, "MMR 选满 k 且确定性")
def mmr_basic():
    texts = ["缓存穿透是指查询不存在的数据" * 3, "令牌桶限流按 key 计数" * 3]
    hits = [Hit(Chunk("d/a", "d", "a", 2, texts[0], 0, 10, hash="h1"), 0.9, {}),
            Hit(Chunk("d/b", "d", "b", 2, texts[1], 0, 10, hash="h2"), 0.8, {})]
    sel = mmr_select(hits, texts, 0.7, k=2)
    return {"ok": sorted(sel) == [0, 1], "detail": str(sel)}


@reg.check(G, "Jaccard 自身为 1")
def jaccard_self():
    g = grams("缓存穿透")
    return {"ok": jaccard(g, g) == 1.0, "detail": str(jaccard(g, g))}


@reg.check(G, "矩阵排序 tie-break 稳定")
def matrix_rank():
    c1 = Chunk("d/a", "d", "a", 2, "缓存穿透的解法", 0, 10, hash="h1")
    c2 = Chunk("d/b", "d", "b", 2, "缓存穿透的解法", 0, 10, hash="h2")
    rows = score_hits([Hit(c1, 0.5, {}), Hit(c2, 0.5, {})])
    ranked = rank_by_matrix(rows)
    return {"ok": ranked[0]["chunk_id"] == "d/a", "detail": ranked[0]["chunk_id"]}
