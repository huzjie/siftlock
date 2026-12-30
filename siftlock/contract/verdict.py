"""四值裁决：allow / deny / ask / error。

ASK 是「等一次人工点头」，ERROR 是「守卫/配置坏了」。两者都不能并进 DENY ——
否则审批流程与配置故障都从系统里消失。合并律：ERROR > DENY > ASK > ALLOW。
"""
from enum import Enum

RANK = {"allow": 0, "ask": 1, "deny": 2, "error": 3}


class Verdict(str, Enum):
    ALLOW = "allow"
    ASK = "ask"
    DENY = "deny"
    ERROR = "error"


def as_verdict(v) -> "Verdict":
    if isinstance(v, Verdict):
        return v
    return Verdict(str(v).strip().lower())


def combine(a, b) -> "Verdict":
    """合并律：ERROR > DENY > ASK > ALLOW。"""
    va, vb = as_verdict(a), as_verdict(b)
    return va if RANK[va.value] >= RANK[vb.value] else vb


def combine_all(items) -> "Verdict":
    """空输入返回 ALLOW（没有命中任何规则 = 默认放行，由调用方决定默认值）。"""
    out = Verdict.ALLOW
    for x in items:
        out = combine(out, x)
    return out


def is_fail_closed(v) -> bool:
    """没有人工批准时，ASK 也按阻断处理。"""
    return as_verdict(v) in (Verdict.ASK, Verdict.DENY, Verdict.ERROR)
