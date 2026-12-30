"""retrieve 层单测：查询编译 / BM25 / 结构 / 覆盖 / 近邻 / 混合。"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from siftlock.contract.models import Query  # noqa: E402
from siftlock.index.builder import build_from_texts  # noqa: E402
from siftlock.retrieve.bm25 import (bm25_normalize, bm25_scores,  # noqa: E402
                                    explain, score_chunk)
from siftlock.retrieve.coverage import coverage_of, unmet  # noqa: E402
from siftlock.retrieve.hybrid import combine_weights, hybrid_search  # noqa: E402
from siftlock.retrieve.proximity import proximity_of  # noqa: E402
from siftlock.retrieve.query import (compile_query,  # noqa: E402
                                     expanded_terms)
from siftlock.retrieve.structural import (heading_score,  # noqa: E402
                                          structural_scores)

SAMPLE = {
    "a.md": "# 缓存\n\n## 缓存穿透\n\n缓存穿透是指查询不存在的数据，每次打到数据库。\n\n"
            "## 缓存击穿\n\n热点 key 过期瞬间大量请求打进来。\n",
    "b.md": "# 网关\n\n## 限流\n\n令牌桶限流按 key 维度计数，桶容量和速率可配置。\n",
}


class TestQueryCompile(unittest.TestCase):
    def test_quoted_weight(self):
        plan = compile_query(Query('"缓存穿透" 怎么解决'))
        self.assertEqual(plan.terms[0].word, "缓存穿透")
        self.assertEqual(plan.terms[0].weight, 2.0)

    def test_ascii_word_weight(self):
        plan = compile_query(Query("gpt-4o 是什么"))
        kinds = {t.word: t.weight for t in plan.terms}
        self.assertEqual(kinds.get("gpt-4o"), 1.5)

    def test_bigram_weight(self):
        plan = compile_query(Query("怎样降级"))
        self.assertTrue(any(t.kind == "phrase" and t.weight == 1.2
                            for t in plan.terms))

    def test_char_weight(self):
        plan = compile_query(Query("缓存"))
        self.assertTrue(any(t.kind == "char" and t.weight == 0.8
                            for t in plan.terms))

    def test_empty_note(self):
        plan = compile_query(Query("   "))
        self.assertIn("empty query", plan.notes)

    def test_plan_hash_stable(self):
        a = compile_query(Query("缓存穿透")).source_hash
        b = compile_query(Query("缓存穿透")).source_hash
        self.assertEqual(a, b)

    def test_requires(self):
        plan = compile_query(Query("x", require_all=("a", "b")))
        self.assertEqual(plan.requires, ("a", "b"))

    def test_expanded_terms(self):
        plan = compile_query(Query("缓存穿透"))
        self.assertIn("缓存", expanded_terms(plan))


class TestBm25(unittest.TestCase):
    def test_scores_positive(self):
        b = build_from_texts(SAMPLE)
        sc = bm25_scores(b.inverted, compile_query(Query("缓存穿透")))
        self.assertTrue(all(v >= 0 for v in sc.values()))

    def test_normalize_range(self):
        b = build_from_texts(SAMPLE)
        sc = bm25_scores(b.inverted, compile_query(Query("缓存穿透")))
        norm = bm25_normalize(sc)
        self.assertTrue(max(norm.values()) <= 1.0)

    def test_normalize_empty(self):
        self.assertEqual(bm25_normalize({}), {})

    def test_score_chunk(self):
        b = build_from_texts(SAMPLE)
        s = score_chunk(b.inverted, 0, compile_query(Query("缓存")))
        self.assertGreater(s, 0)

    def test_explain(self):
        b = build_from_texts(SAMPLE)
        plan = compile_query(Query("缓存穿透"))
        e = explain(b.inverted, 0, plan.terms[0])
        self.assertIn("tf", e)


class TestStructural(unittest.TestCase):
    def test_heading_score(self):
        score = heading_score({"heading": "缓存穿透", "level": 2},
                              compile_query(Query("缓存穿透")))
        self.assertGreater(score, 0)

    def test_heading_level_decay(self):
        plan = compile_query(Query("缓存穿透"))
        deep = heading_score({"heading": "缓存穿透", "level": 4}, plan)
        shallow = heading_score({"heading": "缓存穿透", "level": 1}, plan)
        self.assertGreater(shallow, deep)

    def test_structural_scores(self):
        b = build_from_texts(SAMPLE)
        st = structural_scores(b.chunks, compile_query(Query("缓存穿透")))
        self.assertTrue(st)


class TestCoverage(unittest.TestCase):
    def test_full(self):
        self.assertEqual(coverage_of("增量 失败", ["增量", "失败"]), 1.0)

    def test_partial(self):
        v = coverage_of("增量", ["增量", "失败"])
        self.assertTrue(0 < v < 0.5)

    def test_none(self):
        self.assertEqual(coverage_of("无关", ["增量"]), 0.0)

    def test_empty_requires(self):
        self.assertEqual(coverage_of("任何", []), 0.0)

    def test_unmet(self):
        plan = compile_query(Query("x", require_all=("a", "b")))
        self.assertIn("b", unmet(plan, ["a 已覆盖"]))


class TestProximity(unittest.TestCase):
    def test_proximity_of(self):
        b = build_from_texts(SAMPLE)
        plan = compile_query(Query("缓存穿透"))
        self.assertGreater(proximity_of(b.positional, 0, plan), 0)

    def test_no_words(self):
        b = build_from_texts(SAMPLE)
        plan = compile_query(Query("gpt"))
        self.assertEqual(proximity_of(b.positional, 0, plan), 0.0)


class TestHybrid(unittest.TestCase):
    def test_hybrid_hit(self):
        b = build_from_texts(SAMPLE)
        plan = compile_query(Query("缓存穿透怎么解决"))
        hits = hybrid_search(b.chunks, b.inverted, b.positional, plan,
                             top_k=3)
        self.assertTrue(hits)
        self.assertIn("缓存穿透", hits[0].chunk.heading)

    def test_deterministic(self):
        b = build_from_texts(SAMPLE)
        plan = compile_query(Query("令牌桶限流"))
        a = [h.chunk.chunk_id for h in hybrid_search(
            b.chunks, b.inverted, b.positional, plan, top_k=3)]
        c = [h.chunk.chunk_id for h in hybrid_search(
            b.chunks, b.inverted, b.positional, plan, top_k=3)]
        self.assertEqual(a, c)

    def test_empty_chunks(self):
        self.assertEqual(hybrid_search([], None, None, None), [])

    def test_combine_weights(self):
        s = combine_weights({"bm25": 1.0})
        self.assertGreater(s, 0)

    def test_weights_override(self):
        a = combine_weights({"bm25": 1.0})
        c = combine_weights({"bm25": 1.0}, {"bm25": 0.0})
        self.assertNotEqual(a, c)


if __name__ == "__main__":
    unittest.main()
