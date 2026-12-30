"""命令行入口：index / sift / doctor / profile / render / serve / simulate / version。

子命令（与 docs/guides/11-cli.md 一一对应）：
  index     建索引（目录 → 索引 json）
  sift      查询并输出证据
  doctor    自检套件（40 项 / 6 组）
  profile   列出 profile 预设
  render    渲染报告（text/md/json/html）
  serve     起最小 HTTP 服务
  simulate  6 个内置场景
  version   版本
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import List, Optional

from . import __version__
from .config import list_profiles, load_profile
from .contract.errors import SiftlockError
from .contract.models import Query
from .index.builder import build_from_directory, save as save_index
from .index.payload import read_payload
from .report.render import (render_html, render_json, render_md,
                            render_text)
from .runtime.gateway import Gateway, IndexView
from .runtime.simulate import build_scenarios, run_simulation

P = argparse.ArgumentParser


def _build_gateway(index_path: str, profile: str) -> Gateway:
    payload = read_payload(index_path)
    view = IndexView.from_payload(payload)
    prof = {}
    try:
        prof = load_profile(profile)
    except Exception:
        prof = {}
    return Gateway(view, profile=profile,
                   weights=prof.get("weights") or None,
                   mmr_lambda=float(prof.get("mmr_lambda", 0.7)),
                   block_on_poison=bool(prof.get("block_on_poison", True)))


def cmd_index(args) -> int:
    built = build_from_directory(args.docs)
    save_index(built, args.out)
    print("indexed %d docs / %d chunks → %s" % (
        len(built.documents), len(built.chunks), args.out))
    return 0


def cmd_sift(args) -> int:
    gw = _build_gateway(args.index, args.profile)
    q = Query(args.query, top_k=args.top_k, max_tokens=args.max_tokens,
              external=args.external)
    r = gw.run(q, now=0.0)
    data = r.as_dict()
    if args.json:
        print(render_json(data))
    else:
        print(render_text(data))
    return 0


def cmd_doctor(args) -> int:
    from .evals.load_all import load_all
    from .evals.registry import run_doctor
    load_all()
    rep = run_doctor(verbose=not args.json)
    if args.json:
        print(render_json(rep))
    else:
        print("doctor %d/%d groups=%d ok=%s" % (
            rep["passed"], rep["total"], rep["groups"], rep["ok"]))
    return 0 if rep["ok"] else 1


def cmd_profile(args) -> int:
    for name in list_profiles():
        p = load_profile(name)
        print("%-16s %s" % (name, p.get("description", "")))
    return 0


def cmd_render(args) -> int:
    gw = _build_gateway(args.index, args.profile)
    r = gw.run(Query(args.query, top_k=args.top_k, max_tokens=args.max_tokens),
               now=0.0)
    data = r.as_dict()
    if args.format == "json":
        print(render_json(data))
    elif args.format == "html":
        print(render_html(data))
    elif args.format == "md":
        print(render_md(data))
    else:
        print(render_text(data))
    return 0


def cmd_serve(args) -> int:
    from .httpapi.server import serve
    gw = _build_gateway(args.index, args.profile)
    print("serving on http://%s:%d" % (args.host, args.port))
    serve(gw, args.host, args.port)
    return 0


def cmd_simulate(args) -> int:
    gw = _build_gateway(args.index, args.profile)
    results = run_simulation(gw, build_scenarios())
    bad = 0
    for sc, res in results:
        mark = "PASS" if res["ok"] else "MISMATCH"
        if not res["ok"]:
            bad += 1
        print("%-8s %-30s verdict=%-5s ev=%d %s" % (
            sc.sid, sc.note[:30], res["verdict"], res["evidence"], mark))
    print("simulate %d/%d" % (len(results) - bad, len(results)))
    return 0 if bad == 0 else 1


def cmd_version(args) -> int:
    print("siftlock %s" % __version__)
    return 0


def build_parser():
    ap = P(description="siftlock")
    sub = ap.add_subparsers(dest="cmd")

    p = sub.add_parser("index", help="建索引（目录 → 索引 json）")
    p.add_argument("--docs", required=True)
    p.add_argument("--out", default="data/index.json")
    p.set_defaults(func=cmd_index)

    p = sub.add_parser("sift", help="查询并输出证据")
    p.add_argument("query")
    p.add_argument("--index", default="data/index.json")
    p.add_argument("--top-k", type=int, default=5)
    p.add_argument("--max-tokens", type=int, default=800)
    p.add_argument("--profile", default="standard")
    p.add_argument("--external", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_sift)

    p = sub.add_parser("doctor", help="自检套件")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_doctor)

    p = sub.add_parser("profile", help="列出 profile 预设")
    p.set_defaults(func=cmd_profile)

    p = sub.add_parser("render", help="渲染报告")
    p.add_argument("query")
    p.add_argument("--index", default="data/index.json")
    p.add_argument("--format", default="md",
                   choices=["md", "json", "html", "text"])
    p.add_argument("--top-k", type=int, default=5)
    p.add_argument("--max-tokens", type=int, default=800)
    p.add_argument("--profile", default="standard")
    p.set_defaults(func=cmd_render)

    p = sub.add_parser("serve", help="最小 HTTP 服务")
    p.add_argument("--index", default="data/index.json")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8080)
    p.add_argument("--profile", default="standard")
    p.set_defaults(func=cmd_serve)

    p = sub.add_parser("simulate", help="6 个内置场景")
    p.add_argument("--index", default="data/index.json")
    p.add_argument("--profile", default="standard")
    p.set_defaults(func=cmd_simulate)

    p = sub.add_parser("version", help="版本")
    p.set_defaults(func=cmd_version)
    return ap


def main(argv: Optional[List[str]] = None) -> int:
    ap = build_parser()
    args = ap.parse_args(argv)
    if not getattr(args, "func", None):
        ap.print_help()
        return 0
    try:
        return args.func(args)
    except SiftlockError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
