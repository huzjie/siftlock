"""规范化 + 内容寻址摘要。

两条纪律：
1. 键排序 + 紧凑分隔 + 不转义非 ASCII —— 同一份数据两次算同一个摘要；
2. 摘要用 sha256，原文不进摘要（输出恒等长，不泄内容）。
"""
import hashlib
import json
from typing import Any, Dict, List


def canonical_json(obj: Any) -> str:
    """稳定序列化：键排序、无空格、非 ASCII 不转义。"""
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def canonical_bytes(obj: Any) -> bytes:
    return canonical_json(obj).encode("utf-8")


def digest(obj: Any, length: int = 16) -> str:
    """内容寻址摘要（默认 16 位十六进制）。"""
    if length < 8 or length > 64:
        raise ValueError("digest length must be in [8, 64]")
    return hashlib.sha256(canonical_bytes(obj)).hexdigest()[:length]


def short_hash(text: str, length: int = 12) -> str:
    if not isinstance(text, str):
        raise TypeError("short_hash expects str")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:length]


def normalize_text(text: str) -> str:
    """规范化空白：连续空白压成一个空格、去首尾。
    注意：中文内部不加空格，压缩只作用于「空白字符」本身。
    """
    if text is None:
        return ""
    return " ".join(str(text).split())


def stable_sorted(items: List[Any], key) -> List[Any]:
    """稳定排序：分数降序 + key 升序（tie-break 必须确定性）。"""
    return sorted(items, key=lambda it: (-key(it)[0], key(it)[1]))
