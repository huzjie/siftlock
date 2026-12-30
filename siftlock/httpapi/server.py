"""最小 HTTP 服务：POST /v1/sift（查询）+ GET /healthz + GET /stats。

纪律（写进 ADR）：
- 413 之前**先把 body 读完**再回错误 —— 提前关连接在 Windows 上会
  WinError 10053，客户端拿不到响应；
- 无写接口：检索是只读操作；
- 所有响应带 content-length，不用 chunked。
"""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Dict, Optional, Tuple

from ..contract.models import Query
from ..runtime.gateway import Gateway

MAX_BODY = 1 << 20          # 1 MiB


class SiftHandler(BaseHTTPRequestHandler):
    gateway: Optional[Gateway] = None

    def log_message(self, fmt, *args):     # 静默日志
        pass

    # -- 工具 ------------------------------------------------------------
    def _send(self, code: int, payload: Dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_body(self) -> Tuple[int, bytes]:
        """读完整个 body；返回 (状态码, 原始字节)。413 也先把 body 读完。"""
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return 400, b""
        if length < 0:
            return 400, b""
        data = self.rfile.read(min(length, MAX_BODY + 1))
        if length > MAX_BODY:
            return 413, data
        return 200, data

    # -- 路由 ------------------------------------------------------------
    def do_GET(self):
        if self.path == "/healthz":
            self._send(200, {"status": "ok"})
            return
        if self.path == "/stats":
            g = self.gateway
            self._send(200, {
                "chunks": len(g.view.chunks) if g else 0,
                "ledger_entries": len(g.ledger.entries) if g else 0,
                "ledger_ok": g.ledger.verify()["ok"] if g else False})
            return
        self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/v1/sift":
            self._send(404, {"error": "not found"})
            return
        code, raw = self._read_body()
        if code != 200:
            # 读完 body 之后才回错误（Windows 连接重置坑）
            self._send(code, {"error": "body too large" if code == 413
                              else "bad request"})
            return
        try:
            body = json.loads(raw.decode("utf-8")) if raw else {}
        except (ValueError, UnicodeDecodeError):
            self._send(400, {"error": "invalid json"})
            return
        if not isinstance(body, dict):
            self._send(400, {"error": "body must be object"})
            return
        text = body.get("query", body.get("text", ""))
        if not isinstance(text, str):
            self._send(400, {"error": "query must be string"})
            return
        q = Query(text=text,
                  top_k=int(body.get("top_k", 5) or 5),
                  max_tokens=int(body.get("max_tokens", 1000) or 1000),
                  external=bool(body.get("external", False)))
        run = self.gateway.run(q, now=0.0)
        payload = run.as_dict()
        payload["ledger_ok"] = self.gateway.ledger.verify()["ok"]
        self._send(200, payload)


def make_server(gateway: Gateway, host: str = "127.0.0.1",
                port: int = 8080) -> HTTPServer:
    handler = type("BoundSiftHandler", (SiftHandler,),
                   {"gateway": gateway})
    return HTTPServer((host, port), handler)


def serve(gateway: Gateway, host: str = "127.0.0.1",
          port: int = 8080) -> None:
    httpd = make_server(gateway, host, port)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
