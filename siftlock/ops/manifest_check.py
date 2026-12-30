"""索引档案检查：给运维一个「索引是不是当前状态的」判定。"""
import os
from typing import Dict

from ..index.payload import payload_stats, read_payload


def verify_index_files(pattern_dir: str) -> Dict:
    """目录下全部 *.json 索引逐个检查可读 + manifest 一致。"""
    if not os.path.isdir(pattern_dir):
        return {"ok": False, "detail": "dir not found: %s" % pattern_dir}
    rows = []
    for fn in sorted(os.listdir(pattern_dir)):
        if not fn.endswith(".json"):
            continue
        p = os.path.join(pattern_dir, fn)
        try:
            st = payload_stats(read_payload(p))
            rows.append({"file": fn, "ok": True, **st})
        except Exception as exc:                    # noqa: BLE001
            rows.append({"file": fn, "ok": False, "error": str(exc)})
    ok = bool(rows) and all(r["ok"] for r in rows)
    return {"ok": ok, "files": rows}
