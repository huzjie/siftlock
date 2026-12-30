"""sift 层单测：读取 / 切块 / 分句 / 结构 / 基准。"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from siftlock.contract.errors import ParseError  # noqa: E402
from siftlock.contract.models import Document  # noqa: E402
from siftlock.sift.benchmark import average_length, bm25_tf, doc_length, idf  # noqa: E402
from siftlock.sift.chunker import (chunk_document, load_document,  # noqa: E402
                                   split_sentences)
from siftlock.sift.reader import (count_external_links, read_file,  # noqa: E402
                                  list_documents)
from siftlock.sift.structure import (chunk_density, document_outline,  # noqa: E402
                                     heading_chain, section_tree, stats)


class TestReader(unittest.TestCase):
    def test_read_md(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "a.md")
        with open(p, "w", encoding="utf-8") as f:
            f.write("# 标题\n\n## 小节\n\n正文内容。\n")
        title, text, fmt = read_file(p)
        self.assertEqual(fmt, "md")
        self.assertEqual(title, "标题")

    def test_read_html(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "a.html")
        with open(p, "w", encoding="utf-8") as f:
            f.write("<html><head><title>网页</title></head><body><h1>Hi</h1>"
                    "<p>正文</p></body></html>")
        title, text, fmt = read_file(p)
        self.assertEqual(fmt, "html")
        self.assertEqual(title, "网页")
        self.assertNotIn("<p>", text)

    def test_read_missing(self):
        with self.assertRaises(ParseError):
            read_file("/no/such/file.md")

    def test_list_documents(self):
        d = tempfile.mkdtemp()
        for n in ("a.md", "b.txt", "c.py"):
            with open(os.path.join(d, n), "w", encoding="utf-8") as f:
                f.write("x")
        files = list_documents(d)
        self.assertEqual(len(files), 2)

    def test_external_links(self):
        n, unknown = count_external_links("[x](http://evil.example.com/a)")
        self.assertEqual(n, 1)
        self.assertTrue(unknown)


class TestChunker(unittest.TestCase):
    def test_split_sentences(self):
        s = split_sentences("第一句。第二句！")
        self.assertGreaterEqual(len(s), 2)

    def test_chunk_boundaries(self):
        text = "# T\n\n## 甲\n\n甲的内容。\n\n## 乙\n\n乙的内容。\n"
        doc = Document("d", "T", "p.md", text)
        chunks = chunk_document(doc)
        self.assertEqual([c.heading for c in chunks], ["甲", "乙"])

    def test_chunk_offsets(self):
        text = "## 甲\n\n甲的内容。\n"
        doc = Document("d", "T", "p.md", text)
        c = chunk_document(doc)[0]
        self.assertEqual(text[c.start:c.end], c.text)

    def test_chunk_hash_stable(self):
        doc = Document("d", "T", "p.md", "## 甲\n\n内容。\n")
        a = chunk_document(doc)[0].hash
        b = chunk_document(doc)[0].hash
        self.assertEqual(a, b)

    def test_load_document(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "x.md")
        with open(p, "w", encoding="utf-8") as f:
            f.write("# 标题\n\n## 甲\n\n内容。\n")
        doc = load_document(p)
        self.assertEqual(doc.title, "标题")
        self.assertTrue(doc.chunks)

    def test_hash_year(self):
        doc = Document("d", "T", "p.md", "## 甲\n\n内容。\n")
        self.assertEqual(len(chunk_document(doc)[0].hash), 16)


class TestStructure(unittest.TestCase):
    TEXT = "# T\n\n## A\n\n### A1\n\n正文\n\n## B\n\n正文\n"

    def test_heading_chain(self):
        doc = Document("d", "T", "p", self.TEXT)
        self.assertEqual(len(heading_chain(doc)), 4)

    def test_section_tree(self):
        doc = Document("d", "T", "p", self.TEXT)
        tree = section_tree(doc)
        self.assertIn("A", tree["T"])

    def test_outline(self):
        doc = Document("d", "T", "p", self.TEXT)
        self.assertIn("A", document_outline(doc))

    def test_density(self):
        doc = Document("d", "T", "p", self.TEXT)
        self.assertGreater(chunk_density(doc), 0)

    def test_stats(self):
        doc = Document("d", "T", "p", self.TEXT, chunks=tuple())
        st = stats(doc)
        self.assertEqual(st["headings"], 4)


class TestBenchmark(unittest.TestCase):
    def test_doc_length(self):
        self.assertGreater(doc_length("缓存穿透 hello"), 0)

    def test_avg_length(self):
        self.assertGreater(average_length([]), 0)

    def test_idf_positive(self):
        self.assertGreater(idf(10, 3), 0)

    def test_bm25_tf(self):
        self.assertGreater(bm25_tf(3, 10, 20.0), 0)

    def test_bm25_tf_zero(self):
        self.assertEqual(bm25_tf(0, 10, 20.0), 0)


if __name__ == "__main__":
    unittest.main()
