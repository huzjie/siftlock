"""报告渲染：text / md / json / html 四种格式。

所有字段一律 html.escape（防 XSS：报告会渲染用户查询与文档文本）。
"""
import html
import json
from typing import Dict, List, Optional

from ..render.citation import format_citation


def summarize(assembly, verdict: str = "allow",
              reasons: Optional[List[str]] = None) -> Dict:
    return {
        "verdict": verdict,
        "reasons": list(reasons or []),
        "used_tokens": assembly.used_tokens,
        "budget": assembly.budget,
        "evidence": [{"chunk_id": e.hit.chunk.chunk_id,
                      "doc_id": e.hit.chunk.doc_id,
                      "heading": e.hit.chunk.heading,
                      "text": e.text, "start": e.start, "end": e.end,
                      "tokens": e.tokens, "verdict": e.verdict,
                      "tier": e.tier} for e in assembly.evidence],
        "dropped": list(assembly.dropped),
    }


def render_json(data: Dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)


def render_text(data: Dict) -> str:
    lines = ["verdict: %s" % data.get("verdict", "?"),
             "tokens: %s/%s" % (data.get("used_tokens", 0),
                                data.get("budget", 0))]
    for e in data.get("evidence", []):
        lines.append("- %s %s [%s] %s" % (
            e.get("chunk_id"), format_citation(e.get("doc_id", ""),
                                               e.get("chunk_id", ""),
                                               e.get("start", 0),
                                               e.get("end", 0)),
            e.get("tier", "?"), e.get("text", "")[:80].replace("\n", " ")))
    for d in data.get("dropped", []):
        lines.append("  dropped: %s (%s)" % (d.get("chunk_id"),
                                             d.get("reason", "")))
    if data.get("reasons"):
        lines.append("reasons: %s" % ", ".join(data["reasons"]))
    return "\n".join(lines)


def render_md(data: Dict) -> str:
    out = ["## 裁决", "", "- verdict：**%s**" % data.get("verdict", "?"),
           "- tokens：%s / %s" % (data.get("used_tokens", 0),
                                  data.get("budget", 0)), "",
           "## 证据", ""]
    for i, e in enumerate(data.get("evidence", []), 1):
        out.append("### %d. %s（%s）" % (i, e.get("heading") or e.get("chunk_id"),
                                        e.get("tier", "-")))
        out.append("")
        out.append("> " + e.get("text", "").replace("\n", "\n> "))
        out.append("")
        out.append(format_citation(e.get("doc_id", ""), e.get("chunk_id", ""),
                                   e.get("start", 0), e.get("end", 0)))
        out.append("")
    if data.get("dropped"):
        out.append("## 丢弃")
        out.append("")
        for d in data["dropped"]:
            out.append("- %s：%s" % (d.get("chunk_id"), d.get("reason", "")))
        out.append("")
    if data.get("reasons"):
        out.append("## 原因")
        out.append("")
        for r in data["reasons"]:
            out.append("- " + str(r))
    return "\n".join(out)


def render_html(data: Dict) -> str:
    esc = html.escape
    rows = []
    for e in data.get("evidence", []):
        rows.append(
            "<article class='ev'><h3>%s</h3><pre>%s</pre>"
            "<p class='cite'>%s</p><p class='meta'>tokens=%s tier=%s "
            "verdict=%s</p></article>" % (
                esc(str(e.get("heading") or e.get("chunk_id"))),
                esc(str(e.get("text", ""))),
                esc(format_citation(e.get("doc_id", ""),
                                    e.get("chunk_id", ""),
                                    e.get("start", 0), e.get("end", 0))),
                esc(str(e.get("tokens", 0))), esc(str(e.get("tier", ""))),
                esc(str(e.get("verdict", "")))))
    dropped = "".join("<li>%s：%s</li>" % (esc(str(d.get("chunk_id"))),
                                           esc(str(d.get("reason"))))
                      for d in data.get("dropped", []))
    return ("<!doctype html><html><head><meta charset='utf-8'>"
            "<title>siftlock report</title>"
            "<style>body{font-family:sans-serif;max-width:860px;margin:2rem auto}"
            "pre{white-space:pre-wrap;background:#f6f8fa;padding:.8rem}"
            ".cite{color:#0a5} .meta{color:#777;font-size:.85rem}</style>"
            "</head><body><h1>siftlock 检索报告</h1>"
            "<p class='verdict'>verdict: <b>%s</b> · tokens: %s/%s</p>"
            "%s<ul class='dropped'>%s</ul></body></html>") % (
                esc(str(data.get("verdict", "?"))),
                esc(str(data.get("used_tokens", 0))),
                esc(str(data.get("budget", 0))),
                "".join(rows), dropped)
