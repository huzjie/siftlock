"""自检组 index：倒排 / 位置 / 序列化 / manifest。"""
from ..contract.canonical import digest
from ..index.builder import build_from_texts
from ..index.postings import InvertedIndex, extract_terms
from ..index.positional import PositionalIndex, proximity_score
from ..index.store import FORMAT_VERSION, verify_manifest
from . import registry as reg

G = "index"


@reg.check(G, "倒排 df/N/avgdl")
def inverted_stats():
    idx = InvertedIndex()
    idx.add(0, "缓存穿透的解法是缓存空值")
    idx.add(1, "另一个文档")
    return {"ok": idx.df("缓存") >= 1 and idx.n_docs == 2
            and idx.avgdl > 0, "detail": "df=%d avgdl=%.1f" % (
                idx.df("缓存"), idx.avgdl)}


@reg.check(G, "位置索引短语命中")
def positional_phrase():
    p = PositionalIndex()
    p.add(0, "缓存穿透的解法")
    ok = p.has_phrase(0, "缓存", "穿透")
    return {"ok": ok, "detail": str(p.min_span(0, "缓存", "穿透"))}


@reg.check(G, "构建幂等（fingerprint 稳定）")
def build_idempotent():
    texts = {"a.md": "# T\n\n## S\n\n内容。"}
    a = build_from_texts(texts)
    b = build_from_texts(texts)
    return {"ok": a.fingerprint == b.fingerprint, "detail": a.fingerprint[:8]}


@reg.check(G, "manifest 指纹校验")
def manifest_verify():
    b = build_from_texts({"a.md": "# T\n\n## S\n\n内容。"})
    payload = b.as_payload()
    bad = verify_manifest(payload["manifest"], payload["chunks"])
    return {"ok": not bad, "detail": "%d chunks" % len(payload["chunks"])}


@reg.check(G, "格式版本常量")
def format_version():
    return {"ok": FORMAT_VERSION >= 2, "detail": str(FORMAT_VERSION)}
