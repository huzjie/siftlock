# 09 HTTP 服务

## 启动
```bash
python -m siftlock serve --port 8080
```

## 路由
| 方法 | 路径 | 说明 |
|---|---|---|
| GET | /healthz | 健康检查 |
| GET | /stats | 索引 chunk 数 + 账本条数 + 账本是否完整 |
| POST | /v1/sift | 检索（body: {query, top_k, max_tokens, external}） |

## 示例
```bash
curl -X POST http://127.0.0.1:8080/v1/sift \
  -H 'Content-Type: application/json' \
  -d '{"query":"缓存穿透怎么解决","top_k":3,"max_tokens":400}'
```

## 纪律
- 无写接口（只读）；
- 413 之前先把 body 读完（Windows 连接重置坑，见 ADR-0017）；
- 所有响应带 content-length。

## 响应字段
`verdict / used_tokens / budget / evidence / dropped / reasons / ledger_ok`
