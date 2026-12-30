"""账本报告：按裁决 / 按类型 / token 汇总（只读）。"""
from typing import Dict, List

from ..runtime.ledger import Ledger


def summarize(led: Ledger) -> Dict:
    v = led.verify()
    return {"ok": v["ok"], "entries": len(led.entries),
            "by_verdict": led.count_verdicts(),
            "by_kind": _by_kind(led),
            "total_tokens": led.total_tokens(),
            "head": v["head"][:16] if v["head"] else ""}


def _by_kind(led: Ledger) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for e in led.entries:
        k = e.get("kind", "?")
        out[k] = out.get(k, 0) + 1
    return out


def render_text(summary: Dict) -> str:
    lines = ["ledger ok=%s entries=%d tokens=%d" % (
        summary.get("ok"), summary.get("entries", 0),
        summary.get("total_tokens", 0))]
    for k, n in sorted((summary.get("by_verdict") or {}).items()):
        lines.append("  verdict %-6s %d" % (k, n))
    for k, n in sorted((summary.get("by_kind") or {}).items()):
        lines.append("  kind    %-14s %d" % (k, n))
    return "\n".join(lines)


def last_n_by_kind(led: Ledger, kind: str, n: int = 5) -> List[Dict]:
    rows = [e for e in led.entries if e.get("kind") == kind]
    return rows[-n:] if n > 0 else []
