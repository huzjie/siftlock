"""index 层单测：倒排 / 位置 / 构建 / 序列化 / manifest。"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from siftlock.contract.errors import IndexError as SiftIndexError  # noqa: E402
from siftlock.index.builder import (build_from_directory,  # noqa: E402
                                    build_from_texts, stats)
from siftlock.index.payload import payload_stats, read_payload  # noqa: E402
from siftlock.index.positional import (PositionalIndex,  # noqa: E402
                                       proximity_score)
from siftlock.index.postings import (InvertedIndex,  # noqa: E402
                                     extract_terms)
from siftlock.index.store import (FORMAT_VERSION, load_index,  # noqa: E402
                                  save_index, verify_manifest)

SAMPLE = {
    "a.md": "# 缓存\n\n## 缓存穿透\n\n缓存穿透是指查询不存在的数据，每次打到数据库。\n\n"
            "## 缓存击穿\n\n热点 key 过期瞬间大量请求打进来。\n",
    "b.md": "# 网关\n\n## 限流\n\n令牌桶限流按 key 维度计数。\n",
}


class TestPostings(unittest.TestCase):
    def test_extract_terms(self):
        terms = extract_terms("缓存穿透 hello")
        self.assertIn("hello", terms)
        self.assertIn("缓存", terms)

    def test_df(self):
        idx = InvertedIndex()
        idx.add(0, "缓存穿透的解法")
        idx.add(1, "别的")
        # 只出现「缓存」这一个 term，所以 df=1（不是命中两个词）
        self.assertEqual(idx.df("缓存"), 1)
        self.assertEqual(idx.df("穿透"), 1)
        self.assertEqual(idx.df("不存在的词"), 0)

    def test_n_docs(self):
        idx = InvertedIndex()
        idx.add(0, "a")
        idx.add(1, "b")
        self.assertEqual(idx.n_docs, 2)

    def test_avgdl(self):
        idx = InvertedIndex()
        idx.add(0, "缓存穿透的解法")
        self.assertGreater(idx.avgdl, 1.0)

    def test_roundtrip(self):
        idx = InvertedIndex()
        idx.add(0, "缓存穿透")
        d = idx.to_dict()
        back = InvertedIndex.from_dict(d)
        self.assertEqual(back.df("缓存"), idx.df("缓存"))
        self.assertEqual(back.n_docs, idx.n_docs)


class TestPositional(unittest.TestCase):
    def test_positions(self):
        p = PositionalIndex()
        p.add(0, "缓存穿透的解法")
        self.assertTrue(p.positions_of(0, "缓存"))

    def test_min_span(self):
        p = PositionalIndex()
        p.add(0, "缓存穿透的解法")
        # 「缓存」在 0、「穿透」在 2（「穿」的下标），跨度 2
        self.assertEqual(p.min_span(0, "缓存", "穿透"), 2)

    def test_has_phrase(self):
        p = PositionalIndex()
        p.add(0, "缓存穿透的解法")
        self.assertTrue(p.has_phrase(0, "缓存", "穿透"))

    def test_roundtrip(self):
        p = PositionalIndex()
        p.add(0, "缓存穿透")
        back = PositionalIndex.from_dict(p.to_dict())
        self.assertEqual(back.positions_of(0, "缓存"),
                         p.positions_of(0, "缓存"))

    def test_proximity_score(self):
        self.assertGreater(proximity_score(1), proximity_score(10))
        self.assertEqual(proximity_score(100), 0.0)

    def test_missing_term(self):
        p = PositionalIndex()
        p.add(0, "缓存")
        self.assertEqual(p.min_span(0, "缓存", "不存在"), -1)


class TestBuilder(unittest.TestCase):
    def test_build_texts(self):
        b = build_from_texts(SAMPLE)
        self.assertGreater(len(b.chunks), 0)
        self.assertEqual(len(b.documents), 2)

    def test_build_idempotent(self):
        a = build_from_texts(SAMPLE).fingerprint
        b = build_from_texts(SAMPLE).fingerprint
        self.assertEqual(a, b)

    def test_build_directory(self):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "x.md"), "w", encoding="utf-8") as f:
            f.write("# T\n\n## S\n\n内容。\n")
        b = build_from_directory(d)
        self.assertGreater(len(b.chunks), 0)

    def test_stats(self):
        st = stats(build_from_texts(SAMPLE))
        self.assertIn("chunks", st)
        self.assertIn("fingerprint", st)

    def test_payload_fields(self):
        payload = build_from_texts(SAMPLE).as_payload()
        for k in ("chunks", "documents", "manifest", "inverted",
                  "positional", "fingerprint"):
            self.assertIn(k, payload)

    def test_payload_stats(self):
        payload = build_from_texts(SAMPLE).as_payload()
        st = payload_stats(payload)
        self.assertGreater(st["chunks"], 0)


class TestStore(unittest.TestCase):
    def test_save_load(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "i.json")
        b = build_from_texts(SAMPLE)
        save_index(p, b.as_payload())
        loaded = load_index(p)
        self.assertEqual(loaded["format_version"], FORMAT_VERSION)

    def test_load_missing(self):
        with self.assertRaises(SiftIndexError):
            load_index("/no/such/index.json")

    def test_format_version_mismatch(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "bad.json")
        save_index(p, {"chunks": []})
        with open(p, encoding="utf-8") as f:
            data = f.read().replace('"format_version":2', '"format_version":1')
        with open(p, "w", encoding="utf-8") as f:
            f.write(data)
        with self.assertRaises(SiftIndexError):
            load_index(p)

    def test_verify_manifest_ok(self):
        b = build_from_texts(SAMPLE)
        payload = b.as_payload()
        self.assertEqual(verify_manifest(payload["manifest"],
                                         payload["chunks"]), [])

    def test_verify_manifest_tamper(self):
        b = build_from_texts(SAMPLE)
        payload = b.as_payload()
        payload["chunks"][0]["text"] = "被改过"
        self.assertIn("指纹", verify_manifest(payload["manifest"],
                                            payload["chunks"])[0])

    def test_read_payload(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "i.json")
        save_index(p, build_from_texts(SAMPLE).as_payload())
        payload = read_payload(p)
        self.assertTrue(payload["chunks"])


if __name__ == "__main__":
    unittest.main()
