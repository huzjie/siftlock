# ADR-0010 预算装配三档降级

## 背景
上下文预算（max_tokens）是硬约束。装不下时常见做法是「截断」或「丢」，
但截断会切句子、丢会静默消失 —— 调用方都不知道发生了什么。

## 决策
`full → summary → drop` 三档：
- full：整块（能装下就放）；
- summary：首句（≤ 200 字 / ≤ 预算余量）；
- drop：进 `dropped` 列表，带原因与 token 数（**必须可见**）。

`NEVER_TRUNCATE = {system, summary}` 永不整条丢弃。

## 后果
- 每个决策都能回答「为什么这条没进」；
- token 算术用整数（`estimate_tokens` 向上取整），不存在浮点边界误差；
- 代价：summary 档是「丢信息换预算」，需要在报告里标注 tier。
