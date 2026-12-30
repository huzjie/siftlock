#!/usr/bin/env python3
"""16 HTTP 服务：起服务 → curl 查询 → 断言 → 退出（非常驻）。"""
import json
import os
import sys
import threading
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from siftlock.index.builder import build_from_texts
    from siftlock.httpapi.server import make_server
    from siftlock.runtime.gateway import Gateway, IndexView
    gw = Gateway(IndexView.from_built(build_from_texts(
        {"a.md": "## 缓存穿透\n\n缓存穿透是指查询不存在的数据，解法是缓存空值。\n"})))
    httpd = make_server(gw, "127.0.0.1", 0)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    try:
        base = "http://127.0.0.1:%d" % port
        with urllib.request.urlopen(base + "/healthz", timeout=3) as r:
            print("healthz:", r.status, r.read().decode()[:40])
        req = urllib.request.Request(
            base + "/v1/sift",
            data=json.dumps({"query": "缓存穿透怎么解决", "top_k": 3,
                             "max_tokens": 300}).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=5) as r:
            body = json.loads(r.read().decode("utf-8"))
        print("verdict=%s evidence=%d ledger_ok=%s" % (
            body["verdict"], len(body["evidence"]), body.get("ledger_ok")))
        assert body["verdict"] == "allow" and body["evidence"]
        assert body["ledger_ok"] is True
        print("OK: HTTP 服务可用")
    finally:
        httpd.shutdown()
        httpd.server_close()


if __name__ == "__main__":
    main()
