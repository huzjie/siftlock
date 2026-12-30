"""覆盖报告：一批查询 → 覆盖维度满足率的汇总（回归时看有没有「答不全」）。"""
from typing import Dict, List

from ..contract.models import Query
from ..runtime.gateway import Gateway
from ..retrieve.coverage import unmet


def coverage_of_runs(gw: Gateway, items: List[Dict]) -> Dict:
    """items: [{"query": str, "require": [..]}]"""
    rows = []
    for it in items:
        req = list(it.get("require") or [])
        q = Query(it["query"], top_k=int(it.get("top_k", 5)),
                  max_tokens=int(it.get("max_tokens", 800)),
                  require_all=tuple(req))
        r = gw.run(q)
        miss = unmet(r.assembly.plan, [e.text for e in r.evidence])
        rows.append({"query": it["query"], "verdict": r.verdict,
                     "evidence": len(r.evidence), "unmet": miss,
                     "ok": not miss})
    total = len(rows)
    ok = sum(1 for r in rows if r["ok"])
    return {"total": total, "ok": ok, "rate": round(ok / total, 4)
            if total else 0.0, "rows": rows}


def render_text(rep: Dict) -> str:
    lines = ["coverage %d/%d (%.1f%%)" % (rep.get("ok", 0), rep.get("total", 0),
                                          rep.get("rate", 0) * 100)]
    for r in rep.get("rows", []):
        lines.append("  %s %-30s unmet=%s" % (
            "✓" if r["ok"] else "✗", r["query"][:30],
            ",".join(r["unmet"]) or "-"))
    return "\n".join(lines)
