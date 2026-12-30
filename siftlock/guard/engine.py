"""四值守卫引擎：把检测器的 Finding 按规则表映射成裁决。

两条硬约束：
1. **所有检测器都要跑**：不能命中 deny 就跳出（ask 与 error 也要被看到），
   否则「为什么是 ask 而不是 deny」无法解释；
2. **规则求值异常 → error**（不是 deny）：ERROR 是「守卫坏了」的信号，
   并进 DENY 就没人去修了。
"""
from typing import Dict, List, Optional, Tuple

from ..contract.errors import GuardError
from ..contract.verdict import Verdict, combine_all, is_fail_closed
from . import rules as _rules
from .detectors import DetectionContext, Finding, all_detectors
from .rules import RULES

# 由规则表（数据）决定：同一 family 里按 severity 取最高，再映射四值
RULE_LEVEL = {("injection", 3): "deny", ("poison", 3): "deny",
              ("citation", 3): "deny"}


def policy_from_rules(family: str, severity: int, default: str = "ask") -> str:
    if severity >= 4:
        return "deny"
    if severity == 3:
        return "deny"
    if severity == 2:
        return "ask"
    return "allow"


class GuardEngine:
    def __init__(self, rules=None, strict: bool = False) -> None:
        self.rules = list(rules if rules is not None else RULES)
        self.strict = strict

    # -- 入口 ------------------------------------------------------------
    def check_query(self, text: str, external: bool = False,
                    source: str = "query") -> Tuple[Verdict, List[Finding]]:
        ctx = DetectionContext(text, external=external, source=source)
        findings: List[Finding] = []
        for det in all_detectors():
            try:
                findings.extend(det.detect(ctx))
            except Exception as exc:                  # noqa: BLE001
                raise GuardError("detector %s failed: %s" % (det.family, exc))
        return self._decide(findings), findings

    def check_document(self, text: str, doc_id: str = "") -> Tuple[Verdict, List[Finding]]:
        """间接注入检测：对单个 chunk/文档文本。"""
        ctx = DetectionContext(text, source=doc_id, field="document")
        findings = []
        for det in all_detectors():
            if det.family in ("injection", "poison", "text", "citation"):
                try:
                    findings.extend(det.detect(ctx))
                except Exception as exc:              # noqa: BLE001
                    raise GuardError("detector %s failed: %s" % (det.family, exc))
        return self._decide(findings), findings

    def check_evidence(self, evidence_text: str, source: str = "",
                       require_locatable: bool = True) -> Tuple[Verdict, List[Finding]]:
        """引文完整性：证据必须可定位（带非空文本与来源），且不含伪造标记。"""
        findings: List[Finding] = []
        if require_locatable and not (evidence_text or "").strip():
            findings.append(Finding("CITE-03", "citation", 3, "deny",
                                    detail="empty evidence", source=source))
        ctx = DetectionContext(evidence_text, source=source)
        for r in self.rules:
            if r.family == "citation" and r.match(ctx.view):
                findings.append(Finding(r.id, r.family, r.severity, r.verdict,
                                        detail="citation", source=source))
        return self._decide(findings), findings

    # -- 决策 ------------------------------------------------------------
    def _decide(self, findings: List[Finding]) -> Verdict:
        if not findings:
            return Verdict.ALLOW
        # 规则表（数据）决定四值：severity 4/3 → deny，2 → ask，1 → allow
        verdicts = []
        for f in findings:
            mapped = policy_from_rules(f.family, f.severity)
            # 规则自身也声明了 verdict；取更严的那一个（更保守）
            sev = [Verdict(mapped)]
            try:
                sev.append(Verdict(str(f.verdict).lower()))
            except ValueError:
                pass
            v = combine_all(sev)
            verdicts.append(v)
        return combine_all(verdicts)

    # -- 工具 ------------------------------------------------------------
    @staticmethod
    def fail_closed(verdict: Verdict) -> bool:
        return is_fail_closed(verdict)

    @staticmethod
    def rule_table_size() -> int:
        return len(_rules.RULES)


def quick_check(text: str, external: bool = False) -> Dict:
    """便捷入口：返回 {verdict, findings}，供 CLI/示例调用。"""
    eng = GuardEngine()
    v, fs = eng.check_query(text, external=external)
    return {"verdict": v.value, "findings": [f.as_dict() for f in fs]}
