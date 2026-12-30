# 05 Profile 预设

9 份预设（`configs/profiles/`）：standard / strict-security / fresh-first /
coverage-first / short-context / authority-first / permissive / long-doc / audit。

## 怎么用
```bash
python -m siftlock sift "查询" --profile strict-security --index data/index.json
```

## 字段
| 字段 | 说明 |
|---|---|
| weights | 七维权重覆盖（未列出的沿用基准） |
| mmr_lambda | 0-1，越大越看信息密度 |
| block_on_poison | 命中投毒是否整条阻断 |
| default_top_k | 默认 top_k |
| default_max_tokens | 默认预算 |

## 加一份新预设
1. 复制 `standard.json` 改名；
2. `name` 必须与文件名一致（门禁会查）；
3. 运行 `python tools/check_profiles.py`。
