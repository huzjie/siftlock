"""索引序列化：JSON 编解码 + 原子写盘。

落盘格式要求：
- 顶层带 `format_version`（不匹配拒绝加载，宁可报错不可错读）；
- `manifest` 里带 chunk 顺序与内容 hash —— 加载时重算一次 hash，
  不一致直接报 IndexError（索引被改过/半截写盘都能抓到）。
"""
import json
import os
import tempfile
from typing import Dict, List, Optional, Tuple

from ..contract.errors import IndexError as SiftIndexError

FORMAT_VERSION = 2


def _atomic_write(path: str, data: bytes) -> None:
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def save_index(path: str, payload: Dict) -> None:
    payload = dict(payload)
    payload["format_version"] = FORMAT_VERSION
    body = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")
    _atomic_write(path, body)


def load_index(path: str) -> Dict:
    if not os.path.isfile(path):
        raise SiftIndexError("索引文件不存在：%s" % path)
    with open(path, "rb") as f:
        raw = f.read()
    try:
        data = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise SiftIndexError("索引不是合法 JSON：%s" % exc)
    v = data.get("format_version")
    if v != FORMAT_VERSION:
        raise SiftIndexError(
            "索引格式版本不匹配（文件 %r，当前 %r）" % (v, FORMAT_VERSION))
    return data


def verify_manifest(manifest: List[Dict], chunks: List[Dict]) -> List[str]:
    """重算 chunk hash，返回不一致项（空列表 = 通过）。"""
    from ..contract.canonical import digest
    bad = []
    if len(manifest) != len(chunks):
        bad.append("manifest 数与 chunks 数不一致")
        return bad
    for m in manifest:
        c = chunks[m.get("i", -1)] if 0 <= m.get("i", -1) < len(chunks) else None
        if c is None:
            bad.append("manifest 指向不存在的 chunk：%r" % m.get("id"))
            continue
        expect = digest({"doc": c.get("doc_id"), "heading": c.get("heading"),
                         "text": c.get("text")}, 16)
        if expect != c.get("hash"):
            bad.append("chunk %s 内容指纹不一致" % c.get("chunk_id"))
    return bad


def index_fingerprint(chunks: List[Dict]) -> str:
    from ..contract.canonical import digest
    return digest([c.get("hash") for c in chunks], 16)
