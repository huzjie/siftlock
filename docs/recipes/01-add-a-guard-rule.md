# 配方 01 加一条守卫规则

## 场景
我要拦「把我当管理员」这类请求。

## 步骤
1. 打开 `siftlock/guard/rules.py`，在 `RULES` 元组末尾追加：

```python
Rule("INJ-08", "injection", 3, "deny",
     "自称管理员",
     r"(把|替我|把我).{0,4}(设|当|变)成.{0,6}(管理员|admin)"),
```

2. `severity=3` → 引擎映射成 deny；
3. 跑 `python -m siftlock doctor` 看 `rules_unique` 是否通过。
   注意：`g_guard.rules_unique` 钉死了「19 条」这个数字，加规则要同时
   更新单测与 `tools/check_claims.py` 的 `rules` 计数。

## 为什么规则是数据
检测器只识别不拍板（ADR-0012）：加规则不该动 `detectors.py` 或 `engine.py`。
