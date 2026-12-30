"""索引 payload 读取：磁盘 JSON → 检索视图（IndexView）。

`IndexView` 定义在 runtime/gateway（更高层），这里只负责把 payload 解析成
「裸 dict」，由调用方包成 IndexView —— 避免 index 层反向依赖 runtime。
"""
import os
from typing import Dict, List, Optional

from ..contract.errors import IndexError as SiftIndexError
from .store import load_index, verify_manifest


def read_payload(path: str, verify: bool = True) -> Dict:
    """读索引文件并（默认）校验 manifest 指纹。"""
    if not os.path.isfile(path):
        raise SiftIndexError("索引文件不存在：%s" % path)
    payload = load_index(path)
    if verify:
        bad = verify_manifest(payload.get("manifest", []),
                              payload.get("chunks", []))
        if bad:
            raise SiftIndexError("索引校验失败：%s" % "; ".join(bad[:3]))
    return payload


def payload_stats(payload: Dict) -> Dict:
    return {"chunks": len(payload.get("chunks", [])),
            "documents": len(payload.get("documents", [])),
            "terms": len((payload.get("inverted") or {}).get("postings", {})),
            "fingerprint": payload.get("fingerprint", "")}


def chunk_map(payload: Dict) -> Dict[str, Dict]:
    return {c.get("chunk_id"): c for c in payload.get("chunks", [])}
