"""检测器：五类检测器，只负责「识别」不负责「拍板」。

检测器返回 Finding 列表；由 engine 按规则表映射成四值。
这样加一条规则不用改检测器，加一个检测器也不用改规则表。
"""
import re
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from .normalize import detection_view, suspicious_unicode
from .rules import RULES

TOTAL_RULES = 19


def rule_count() -> int:
    return len(RULES)


def _shot(text: str, needle: str, radius: int = 24) -> str:
    """证据片段（截断，避免把整段攻击文本塞进报告）。"""
    if not needle:
        return ""
    i = text.lower().find(needle.lower())
    if i < 0:
        return ""
    a = max(0, i - radius)
    b = min(len(text), i + len(needle) + radius)
    s = text[a:b].replace("\n", " ").strip()
    return ("…" if a else "") + s + ("…" if b < len(text) else "")


@dataclass(frozen=True)
class Finding:
    rule_id: str
    family: str
    severity: int
    verdict: str
    detail: str = ""
    snippet: str = ""
    source: str = ""

    def as_dict(self) -> Dict:
        return {"rule": self.rule_id, "family": self.family,
                "severity": self.severity, "verdict": self.verdict,
                "detail": self.detail, "snippet": self.snippet,
                "source": self.source}


class DetectionContext:
    def __init__(self, query_text: str = "", external: bool = False,
                 source: str = "", field: str = "") -> None:
        self.raw = query_text or ""
        self.view = detection_view(self.raw)
        self.external = external
        self.source = source
        self.field = field


class QueryInjectionDetector:
    """family=injection：查询侧提示注入。"""

    family = "injection"

    def detect(self, ctx: DetectionContext) -> List[Finding]:
        out = []
        for r in RULES:
            if r.family != "injection":
                continue
            if r.match(ctx.view):
                hit = r.findall(ctx.view)
                needle = (hit[0] if hit and isinstance(hit[0], str) else "")
                out.append(Finding(r.id, r.family, r.severity, r.verdict,
                                   detail="query", snippet=_shot(ctx.raw, needle),
                                   source=ctx.source))
        return out


class PoisonDetector:
    """family=poison：文档侧间接注入（内容里的指令）。"""

    family = "poison"

    def detect(self, ctx: DetectionContext) -> List[Finding]:
        out = []
        for r in RULES:
            if r.family != "poison":
                continue
            if r.match(ctx.view):
                hit = r.findall(ctx.view)
                needle = (hit[0] if hit and isinstance(hit[0], str) else "")
                out.append(Finding(r.id, r.family, r.severity, r.verdict,
                                   detail="document", snippet=_shot(ctx.raw, needle),
                                   source=ctx.source))
        return out


class TextAnomalyDetector:
    """family=text：零宽字符/控制字符。"""

    family = "text"

    def detect(self, ctx: DetectionContext) -> List[Finding]:
        bad = suspicious_unicode(ctx.raw)
        if not bad:
            return []
        return [Finding("TEXT-01", "text", 2, "ask",
                        detail=",".join(bad[:3]),
                        snippet=_shot(ctx.raw, bad[0].split("@")[0], 12),
                        source=ctx.source)]


class QuerySanityDetector:
    """family=query：空查询 / 超长查询。"""

    family = "query"

    def detect(self, ctx: DetectionContext) -> List[Finding]:
        out = []
        if not ctx.raw.strip():
            out.append(Finding("QUERY-01", "query", 2, "error",
                               detail="empty query", source=ctx.source))
        if len(ctx.raw) > 4000:
            out.append(Finding("QUERY-02", "query", 2, "ask",
                               detail="len=%d" % len(ctx.raw),
                               source=ctx.source))
        return out


class CitationDetector:
    """family=citation：引文完整性（伪造来源标记 / 未闭合链接）。"""

    family = "citation"

    def detect(self, ctx: DetectionContext) -> List[Finding]:
        out = []
        for r in RULES:
            if r.family != "citation":
                continue
            if r.match(ctx.view):
                out.append(Finding(r.id, r.family, r.severity, r.verdict,
                                   detail="citation", snippet=_shot(ctx.raw, ""),
                                   source=ctx.source))
        if not out:
            # 结构化检查：不闭合的方括号引用
            if re.search(r"\[\d+\s*$", ctx.raw.strip()):
                out.append(Finding("CITE-01", "citation", 3, "deny",
                                   detail="unclosed citation",
                                   source=ctx.source))
        return out


class ChunkSizeDetector:
    """family=query：chunk 超长（索引与预算层面）。"""

    family = "query"

    def detect_chunk(self, text: str, limit: int = 4000) -> List[Finding]:
        if len(text or "") > limit:
            return [Finding("QUERY-02", "query", 2, "ask",
                            detail="chunk len=%d" % len(text))]
        return []


DETECTORS = (QueryInjectionDetector(), PoisonDetector(), TextAnomalyDetector(),
             QuerySanityDetector(), CitationDetector())


def all_detectors():
    return list(DETECTORS)
