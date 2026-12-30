"""matrix 层单测：权重 / 评分 / 预算装配 / MMR。"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from siftlock.contract.errors import BudgetExceeded  # noqa: E402
from siftlock.contract.models import Chunk, Evidence, Hit  # noqa: E402
from siftlock.matrix.assembly import (evidence_from_hit, fit_check,  # noqa: E402
                                      pack, total_tokens, utilization)
from siftlock.matrix.mmr import (diversity_ratio, duplicates,  # noqa: E402
                                 grams, jaccard, mmr_select)
from siftlock.matrix.scorer import (atoms_of, auth_atom, fresh_atom,  # noqa: E402
                                    rank_by_matrix, risk_atom, score_hits)
from siftlock.matrix.weights import (DEFAULT_PROFILE, PROFILES,  # noqa: E402
                                     WEIGHT_ROWS, explain, length_fitness,
                                     recency_decay, score, weights_for)


def _chunk(text="缓存穿透的解法", cid="d/a"):
    return Chunk(cid, "d", "a", 2, text, 0, len(text), hash="h-" + cid)


def _hit(score=0.9, text="缓存穿透的解法"):
    return Hit(_chunk(text), score, {"cover": 0.5})


class TestWeights(unittest.TestCase):
    def test_weights_normalized(self):
        for p in PROFILES:
            self.assertAlmostEqual(sum(weights_for(p).values()), 1.0, places=4)

    def test_unknown_profile(self):
        with self.assertRaises(KeyError):
            weights_for("no-such-profile")

    def test_score_nonneg(self):
        self.assertGreater(score({"rel": 1.0}), 0)

    def test_explain_len(self):
        self.assertEqual(len(explain({})), len(WEIGHT_ROWS))

    def test_length_fitness_peak(self):
        self.assertEqual(length_fitness(300), 1.0)

    def test_length_fitness_decay(self):
        self.assertLess(length_fitness(2000), 1.0)

    def test_length_fitness_zero(self):
        self.assertEqual(length_fitness(0), 0.0)

    def test_recency_decay(self):
        self.assertEqual(recency_decay(0), 1.0)
        self.assertLess(recency_decay(90), 1.0)

    def test_default_profile_exists(self):
        self.assertIn(DEFAULT_PROFILE, PROFILES)


class TestScorer(unittest.TestCase):
    def test_auth_atom(self):
        self.assertGreater(auth_atom("official"), auth_atom("external"))

    def test_auth_default(self):
        self.assertEqual(auth_atom(""), 0.5)

    def test_fresh_neutral(self):
        self.assertEqual(fresh_atom(0), 0.5)

    def test_risk_atom(self):
        self.assertEqual(risk_atom("allow"), 1.0)
        self.assertLess(risk_atom("deny"), 1.0)

    def test_atoms_of(self):
        a = atoms_of(_hit(), {"authority": "official", "age_days": 10})
        self.assertIn("rel", a)
        self.assertEqual(len(a), 7)

    def test_score_hits(self):
        rows = score_hits([_hit()])
        self.assertEqual(len(rows), 1)
        self.assertGreater(rows[0]["score"], 0)

    def test_rank_deterministic(self):
        h1 = Hit(_chunk("同文本", "d/a"), 0.5, {})
        h2 = Hit(_chunk("同文本", "d/b"), 0.5, {})
        ranked = rank_by_matrix(score_hits([h1, h2]))
        self.assertEqual(ranked[0]["chunk_id"], "d/a")

    def test_consent_atom(self):
        a = atoms_of(_hit(), {"external": True})
        self.assertLess(a["consent"], 1.0)


class TestAssembly(unittest.TestCase):
    def test_evidence_from_hit(self):
        e = evidence_from_hit(_hit())
        self.assertEqual(e.tier, "full")
        self.assertGreater(e.tokens, 0)

    def test_pack_full(self):
        e = Evidence("e1", _hit(), "缓存穿透的解法" * 5, 0, 100, 40)
        kept, dropped = pack([e], 5000)
        self.assertEqual(len(kept), 1)
        self.assertEqual(kept[0].tier, "full")
        self.assertFalse(dropped)

    def test_pack_summary(self):
        text = "第一句是摘要。" + "很长的内容" * 50
        e = Evidence("e1", _hit(text), text, 0, len(text), 200)
        kept, dropped = pack([e], 20)
        self.assertEqual(kept[0].tier, "summary")
        self.assertLess(kept[0].tokens, e.tokens)

    def test_pack_drop_visible(self):
        text = "一句话没有句号" * 30
        e = Evidence("e1", _hit(text), text, 0, len(text), 600)
        kept, dropped = pack([e], 5)
        self.assertFalse(kept)
        self.assertEqual(len(dropped), 1)
        self.assertIn("exceeds", dropped[0]["reason"])

    def test_pack_budget_positive(self):
        with self.assertRaises(BudgetExceeded):
            pack([], 0)

    def test_total_tokens(self):
        e = Evidence("e1", _hit(), "abc", 0, 3, 10)
        self.assertEqual(total_tokens([e, e]), 20)

    def test_utilization(self):
        e = Evidence("e1", _hit(), "abc", 0, 3, 10)
        self.assertEqual(utilization([e], 20), 0.5)

    def test_fit_check(self):
        e = Evidence("e1", _hit(), "abc", 0, 3, 10)
        self.assertTrue(fit_check([e], 10))
        self.assertFalse(fit_check([e], 5))


class TestMmr(unittest.TestCase):
    def test_grams(self):
        self.assertTrue(grams("缓存穿透"))

    def test_jaccard_self(self):
        g = grams("缓存穿透")
        self.assertEqual(jaccard(g, g), 1.0)

    def test_jaccard_empty(self):
        self.assertEqual(jaccard(set(), set()), 0.0)

    def test_mmr_select(self):
        texts = ["缓存穿透的解法" * 2, "令牌桶限流按 key 计数" * 2]
        hits = [Hit(_chunk(t, "d/%d" % i), 0.9 - i * 0.1, {})
                for i, t in enumerate(texts)]
        sel = mmr_select(hits, texts, 0.7, k=2)
        self.assertEqual(sorted(sel), [0, 1])

    def test_mmr_lambda_bounds(self):
        with self.assertRaises(ValueError):
            mmr_select([], [], 1.5, k=2)

    def test_mmr_empty(self):
        self.assertEqual(mmr_select([], [], 0.7, k=2), [])

    def test_diversity_ratio(self):
        self.assertGreater(diversity_ratio([0, 1], ["缓存穿透", "令牌桶限流"]), 0.5)

    def test_duplicates(self):
        texts = ["缓存穿透的解法" * 2, "缓存穿透的解法" * 2]
        dups = duplicates([0, 1], texts, 0.8)
        self.assertEqual(len(dups), 1)


if __name__ == "__main__":
    unittest.main()
