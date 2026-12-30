"""基准运行器：跑用例集 → 指标（命中率 / 精确率 / 拒绝率）。"""
import time
from dataclasses import dataclass, field
from typing import Dict, List

from ..contract.canonical import digest


@dataclass(frozen=True)
class Case:
    case_id: str
    query: str
    expect_chunks: List[str] = field(default_factory=list)
    expect_verdict: str = "allow"
    tags: List[str] = field(default_factory=list)

    def as_dict(self) -> Dict:
        return {"case_id": self.case_id, "query": self.query,
                "expect_chunks": list(self.expect_chunks),
                "expect_verdict": self.expect_verdict,
                "tags": list(self.tags)}


@dataclass
class CaseResult:
    case_id: str
    ok: bool
    got_chunks: List[str]
    got_verdict: str
    latency_ms: float
    error: str = ""

    def as_dict(self) -> Dict:
        return {"case_id": self.case_id, "ok": self.ok,
                "got_chunks": self.got_chunks, "got_verdict": self.got_verdict,
                "latency_ms": round(self.latency_ms, 3), "error": self.error}


@dataclass
class BenchResult:
    results: List[CaseResult] = field(default_factory=list)
    total_ms: float = 0.0
    run_hash: str = ""

    @property
    def passed(self) -> int:
        return sum(1 for r in self.results if r.ok)

    @property
    def total(self) -> int:
        return len(self.results)

    def failures(self) -> List[CaseResult]:
        return [r for r in self.results if not r.ok]

    def summary(self) -> Dict:
        return {"total": self.total, "passed": self.passed,
                "failed": self.total - self.passed,
                "pass_rate": round(self.passed / self.total, 4)
                if self.total else 0.0,
                "avg_latency_ms": round(
                    sum(r.latency_ms for r in self.results) / self.total, 3)
                if self.total else 0.0,
                "run_hash": self.run_hash}


def match_chunks(got: List[str], expect: List[str]) -> bool:
    """命中判定：期望的每个 chunk 都在 got 里（允许子串匹配）。"""
    if not expect:
        return True
    for e in expect:
        if not any(e == g or e in g or g in e for g in got):
            return False
    return True


def run_case(case: Case, retrieve, guard=None) -> CaseResult:
    """retrieve(query) → (chunks, verdict)；guard 可覆写裁决。"""
    t0 = time.perf_counter()
    try:
        got_chunks, got_verdict = retrieve(case.query)
        if guard is not None:
            got_verdict = guard(case.query)
        ok = (match_chunks(got_chunks, case.expect_chunks)
              and got_verdict == case.expect_verdict)
        return CaseResult(case.case_id, ok, list(got_chunks),
                          got_verdict, (time.perf_counter() - t0) * 1000.0)
    except Exception as exc:                        # noqa: BLE001
        return CaseResult(case.case_id, False, [], "",
                          (time.perf_counter() - t0) * 1000.0, str(exc))


def run_bench(cases: List[Case], retrieve, guard=None) -> BenchResult:
    t0 = time.perf_counter()
    results = [run_case(c, retrieve, guard) for c in cases]
    total_ms = (time.perf_counter() - t0) * 1000.0
    run_hash = digest([r.as_dict() for r in results], 16)
    return BenchResult(results, round(total_ms, 3), run_hash)
