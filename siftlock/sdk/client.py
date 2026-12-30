"""Client：一站式 API。

    from siftlock.sdk.client import build_index, Siftlock

    build_index("data/docs", out="data/index.json")
    c = Siftlock.load("data/index.json")
    r = c.search("缓存穿透怎么解决", top_k=3, max_tokens=300)
    print(r.verdict, len(r.evidence))
"""
from typing import Dict, List, Optional

from ..contract.errors import ParseError
from ..contract.models import Query
from ..index.builder import build_from_directory, save
from ..index.payload import read_payload
from ..render.evidence import render_evidence_block, render_evidence_list
from ..report.render import render_html, render_json, render_md, render_text
from ..runtime.gateway import Gateway, IndexView, RunResult
from ..runtime.ledger import Ledger


def build_index(docs_dir: str, out: str = "data/index.json") -> Dict:
    """建索引并落盘，返回统计。"""
    built = build_from_directory(docs_dir)
    save(built, out)
    return {"chunks": len(built.chunks), "documents": len(built.documents),
            "fingerprint": built.fingerprint, "out": out}


class Siftlock:
    def __init__(self, view: IndexView, ledger: Optional[Ledger] = None,
                 profile: str = "standard",
                 weights: Optional[Dict[str, float]] = None,
                 mmr_lambda: float = 0.7) -> None:
        self.view = view
        self.ledger = ledger or Ledger()
        self.gateway = Gateway(view, ledger=self.ledger, weights=weights,
                               profile=profile, mmr_lambda=mmr_lambda)

    @classmethod
    def load(cls, index_path: str, profile: str = "standard") -> "Siftlock":
        payload = read_payload(index_path)
        return cls(IndexView.from_payload(payload), profile=profile)

    @classmethod
    def from_texts(cls, texts: Dict[str, str],
                   profile: str = "standard") -> "Siftlock":
        from ..index.builder import build_from_texts
        return cls(IndexView.from_built(build_from_texts(texts)),
                   profile=profile)

    # -- 查询 ------------------------------------------------------------
    def search(self, text: str, top_k: int = 6, max_tokens: int = 1200,
               external: bool = False, tags: tuple = (),
               require_any: tuple = (), require_all: tuple = (),
               now: float = 0.0) -> RunResult:
        q = Query(text=text, top_k=top_k, max_tokens=max_tokens,
                  external=external, tags=tuple(tags),
                  require_any=tuple(require_any),
                  require_all=tuple(require_all))
        return self.gateway.run(q, now=now)

    # -- 渲染 ------------------------------------------------------------
    def render(self, result: RunResult, fmt: str = "md") -> str:
        data = result.as_dict()
        if fmt == "json":
            return render_json(data)
        if fmt == "text":
            return render_text(data)
        if fmt == "html":
            return render_html(data)
        return render_md(data)

    def cite(self, result: RunResult, max_chars: int = 600) -> str:
        return "\n\n".join(render_evidence_block(e, max_chars)
                           for e in result.evidence)

    def cite_list(self, result: RunResult) -> str:
        return render_evidence_list(result.evidence)

    # -- 统计 ------------------------------------------------------------
    def stats(self) -> Dict:
        return {"chunks": len(self.view.chunks),
                "documents": len(self.view.documents),
                "fingerprint": self.view.fingerprint,
                "ledger_entries": len(self.ledger.entries)}
