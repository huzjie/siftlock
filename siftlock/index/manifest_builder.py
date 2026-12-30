"""manifest 构建与校验：chunk 顺序、内容指纹、索引身份。

manifest 的作用：让「索引文件被改过」「半截写盘」「版本错位」在加载时
立刻被发现，而不是检索时静默给出错误排序。
"""
from typing import Dict, List

from ..contract.canonical import digest


def build_manifest(chunks: List[Dict]) -> List[Dict]:
    out = []
    for i, c in enumerate(chunks):
        out.append({"i": i, "id": c.get("chunk_id"),
                    "doc_id": c.get("doc_id"), "hash": c.get("hash", "")})
    return out


def manifest_digest(manifest: List[Dict]) -> str:
    return digest({"ids": [m.get("id") for m in manifest],
                   "hashes": [m.get("hash") for m in manifest]}, 16)


def verify_against(payload: Dict) -> List[str]:
    """用 payload 自带的 manifest 重算 hash，返回不一致项。"""
    problems = []
    manifest = payload.get("manifest") or []
    chunks = payload.get("chunks") or []
    if len(manifest) != len(chunks):
        problems.append("manifest(%d) != chunks(%d)" % (len(manifest),
                                                        len(chunks)))
        return problems
    for m in manifest:
        i = m.get("i", -1)
        if not (0 <= i < len(chunks)):
            problems.append("manifest index %r out of range" % i)
            continue
        c = chunks[i]
        expect = digest({"doc": c.get("doc_id"), "heading": c.get("heading"),
                         "text": c.get("text")}, 16)
        if expect != c.get("hash"):
            problems.append("chunk %s hash mismatch" % c.get("chunk_id"))
    return problems
