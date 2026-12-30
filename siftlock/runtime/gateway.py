"""证据网关：一次检索的完整流程。

    Query
      ├─ 守卫（查询注入 / 空查询）           → 非 allow 直接裁决
      ├─ 查询编译（QueryPlan）
      ├─ 索引检索（BM25 + 结构 + 覆盖 + 近邻）→ top_k Hits
      ├─ 守卫（文档投毒：命中块内容）          → 任一命中块判 deny/error 即阻断
      ├─ 矩阵打分 + MMR 去冗
      ├─ 预算装配（full → summary → drop）
      ├─ 证据锁定（引文位置 + 引文完整性）
      └─ 账本记账 → RunResult（assembly + verdict + reasons）
"""
from typing import Dict, List, Optional, Tuple

from ..contract.canonical import digest
from ..contract.models import (Assembly, Evidence, Hit, Query, QueryPlan)
from ..contract.verdict import Verdict, is_fail_closed
from ..guard.engine import GuardEngine
from ..index.postings import InvertedIndex
from ..index.positional import PositionalIndex
from ..matrix.assembly import evidence_from_hit, pack
from ..matrix.mmr import mmr_select
from ..matrix.scorer import score_hits
from ..retrieve.hybrid import hybrid_search
from ..retrieve.query import compile_query
from .ledger import Ledger


class IndexView:
    """检索视图：把 payload（dict）包装成检索层需要的三个组件。"""

    def __init__(self, chunks: List[Dict], inverted: InvertedIndex,
                 positional: PositionalIndex,
                 documents: Optional[Dict[str, Dict]] = None,
                 fingerprint: str = "") -> None:
        self.chunks = chunks
        self.inverted = inverted
        self.positional = positional
        self.documents = documents or {}
        self.fingerprint = fingerprint or digest(
            [c.get("hash") for c in chunks], 16)
        # chunk_id -> 文档元数据（authority / age_days）
        self._meta: Dict[str, Dict] = {}
        for d in self.documents.values():
            for cid in d.get("chunk_ids", []):
                self._meta[cid] = d

    @classmethod
    def from_payload(cls, payload: Dict) -> "IndexView":
        docs = {d.get("doc_id", d.get("path", "")): d
                for d in payload.get("documents", [])}
        return cls(payload.get("chunks", []),
                   InvertedIndex.from_dict(payload.get("inverted", {})),
                   PositionalIndex.from_dict(payload.get("positional", {})),
                   docs, payload.get("fingerprint", ""))

    @classmethod
    def from_built(cls, built) -> "IndexView":
        return cls.from_payload(built.as_payload())

    def meta_of(self, chunk_id: str, doc_id: str = "") -> Dict:
        return self._meta.get(chunk_id) or self._meta.get(doc_id) or {}


class RunResult:
    """一次运行的完整结果：装配 + 裁决 + 原因（都可见）。"""

    def __init__(self, assembly: Assembly, verdict: str = "allow",
                 reasons: Optional[List[str]] = None) -> None:
        self.assembly = assembly
        self.verdict = verdict
        self.reasons = list(reasons or [])

    @property
    def evidence(self) -> Tuple[Evidence, ...]:
        return self.assembly.evidence

    def as_dict(self) -> Dict:
        return {"verdict": self.verdict, "reasons": self.reasons,
                "used_tokens": self.assembly.used_tokens,
                "budget": self.assembly.budget,
                "evidence": [e.as_dict() for e in self.assembly.evidence],
                "dropped": list(self.assembly.dropped),
                "query": self.assembly.query.as_dict()}


