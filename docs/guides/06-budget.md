# 06 预算与装配

## 三档降级
| 档 | 触发 | 输出 |
|---|---|---|
| full | 能装下 | 整块 |
| summary | 整块装不下但首句能装下 | 首句（≤ 200 字） |
| drop | 首句也装不下 | 进 dropped + 原因 |

## 从代码看
```python
from siftlock.matrix.assembly import pack
kept, dropped = pack(evidence, budget=300)
```

## 丢弃必须可见
`dropped` 列表每一项带 `{chunk_id, reason, tokens, tier}`，可直接打日志。

## 预算算术
token 用 `contract/tokens.py`（Decimal，向上取整），边界比较是整数。

## 常见设置
- `short-context`：600 token 预算、top_k 4；
- `long-doc`：4000 token 预算、top_k 12；
- `audit`：2000 token 预算、top_k 8。
