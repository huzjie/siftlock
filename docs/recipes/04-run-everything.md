# 配方 04 一次跑通全部

```bash
# 1) 建索引
python -m siftlock index --docs data/docs --out data/index.json

# 2) 单测
python -m unittest discover -s tests -q

# 3) 自检
python -m siftlock doctor

# 4) 10 道门禁
python scripts/verify_all.py --fast

# 5) 示例全量
python scripts/run_examples.py

# 6) 口径（改完数字后）
python tools/bump_claims.py && python tools/check_claims.py
```

## 建议顺序
改代码 → 跑门禁(bump_claims 若数字变了) → 全量验收。
`verify_all.py` 最后会打印 `ALL PASS` 或 `FAIL`。
