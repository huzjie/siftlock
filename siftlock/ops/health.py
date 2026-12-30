"""健康检查：结构 + 索引 + 账本三项。"""
import os
from typing import Dict

from ..index.payload import payload_stats, read_payload
from ..runtime.ledger import Ledger

REQUIRED = ("README.md", "LICENSE", "pyproject.toml", "siftlock",
            "configs", "schemas", "corpora", "examples", "tests", "docs",
            "deploy", "tools")


def structure_check(root: str) -> Dict:
    missing = [r for r in REQUIRED if not os.path.exists(os.path.join(root, r))]
    return {"ok": not missing, "detail": "missing=%s" % ",".join(missing)
            if missing else "all present"}


def index_check(path: str) -> Dict:
    if not os.path.isfile(path):
        return {"ok": False, "detail": "index not found: %s" % path}
    try:
        payload = read_payload(path)
        st = payload_stats(payload)
        return {"ok": st["chunks"] > 0, "detail": str(st)}
    except Exception as exc:                        # noqa: BLE001
        return {"ok": False, "detail": str(exc)}


def ledger_check(path: str) -> Dict:
    if not os.path.isfile(path):
        return {"ok": True, "detail": "no ledger (empty)"}
    led = Ledger.load(path)
    v = led.verify()
    return {"ok": v["ok"], "detail": "%d entries" % v["entries"]}


def all_checks(root: str, index_path: str = "", ledger_path: str = "") -> Dict:
    out = {
        "structure": structure_check(root),
        "index": index_check(index_path) if index_path else {"ok": True, "detail": "n/a"},
        "ledger": ledger_check(ledger_path) if ledger_path else {"ok": True, "detail": "n/a"},
    }
    out["ok"] = all(v["ok"] for v in out.values())
    return out
