# ADR-0015 token 估算用 Decimal 整数

## 背景
预算判断是硬约束：`used + tokens <= budget` 的边界如果因为浮点误差漂移，
「刚好装下」会变成「就多一条」。

## 决策
`contract/tokens.py` 全程 `Decimal`：中文 ≈ 1.6 字 / token、ASCII ≈ 4 字符 /
token、换行 0.4，最后 `quantize(1, ROUND_HALF_UP)` 取整，`min 1`。
`estimate_tokens` 返回 int；预算比较只做整数运算。

## 后果
- 同一段文本两次算同一个 token 数（确定性）；
- 边界判断稳定，没有「0.9999 vs 1.0」这种抖动；
- 代价：估算不是精确分词（没装 tiktoken），保守向上取整，宁可少装。
