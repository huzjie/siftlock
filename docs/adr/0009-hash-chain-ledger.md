# ADR-0009 哈希链账本

## 背景
「当时为什么取到这几条证据」要能复算。日志会被改，需要不可否认的账本。

## 决策
每条 `entry_hash = sha256(seq|ts|kind|subject|digest|tokens|verdict|prev_hash)`，
`GENESIS = "0" * 64`。`verify()` 同时校验 seq 连续、prev_hash 链接、
entry_hash 现值。

## 后果
- 改任意一条字段 → 该条 hash 对不上；
- 删条目 → 下一条 prev_hash 对不上；
- **边界**：改**首条**只断锚点（GENESIS 是外置常量，不在链内）——
  整链可信需要同时校验锚点来源。示例 14 专门演示这条边界。
- 代价：账本单写，不适合高并发（下一个版本可考虑分段链）。
