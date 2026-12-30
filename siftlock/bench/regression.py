"""基线回归：run 记录 → 与基线对比 → 退化项清单。

对比口径：
  pass_rate 下降 → 退化（fail）
  avg_latency 上升超过 50% → 性能退化（warn）
  run_hash 相同 → 完全一致（fast path）
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class Diff:
    verdict: str                    # pass | fail | warn
    regressions: List[str] = field(default_factory=list)
    improvements: List[str] = field(default_factory=list)
    detail: str = ""

    @property
    def ok(self) -> bool:
        return self.verdict != "fail"

    def as_dict(self) -> Dict:
        return {"verdict": self.verdict, "regressions": self.regressions,
                "improvements": self.improvements, "detail": self.detail}


def compare(baseline: Dict, current: Dict) -> Diff:
    """baseline/current 都是 BenchResult.summary() 的 dict。"""
    if not baseline:
        return Diff("pass", detail="no baseline (first run)")
    if not current:
        return Diff("fail", ["current run missing"], detail="current empty")
    if baseline.get("run_hash") and current.get("run_hash") == baseline["run_hash"]:
        return Diff("pass", detail="identical run_hash")

    reg, imp = [], []
    b_rate = float(baseline.get("pass_rate", 0))
    c_rate = float(current.get("pass_rate", 0))
    if c_rate < b_rate - 1e-9:
        reg.append("pass_rate %.4f → %.4f" % (b_rate, c_rate))
    elif c_rate > b_rate + 1e-9:
        imp.append("pass_rate %.4f → %.4f" % (b_rate, c_rate))

    b_lat = float(baseline.get("avg_latency_ms", 0))
    c_lat = float(current.get("avg_latency_ms", 0))
    if b_lat > 0 and c_lat > b_lat * 1.5:
        reg.append("avg_latency_ms %.3f → %.3f" % (b_lat, c_lat))

    b_fail = int(baseline.get("failed", 0))
    c_fail = int(current.get("failed", 0))
    if c_fail > b_fail:
        reg.append("failed %d → %d" % (b_fail, c_fail))

    if reg:
        return Diff("fail", reg, imp, detail="regression")
    if imp:
        return Diff("pass", [], imp, detail="improved")
    return Diff("pass", detail="no change")


def regression_report(diff: Diff) -> str:
    if diff.verdict == "pass" and not diff.improvements:
        return "PASS: 无退化（%s）" % diff.detail
    lines = ["%s: %s" % (diff.verdict.upper(), diff.detail or "")]
    for r in diff.regressions:
        lines.append("  ✗ " + r)
    for i in diff.improvements:
        lines.append("  ↑ " + i)
    return "\n".join(lines)


def worst_cases(baseline: Dict, current: Dict,
                limit: int = 10) -> List[Dict]:
    """把「基线通过、当前失败」的用例列出来（需带 per-case 的 records）。"""
    by = {c.get("case_id"): c for c in baseline.get("cases", [])}
    out = []
    for c in current.get("cases", []):
        b = by.get(c.get("case_id"))
        if b and b.get("ok") and not c.get("ok"):
            out.append(c)
    return out[:limit]