class Gateway:
    def __init__(self, view: IndexView, guard: Optional[GuardEngine] = None,
                 ledger: Optional[Ledger] = None,
                 weights: Optional[Dict[str, float]] = None,
                 profile: str = "standard", mmr_lambda: float = 0.7,
                 block_on_poison: bool = True) -> None:
        self.view = view
        self.guard = guard or GuardEngine()
        self.ledger = ledger or Ledger()
        self.weights = weights
        self.profile = profile
        self.mmr_lambda = mmr_lambda
        self.block_on_poison = block_on_poison

    # -- 主流程 ----------------------------------------------------------
    def run(self, q: Query, now: float = 0.0) -> RunResult:
        plan = compile_query(q)
        v_query, findings = self.guard.check_query(q.text, external=q.external)

        if is_fail_closed(v_query):
            self.ledger.append("query_blocked", q.text[:60],
                               digest({"q": q.text, "v": v_query.value}, 12),
                               0, v_query.value, now,
                               {"findings": [f.rule_id for f in findings]})
            return RunResult(_empty_assembly(q, plan), v_query.value,
                             ["%s:%s" % (f.rule_id, f.detail)
                              for f in findings])

        hits = hybrid_search(self.view.chunks, self.view.inverted,
                             self.view.positional, plan,
                             top_k=max(q.top_k * 2, q.top_k),
                             weights=self.weights)

        # 文档投毒守卫（对命中块逐条检查）
        poison, blocked, poison_reasons = self._poison_scan(hits, q)
        if blocked:
            self.ledger.append("poison_blocked", q.text[:60],
                               digest({"q": q.text, "poison": poison}, 12),
                               0, "deny", now, {"hits": poison[:5]})
            return RunResult(_empty_assembly(q, plan), "deny", poison_reasons)

        # 矩阵打分（含元数据）→ 取前 top_k → MMR 去冗
        metas = [self.view.meta_of(h.chunk.chunk_id, h.chunk.doc_id)
                 for h in hits]
        rows = score_hits(hits, metas, ["allow"] * len(hits), self.profile)
        order = sorted(range(len(hits)),
                       key=lambda i: (-rows[i]["score"],
                                      hits[i].chunk.chunk_id))
        picked = order[:max(1, q.top_k)]
        sel = mmr_select([hits[i] for i in picked],
                         [hits[i].chunk.text for i in picked],
                         self.mmr_lambda, k=max(1, q.top_k))
        ordered = [hits[picked[j]] for j in sel]

        # 预算装配（装不下就降级 / 丢弃，必须可见）
        evs = [evidence_from_hit(h) for h in ordered]
        kept, dropped = pack(evs, max(1, q.max_tokens))

        # 证据裁决（引文完整性）
        locked: List[Evidence] = []
        for e in kept:
            v, _fs = self.guard.check_evidence(e.text, source=e.hit.chunk.doc_id)
            locked.append(_with_verdict(e, v.value))

        self.ledger.append("retrieve", q.text[:60],
                           digest({"q": q.text,
                                   "ev": [e.evidence_id for e in locked]}, 12),
                           sum(e.tokens for e in locked), v_query.value, now,
                           {"n": len(locked), "dropped": len(dropped),
                            "plan_hash": plan.source_hash})

        asm = Assembly(query=q, evidence=tuple(locked),
                       dropped=tuple(dropped),
                       used_tokens=sum(e.tokens for e in locked),
                       budget=q.max_tokens, plan=plan,
                       score_parts=tuple(rows))
        reasons = []
        if dropped:
            reasons.append("dropped=%d" % len(dropped))
        if not locked:
            reasons.append("no_evidence")
        return RunResult(asm, "allow", reasons)

    # -- 辅助 ------------------------------------------------------------
    def _poison_scan(self, hits: List[Hit], q: Query
                     ) -> Tuple[List[str], bool, List[str]]:
        bad, reasons = [], []
        for h in hits[:max(q.top_k * 2, 10)]:
            v, fs = self.guard.check_document(h.chunk.text,
                                              doc_id=h.chunk.doc_id)
            if v in (Verdict.DENY, Verdict.ERROR) and self.block_on_poison:
                bad.append(h.chunk.chunk_id)
                reasons.extend("poison:%s:%s" % (f.rule_id, f.family)
                               for f in fs[:3])
        return bad, bool(bad), reasons


def _empty_assembly(q: Query, plan: QueryPlan) -> Assembly:
    return Assembly(query=q, evidence=(), dropped=(), used_tokens=0,
                    budget=q.max_tokens, plan=plan, score_parts=())


def _with_verdict(e: Evidence, verdict: str) -> Evidence:
    return Evidence(evidence_id=e.evidence_id, hit=e.hit, text=e.text,
                    start=e.start, end=e.end, tokens=e.tokens,
                    verdict=verdict, reasons=e.reasons, tier=e.tier,
                    sentence=e.sentence)
