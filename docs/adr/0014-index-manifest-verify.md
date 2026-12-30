# ADR-0014 索引 manifest 自校验

## 背景
索引文件被改过、半截写盘、版本错位，如果「加载时静默成功」，检索会给出
错误排序而没人知道。

## 决策
索引 JSON 顶层带 `format_version=2` 与 `manifest`（每个 chunk 的
`{i, id, doc_id, hash}`）。
- 加载时 `format_version` 不匹配 → 报错（宁可失败不可错读）；
- `verify_manifest` 用内容重算 hash，与 manifest 不一致 → 报错；
- 写盘用临时文件 + `os.replace`（原子替换，不会半截）。

## 后果
- 索引损坏、改版、半截写盘都在加载时暴露；
- `payload.fingerprint` 是 chunk hash 的摘要，可对比两次构建是否一致（幂等）；
- 代价：每次加载多一次 hash 计算（chunk 数 × O(1)）。
