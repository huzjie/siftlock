#!/usr/bin/env python3
"""11 引文定位符：`[doc_id#chunk_id Lstart-Lend]` 往返解析。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from siftlock.render.citation import (format_citation, parse_citation,
                                          validate_citation)
    from siftlock.render.evidence import render_evidence_block
    from siftlock.contract.models import Query
    from siftlock.index.builder import build_from_texts
    from siftlock.runtime.gateway import Gateway, IndexView
    m = format_citation("doc1", "doc1/缓存穿透", 10, 42)
    print("marker:", m)
    assert parse_citation(m) == ("doc1", "doc1/缓存穿透", 10, 42)

    gw = Gateway(IndexView.from_built(build_from_texts(
        {"a.md": "## 缓存穿透\n\n缓存穿透是指查询不存在的数据。\n"})))
    r = gw.run(Query("缓存穿透", top_k=2, max_tokens=200))
    e = r.evidence[0]
    marker = format_citation(e.hit.chunk.doc_id, e.hit.chunk.chunk_id,
                             e.start, e.end)
    print(validate_citation(marker, r.evidence), marker)
    print(render_evidence_block(e)[:120])
    assert validate_citation(marker, r.evidence)
    print("OK: 引文可往返、可校验")


if __name__ == "__main__":
    main()
