"""矩阵打分：把检索 Hit + 元数据 → 七维原子分 → 加权总分。

七维里四个来自检索（rel/cov）、三个来自元数据（auth/fresh/risk）：
- auth 从文档的 authority 字段映射（official 1.0 / internal 0.7 /
  community 0.45 / external 0.3）；
- fresh 用 age_days 做半衰（无年龄信息给 0.5 中性分，不默认满分）；
- risk 由守卫裁决反推（allow 1.0 / ask 0.55 / deny 0.2 / error 0.0）。
"""
from typing import Dict, List

from .weights import (DEFAULT_PROFILE, length_fitness, recency_decay,
                      score as weighted_score)

AUTH_SCORE = {"official": 1.0, "internal": 0.7, "community": 0.45,
              "external": 0.3}
RISK_SCORE = {"allow": 1.0, "ask": 0.55, "deny": 0.2, "error": 0.0}


def auth_atom(authority: str) -> float:
    return AUTH_SCORE.get((authority or "").strip().lower(), 0.5)


def fresh_atom(age_days: int) -> float:
    d = int(age_days or 0)
    if d <= 0:
        return 0.5          # 无时间信息 → 中性，不假装最新
    return recency_decay(d)


def risk_atom(verdict: str) -> float:
    return RISK_SCORE.get((verdict or "allow").lower(), 0.3)


def atoms_of(hit, meta: Dict = None, verdict: str = "allow") -> Dict[str, float]:
    m = meta or {}
    atoms = {
        "rel": round(max(0.0, min(1.0, hit.score)), 4),
        "cov": round(float(hit.parts.get("cover", 0.0)), 4),
        "auth": auth_atom(m.get("authority", "")),
        "fresh": fresh_atom(m.get("age_days", 0)),
        "len": length_fitness(len(hit.chunk.text or "")),
        "risk": risk_atom(verdict),
        "consent": 0.4 if m.get("external") else 1.0,
    }
    return atoms


def score_hits(hits: List, metas: List[Dict] = None,
               verdicts: List[str] = None,
               profile: str = DEFAULT_PROFILE) -> List[Dict]:
    """返回每个 hit 的原子分与总分（保持输入顺序）。"""
    out = []
    for i, h in enumerate(hits):
        meta = metas[i] if metas and i < len(metas) else {}
        v = verdicts[i] if verdicts and i < len(verdicts) else "allow"
        atoms = atoms_of(h, meta, v)
        out.append({"chunk_id": h.chunk.chunk_id,
                    "score": weighted_score(atoms, profile),
                    "atoms": atoms})
    return out


def rank_by_matrix(rows: List[Dict]) -> List[Dict]:
    """按矩阵总分排序：降序 + chunk_id 升序（确定性 tie-break）。"""
    return sorted(rows, key=lambda r: (-r["score"], r["chunk_id"]))
