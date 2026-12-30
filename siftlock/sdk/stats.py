"""延迟/命中统计：给运行结果做可观测汇总（纯内存、确定性排序）。"""
from typing import Dict, List

from ..runtime.gateway import RunResult


def summarize_runs(runs: List[RunResult]) -> Dict:
    if not runs:
        return {"runs": 0, "avg_tokens": 0, "avg_evidence": 0,
                "verdicts": {}, "total_tokens": 0}
    verdicts: Dict[str, int] = {}
    for r in runs:
        verdicts[r.verdict] = verdicts.get(r.verdict, 0) + 1
    total_tokens = sum(r.assembly.used_tokens for r in runs)
    total_ev = sum(len(r.evidence) for r in runs)
    return {"runs": len(runs),
            "avg_tokens": round(total_tokens / len(runs), 2),
            "avg_evidence": round(total_ev / len(runs), 2),
            "total_tokens": total_tokens,
            "verdicts": verdicts}


def bucket_by_verdict(runs: List[RunResult]) -> Dict[str, List[int]]:
    """按裁决分组，返回各组下标。"""
    out: Dict[str, List[int]] = {}
    for i, r in enumerate(runs):
        out.setdefault(r.verdict, []).append(i)
    return out


def token_histogram(runs: List[RunResult], step: int = 100) -> Dict[int, int]:
    """token 用量直方图：{桶起始: 条数}。"""
    hist: Dict[int, int] = {}
    for r in runs:
        b = (r.assembly.used_tokens // step) * step
        hist[b] = hist.get(b, 0) + 1
    return dict(sorted(hist.items()))


def budget_states(runs: List[RunResult]) -> Dict[str, int]:
    """预算使用状态：ok / near（>80%）/ full。"""
    out = {"ok": 0, "near": 0, "full": 0}
    for r in runs:
        ratio = (r.assembly.used_tokens / r.assembly.budget
                 if r.assembly.budget else 0)
        if ratio >= 0.8:
            out["near"] += 1
        else:
            out["ok"] += 1
    return out
