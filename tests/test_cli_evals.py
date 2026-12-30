"""cli / evals / config / render 层单测。"""
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from siftlock.config import (build_gateway, list_profiles,  # noqa: E402
                             load_profile, profile_to_weights)
from siftlock.contract.canonical import canonical_json, digest  # noqa: E402
from siftlock.contract.models import Chunk, Evidence, Hit  # noqa: E402
from siftlock.evals import registry as reg  # noqa: E402
from siftlock.evals.load_all import load_all  # noqa: E402
from siftlock.render.citation import (format_citation,  # noqa: E402
                                      parse_citation, quote_block,
                                      render_citations, strip_citation,
                                      validate_citation)
from siftlock.render.evidence import (evidence_brief, trim_text,  # noqa: E402
                                      render_evidence_block,
                                      render_evidence_compact,
                                      render_evidence_list)

PY = sys.executable


def _run(args):
    env = dict(os.environ)
    env["PYTHONPATH"] = ROOT + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run([PY, "-m", "siftlock"] + args, cwd=ROOT, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True)


class TestConfig(unittest.TestCase):
    def test_list_profiles(self):
        self.assertGreaterEqual(len(list_profiles()), 6)

    def test_load_profile(self):
        p = load_profile("standard")
        self.assertEqual(p["name"], "standard")

    def test_load_profile_missing(self):
        with self.assertRaises(Exception):
            load_profile("no-such-profile")

    def test_profile_weights(self):
        w = profile_to_weights(load_profile("strict-security"))
        self.assertIn("risk", w)

    def test_profile_unknown_key(self):
        from siftlock.contract.errors import ConfigError
        import json
        d = tempfile.mkdtemp()
        from siftlock import config
        orig = config.PROFILES_DIR
        config.PROFILES_DIR = d
        try:
            with open(os.path.join(d, "bad.json"), "w", encoding="utf-8") as f:
                json.dump({"name": "bad", "weights": {"nope": 1}}, f)
            with self.assertRaises(ConfigError):
                load_profile("bad")
        finally:
            config.PROFILES_DIR = orig

    def test_build_gateway(self):
        gw = build_gateway("standard")
        self.assertTrue(hasattr(gw, "run"))


class TestEvals(unittest.TestCase):
    def test_load_all(self):
        r = load_all()
        self.assertTrue(r["ok"])
        self.assertGreater(r["checks"], 30)

    def test_run_doctor(self):
        load_all()
        rep = reg.run_doctor()
        self.assertTrue(rep["ok"])
        self.assertEqual(rep["passed"], rep["total"])
        self.assertGreaterEqual(rep["groups"], 6)

    def test_registry_has_items(self):
        load_all()
        self.assertTrue(reg.load_all_groups())


class TestRender(unittest.TestCase):
    def _evidence(self):
        c = Chunk("d/a", "d", "a", 2, "缓存穿透是指查询不存在的数据。" * 3,
                  0, 60, hash="h")
        h = Hit(c, 0.9, {"cover": 1.0})
        return Evidence("e1", h, c.text, 0, len(c.text), 20)

    def test_format_citation(self):
        m = format_citation("doc1", "doc1/s1", 10, 42)
        self.assertEqual(m, "[doc1#doc1/s1 L10-L42]")

    def test_parse_citation(self):
        self.assertEqual(parse_citation("[doc1#doc1/s1 L10-L42]"),
                         ("doc1", "doc1/s1", 10, 42))

    def test_parse_bad(self):
        self.assertIsNone(parse_citation("not a citation"))

    def test_quote_block(self):
        self.assertIn("> ", quote_block("文本", "d", "c", 0, 2))

    def test_render_citations(self):
        self.assertIn("引用来源", render_citations([self._evidence()]))

    def test_strip_citation(self):
        self.assertEqual(strip_citation("文本[doc1#doc1/s1 L10-L42]"), "文本")

    def test_validate_citation(self):
        e = self._evidence()
        m = format_citation(e.hit.chunk.doc_id, e.hit.chunk.chunk_id,
                            e.start, e.end)
        self.assertTrue(validate_citation(m, [e]))
        self.assertFalse(validate_citation("[x#y L0-L1]", [e]))

    def test_trim_text(self):
        self.assertIn("截断", trim_text("a" * 100, 10))

    def test_render_evidence_block(self):
        self.assertIn("### ", render_evidence_block(self._evidence()))

    def test_render_evidence_list(self):
        self.assertIn("1.", render_evidence_list([self._evidence()]))

    def test_render_compact(self):
        self.assertIn("[1]", render_evidence_compact([self._evidence()]))

    def test_evidence_brief(self):
        self.assertTrue(evidence_brief(self._evidence()))


class TestCli(unittest.TestCase):
    def test_doctor(self):
        p = _run(["doctor"])
        self.assertEqual(p.returncode, 0)

    def test_version(self):
        p = _run(["version"])
        self.assertEqual(p.returncode, 0)
        self.assertIn("siftlock", p.stdout)

    def test_profile(self):
        p = _run(["profile"])
        self.assertEqual(p.returncode, 0)
        self.assertIn("standard", p.stdout)

    def test_index_and_sift(self):
        d = tempfile.mkdtemp()
        out = os.path.join(d, "i.json")
        p = _run(["index", "--docs", os.path.join(ROOT, "data", "docs"),
                  "--out", out])
        self.assertEqual(p.returncode, 0)
        p = _run(["sift", "缓存穿透怎么解决", "--index", out, "--json"])
        self.assertEqual(p.returncode, 0)
        self.assertIn('"verdict"', p.stdout)

    def test_simulate(self):
        d = tempfile.mkdtemp()
        out = os.path.join(d, "i.json")
        _run(["index", "--docs", os.path.join(ROOT, "data", "docs"),
              "--out", out])
        p = _run(["simulate", "--index", out])
        self.assertEqual(p.returncode, 0)
        self.assertIn("simulate 6/6", p.stdout)

    def test_render_md(self):
        d = tempfile.mkdtemp()
        out = os.path.join(d, "i.json")
        _run(["index", "--docs", os.path.join(ROOT, "data", "docs"),
              "--out", out])
        p = _run(["render", "缓存穿透", "--index", out, "--format", "md"])
        self.assertEqual(p.returncode, 0)
        self.assertIn("裁决", p.stdout)


if __name__ == "__main__":
    unittest.main()
