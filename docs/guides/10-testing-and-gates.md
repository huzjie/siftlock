# 10 测试与门禁

## 三层验收
```bash
python -m unittest discover -s tests -q   # 单测
python -m siftlock doctor                # 自检 40 项 / 6 组
python scripts/verify_all.py              # 单测 + doctor + 10 门禁 + 示例
```

## 10 道门禁
| 门禁 | 检查什么 |
|---|---|
| check_deps | 零第三方依赖（AST 扫 import） |
| check_layers | 分层单向依赖 |
| check_profiles | profile 预设合法 |
| check_schema | schema 可解析 |
| check_corpus | 34 条语料全部命中 |
| check_docs | 文档结构齐备 |
| check_claims | 文档口径一致 |
| check_pipeline | 6 场景冒烟 + 账本完整 |
| check_cli | CLI 子命令冒烟 |
| healthcheck | 结构完整 + doctor |

## 改完代码后
```bash
python tools/bump_claims.py   # 更新 docs/claims.json
python scripts/verify_all.py
```

## 检查器纪律
扫到 0 条 / 0 个文件 → FAIL。沉默失效的检查器比没有更糟（ADR-0019）。
