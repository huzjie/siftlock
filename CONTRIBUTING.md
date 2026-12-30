# Contributing

## 环境
- Python 3.10+
- 零第三方依赖（`tools/check_deps.py` 会查）

## 改代码前先跑
```bash
python -m unittest discover -s tests -q
python -m siftlock doctor
python scripts/verify_all.py --fast
```

## 硬约束
1. 分层单向（`tools/check_layers.py`），不可逆流；
2. 任何检查器扫到 0 条必须 FAIL；
3. 改完数字记得 `python tools/bump_claims.py`；
4. ADR 编号连续，新增写 `docs/adr/NNNN-*.md`。

## 提交
- 一个提交讲一件事，commit message 写清「先判什么后判什么」；
- 随代码更新 CHANGELOG 与对应 ADR。
