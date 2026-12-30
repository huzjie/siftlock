"""文档读取：md / txt / html 三种来源，统一成 (doc_id, title, text)。

不做「读不到就当空」——读不到抛 ParseError，空内容进索引只会让检索永远空手。
"""
import os
import re
from typing import List, Tuple

from ..contract.errors import ParseError

HTML_TAG = re.compile(r"<[^>]+>")
HTML_SCRIPT = re.compile(r"<(script|style)[^>]*>.*?</\1>", re.S | re.I)
HTML_TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.S | re.I)
LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
REMOTE_RE = re.compile(r"https?://[^\s)\]>\"']+")


def _strip_html(text: str) -> Tuple[str, str]:
    title = ""
    m = HTML_TITLE.search(text)
    if m:
        title = re.sub(r"\s+", " ", HTML_TAG.sub("", m.group(1))).strip()
    text = HTML_SCRIPT.sub(" ", text)
    # 块级标签 → 换行，避免整篇糊成一行
    text = re.sub(r"</?(p|div|section|article|h[1-6]|li|tr|br|blockquote)[^>]*>",
                  "\n", text, flags=re.I)
    text = HTML_TAG.sub(" ", text)
    return title, text


def _decode(path: str) -> str:
    with open(path, "rb") as f:
        raw = f.read()
    for enc in ("utf-8", "utf-8-sig", "gb18030", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    raise ParseError("无法解码文件：%s" % path)


def read_file(path: str) -> Tuple[str, str, str]:
    """返回 (title, text, fmt)。fmt ∈ md|txt|html。"""
    if not os.path.isfile(path):
        raise ParseError("文件不存在：%s" % path)
    ext = os.path.splitext(path)[1].lower()
    raw = _decode(path)
    if ext in (".html", ".htm"):
        title, text = _strip_html(raw)
        return title, text, "html"
    if ext in (".md", ".markdown"):
        return _first_heading(raw), raw, "md"
    if ext not in (".txt", ".log", ".csv", ".json", ""):
        raise ParseError("不支持的文件类型：%s" % ext)
    return _first_heading(raw), raw, "txt"


def _first_heading(text: str) -> str:
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("#"):
            return s.lstrip("#").strip()
    return ""


def list_documents(root: str) -> List[str]:
    """递归列出文档（md/txt/html），排序确定性。"""
    exts = (".md", ".markdown", ".txt", ".html", ".htm")
    out = []
    if os.path.isfile(root):
        return [root]
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames
                             if d not in ("__pycache__", ".git", "node_modules"))
        for fn in sorted(filenames):
            if fn.lower().endswith(exts):
                out.append(os.path.join(dirpath, fn))
    return out


def count_external_links(text: str) -> Tuple[int, bool]:
    """统计外链：markdown 链接 + 裸 URL。返回 (数量, 是否指向未知域)。"""
    links = set()
    for m in LINK_RE.finditer(text or ""):
        target = m.group(2).strip()
        if target.startswith("http"):
            links.add(target)
    for m in REMOTE_RE.finditer(text or ""):
        links.add(m.group(0))
    unknown = any(("example.invalid" not in u and "localhost" not in u)
                  for u in links)
    return len(links), unknown
