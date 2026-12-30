# ADR-0017 HTTP 服务只读 + 413 先把 body 读完

## 背景
（1）检索是只读操作，加写接口会引入状态与权限问题；
（2）大 body 提前关连接在 Windows 上会 WinError 10053（客户端拿不到响应）。

## 决策
- 只暴露 `POST /v1/sift`（查询）与 `GET /healthz`、`GET /stats`，**无写接口**；
- `_read_body` 无论大小都先把 body 读完，再决定回 400/413；
- 所有响应带 `Content-Length`，不用 chunked。

## 后果
- 客户端能稳定拿到 413（不会看到连接被重置）；
- 无状态：多副本可随意扩缩；
- 代价：没有鉴权层（由反向代理承担，见 deploy/nginx）。
