"""contract 层单测：模型、裁决、token、切分。"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from siftlock.contract.canonical import (canonical_json, digest,  # noqa: E402
                                         normalize_text)
from siftlock.contract.models import (Chunk, Query, Sentence,  # noqa: E402
                                      Term)
from siftlock.contract.text import (cjk_bigrams, cjk_chars,  # noqa: E402
                                    count_overlaps, find_spans,
                                    tokenize_terms)
from siftlock.contract.tokens import estimate_tokens  # noqa: E402
from siftlock.contract.verdict import (Verdict, combine,  # noqa: E402
                                       combine_all, is_fail_closed)


class TestCanonical(unittest.TestCase):
    def test_sort_keys(self):
        self.assertEqual(canonical_json({"b": 1, "a": 2}), '{"a":2,"b":1}')

    def test_digest_stable(self):
        self.assertEqual(digest({"x": 1, "y": 2}), digest({"y": 2, "x": 1}))

    def test_digest_length(self):
        self.assertEqual(len(digest({"a": 1}, 12)), 12)

    def test_unicode_not_escaped(self):
        self.assertIn("中", canonical_json({"k": "中文"}))

    def test_normalize_text(self):
        self.assertEqual(normalize_text("  a   b \n c "), "a b c")

    def test_normalize_none(self):
        self.assertEqual(normalize_text(None), "")


class TestVerdict(unittest.TestCase):
    def test_rank(self):
        self.assertIs(combine("allow", "ask"), Verdict.ASK)
        self.assertIs(combine("ask", "deny"), Verdict.DENY)
        self.assertIs(combine("deny", "error"), Verdict.ERROR)

    def test_fail_closed(self):
        self.assertFalse(is_fail_closed("allow"))
        self.assertTrue(is_fail_closed("ask"))
        self.assertTrue(is_fail_closed("deny"))
        self.assertTrue(is_fail_closed("error"))

    def test_combine_all_empty(self):
        self.assertIs(combine_all([]), Verdict.ALLOW)

    def test_combine_all(self):
        self.assertIs(combine_all(["ask", "allow", "deny"]), Verdict.DENY)


class TestTokens(unittest.TestCase):
    def test_chinese_count(self):
        self.assertGreaterEqual(estimate_tokens("缓存穿透"), 1)

    def test_mixed_count(self):
        n = estimate_tokens("中文测试 hello world")
        self.assertTrue(3 <= n <= 20)

    def test_empty(self):
        self.assertEqual(estimate_tokens(""), 0)
        self.assertEqual(estimate_tokens("   "), 0)

    def test_deterministic(self):
        text = "缓存穿透是指查询不存在的数据 hello world 123"
        self.assertEqual(estimate_tokens(text), estimate_tokens(text))


class TestText(unittest.TestCase):
    def test_bigrams(self):
        self.assertEqual(cjk_bigrams("缓存穿透"), ["缓存", "存穿", "穿透"])

    def test_chars(self):
        self.assertIn("缓", cjk_chars("缓存穿透"))

    def test_tokenize_terms_kinds(self):
        kinds = {k for _w, k in tokenize_terms("缓存穿透 gpt-4o")}
        self.assertTrue({"phrase", "char", "word"} <= kinds)

    def test_overlaps(self):
        self.assertEqual(count_overlaps("缓存穿透", ["缓存", "不存在的"]), 1)

    def test_spans(self):
        spans = find_spans("缓存穿透缓存", ["缓存"])
        self.assertEqual(len(spans), 2)


class TestModels(unittest.TestCase):
    def test_chunk_id_required(self):
        with self.assertRaises(ValueError):
            Chunk("", "d", "h", 1, "t", 0, 1)

    def test_chunk_bad_span(self):
        with self.assertRaises(ValueError):
            Chunk("c", "d", "h", 1, "t", 5, 1)

    def test_chunk_hash_default(self):
        c = Chunk("c", "d", "h", 1, "t", 0, 1)
        self.assertEqual(len(c.hash), 16)

    def test_query_defaults(self):
        q = Query("x")
        self.assertEqual(q.top_k, 8)
        self.assertFalse(q.external)

    def test_term_dict(self):
        t = Term("缓存", 1.2, "phrase")
        self.assertEqual(t.as_dict()["word"], "缓存")

    def test_sentence(self):
        self.assertEqual(Sentence("a", 0, 1).end, 1)


if __name__ == "__main__":
    unittest.main()
