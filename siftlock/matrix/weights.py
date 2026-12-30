"""七维权重矩阵：把「证据值不值得进上下文」拆成可解释的七项。

七个维度（值 ∈ [0,1]，加权求和）：
  rel     相关度（混合检索分）
  auth    权威性（文档来源层级：官方 > 内部 > 社区）
  fresh   新鲜度（文档时间，越新越高）
  cov     覆盖度（命中覆盖维度的比例）
  len     长度适中度（太短没信息、太长发散，最优区间 [40, 600] 字）
  risk    风险度（守卫判 ask/deny 的扣分）
  consent 授权度（外部不可信来源扣分）

维度必须可解释：`explain()` 输出每个维度的原始值与贡献。
"""
from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass(frozen=True)
class WeightRow:
    name: str
    weight: float
    desc: str

    def as_dict(self) -> Dict:
        return {"name": self.name, "weight": self.weight, "desc": self.desc}


WEIGHT_ROWS = (
    WeightRow("rel", 0.32, "相关度（混合检索分）"),
    WeightRow("auth", 0.14, "权威性（来源层级）"),
    WeightRow("fresh", 0.10, "新鲜度（时间衰减）"),
    WeightRow("cov", 0.20, "覆盖度（命中覆盖维度）"),
    WeightRow("len", 0.10, "长度适中度"),
    WeightRow("risk", 0.09, "风险度（守卫扣分）"),
    WeightRow("consent", 0.05, "授权度（外部来源）"),
)

DEFAULT_PROFILE = "standard"

# 预设 profile：{维度: 权重覆盖}；未列出的沿用基准
PROFILES: Dict[str, Dict[str, float]] = {
    "standard": {},
    "strict-security": {"rel": 0.24, "risk": 0.24, "auth": 0.18,
                        "fresh": 0.08, "cov": 0.14, "len": 0.06,
                        "consent": 0.06},
    "fresh-first": {"rel": 0.26, "fresh": 0.26, "cov": 0.18, "auth": 0.10,
                    "len": 0.08, "risk": 0.08, "consent": 0.04},
    "coverage-first": {"rel": 0.24, "cov": 0.34, "auth": 0.12, "fresh": 0.08,
                       "len": 0.08, "risk": 0.09, "consent": 0.05},
    "short-context": {"rel": 0.28, "len": 0.24, "cov": 0.20, "auth": 0.10,
                      "fresh": 0.08, "risk": 0.07, "consent": 0.03},
    "authority-first": {"rel": 0.26, "auth": 0.30, "cov": 0.16, "fresh": 0.08,
                        "len": 0.08, "risk": 0.08, "consent": 0.04},
}


def weights_for(profile: str = DEFAULT_PROFILE) -> Dict[str, float]:
    base = {r.name: r.weight for r in WEIGHT_ROWS}
    if profile not in PROFILES:
        raise KeyError("unknown weight profile: %r" % profile)
    out = dict(base)
    out.update(PROFILES[profile])
    total = sum(out.values())
    if total <= 0:
        raise ValueError("weights sum must be > 0")
    return {k: round(v / total, 6) for k, v in out.items()}


def score(atoms: Dict[str, float], profile: str = DEFAULT_PROFILE) -> float:
    w = weights_for(profile)
    s = 0.0
    for k, v in w.items():
        s += v * float(atoms.get(k, 0.0))
    return round(s, 6)


def explain(atoms: Dict[str, float], profile: str = DEFAULT_PROFILE) -> List[Dict]:
    w = weights_for(profile)
    out = []
    for r in WEIGHT_ROWS:
        v = float(atoms.get(r.name, 0.0))
        out.append({"dim": r.name, "value": round(v, 4),
                    "weight": w[r.name],
                    "contribution": round(v * w[r.name], 6)})
    return out


def length_fitness(n_chars: int) -> float:
    """长度适中度：40-600 字满分，之外线性衰减到 0.2。"""
    if n_chars <= 0:
        return 0.0
    if 40 <= n_chars <= 600:
        return 1.0
    if n_chars < 40:
        return round(max(0.2, n_chars / 40.0), 4)
    return round(max(0.2, 1.0 - (n_chars - 600) / 2400.0), 4)


def recency_decay(age_days: float, half_life: float = 90.0) -> float:
    """时间衰减：半衰期 90 天。"""
    if age_days <= 0:
        return 1.0
    return round(0.5 ** (age_days / max(1.0, half_life)), 4)
