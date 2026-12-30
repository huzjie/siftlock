"""核心数据模型：文档 → 段落 → 查询 → 命中 → 证据 → 裁决。

设计约束：
- 全部 dataclass（frozen），无第三方依赖；
- token 计数一律用 Decimal 精度模型（中文~0.62 / ASCII~4 字符每 token），
  不用 float —— 预算算术要求确定性；
- 位置信息（doc_id / chunk_id / start / end）随证据一路带到裁决，
  没有位置的证据不能进引文（「定位不到」= 不算命中）。
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from .canonical import digest


@dataclass(frozen=True)
class Sentence:
    """句级切片单位。索引与检索的最小粒度是 chuk（小节，不是全文）。"""
    text: str
    start: int          # 在所属 section 内的字符偏移
    end: int

    def as_dict(self) -> Dict[str, Any]:
        return {"text": self.text, "start": self.start, "end": self.end}


@dataclass(frozen=True)
class Chunk:
    """索引与检索的基本单元：文档的一个小节（`## ` 边界切开）。"""
    chunk_id: str
    doc_id: str
    heading: str
    level: int
    text: str
    start: int
    end: int
    sentences: Tuple[Sentence, ...] = ()
    parent: str = ""            # 所属父章节标题（结构信号）
    w: int = 0                  # 篇幅权重（越短信息密度越高）
    hash: str = ""              # 内容指纹

    def __post_init__(self):
        if not self.chunk_id:
            raise ValueError("chunk_id required")
        if self.start < 0 or self.end < self.start:
            raise ValueError("invalid span")
        if not self.hash:
            object.__setattr__(self, "hash", digest(
                {"doc": self.doc_id, "heading": self.heading,
                 "text": self.text}, 16))

    def as_dict(self) -> Dict[str, Any]:
        return {"chunk_id": self.chunk_id, "doc_id": self.doc_id,
                "heading": self.heading, "level": self.level,
                "text": self.text, "start": self.start, "end": self.end,
                "parent": self.parent, "w": self.w, "hash": self.hash}


@dataclass(frozen=True)
class Document:
    doc_id: str
    title: str
    path: str
    text: str
    chunks: Tuple[Chunk, ...] = ()
    size: int = 0
    external_links: int = 0     # 文档里的外链数（守卫用：外链=不可信来源信号）
    has_unknown_link: bool = False
    authority: str = "internal"  # official|internal|community|external（权重矩阵输入）
    age_days: int = 0            # 文档年龄（新鲜度衰减，索引时由调用方写入）

    def as_dict(self) -> Dict[str, Any]:
        return {"doc_id": self.doc_id, "title": self.title,
                "path": self.path, "size": self.size,
                "external_links": self.external_links,
                "chunks": len(self.chunks)}


@dataclass(frozen=True)
class Query:
    text: str
    top_k: int = 8
    max_tokens: int = 2000
    tags: Tuple[str, ...] = ()
    filters: Dict[str, Any] = field(default_factory=dict)
    # 覆盖维度：这些关键词（近义/必须覆盖）在同一个 chunk 内至少要命中
    require_any: Tuple[str, ...] = ()
    require_all: Tuple[str, ...] = ()
    external: bool = False      # 查询来自外部不可信输入（守卫用）

    def as_dict(self) -> Dict[str, Any]:
        return {"text": self.text, "top_k": self.top_k,
                "max_tokens": self.max_tokens, "tags": list(self.tags),
                "filters": self.filters,
                "require_any": list(self.require_any),
                "require_all": list(self.require_all),
                "external": self.external}


@dataclass(frozen=True)
class Term:
    word: str
    weight: float = 1.0         # 查询里这个词的权重（短语/标题词更高）
    kind: str = "word"          # word | phrase | char | title

    def as_dict(self) -> Dict[str, Any]:
        return {"word": self.word, "weight": self.weight,
                "kind": self.kind, "hash": digest([self.word], 8)}


@dataclass(frozen=True)
class QueryPlan:
    """编译后的查询：分词结果 + 权重 + 覆盖维度的词。"""
    terms: Tuple[Term, ...]
    requires: Tuple[str, ...] = ()
    source_hash: str = ""
    notes: Tuple[str, ...] = ()

    def as_dict(self) -> Dict[str, Any]:
        return {"terms": [t.as_dict() for t in self.terms],
                "requires": list(self.requires),
                "source_hash": self.source_hash,
                "notes": list(self.notes)}


@dataclass(frozen=True)
class Hit:
    """检索命中：chunk + 分项得分（可解释，不是只有一个总分）。"""
    chunk: Chunk
    score: float
    parts: Dict[str, float] = field(default_factory=dict)
    spans: Tuple[Tuple[int, int], ...] = ()   # 命中词在 chunk.text 里的区间

    def as_dict(self) -> Dict[str, Any]:
        return {"chunk_id": self.chunk.chunk_id,
                "doc_id": self.chunk.doc_id,
                "heading": self.chunk.heading,
                "score": round(self.score, 6),
                "parts": {k: round(v, 6) for k, v in self.parts.items()},
                "hash": self.chunk.hash}


@dataclass(frozen=True)
class Evidence:
    """证据单元：从 chunk 里切出来的句子窗口，位置精确到字符区间。"""
    evidence_id: str
    hit: Hit
    text: str
    start: int                  # 在文档全文里的偏移（可回溯到原文）
    end: int
    tokens: int
    verdict: str = "allow"
    reasons: Tuple[str, ...] = ()
    tier: str = "full"          # 降级档位（full/summary/drop），必须可见
    sentence: str = ""          # evidence_id 对应的句子 id（可定位）

    def as_dict(self) -> Dict[str, Any]:
        return {"evidence_id": self.evidence_id,
                "doc_id": self.hit.chunk.doc_id,
                "chunk_id": self.hit.chunk.chunk_id,
                "heading": self.hit.chunk.heading,
                "text": self.text, "start": self.start, "end": self.end,
                "tokens": self.tokens, "verdict": self.verdict,
                "reasons": list(self.reasons), "tier": self.tier,
                "hash": self.hit.chunk.hash}


@dataclass(frozen=True)
class Assembly:
    """预算装配结果：选中的证据 + 丢弃的证据（必须可见）。
    dropped 不是「静默消失」，它带着原因，调用方能看到「为什么没进」。
    """
    query: Query
    evidence: Tuple[Evidence, ...]
    dropped: Tuple[Dict[str, Any], ...]
    used_tokens: int
    budget: int
    plan: QueryPlan
    score_parts: Tuple[Dict[str, Any], ...] = ()

    def as_dict(self) -> Dict[str, Any]:
        return {"query": self.query.as_dict(),
                "evidence": [e.as_dict() for e in self.evidence],
                "dropped": list(self.dropped),
                "used_tokens": self.used_tokens,
                "budget": self.budget}


@dataclass(frozen=True)
class Decision:
    """最终裁决：四值 + 证据 + 原因 + 是否放行。"""
    verdict: str
    evidence: Tuple[Evidence, ...] = ()
    reasons: Tuple[str, ...] = ()
    tags: Tuple[str, ...] = ()
    plan_hash: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return {"verdict": self.verdict,
                "evidence": [e.as_dict() for e in self.evidence],
                "reasons": list(self.reasons),
                "tags": list(self.tags),
                "plan_hash": self.plan_hash}
