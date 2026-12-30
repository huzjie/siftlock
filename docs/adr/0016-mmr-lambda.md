# ADR-0016 MMR 去冗（λ 平衡相关与多样）

## 背景
只按分数贪心选证据，会把「同一段话的不同版本」全选进来：上下文花掉了、
信息量没增加。

## 决策
Maximal Marginal Relevance：
`score_i = λ·rel_i − (1−λ)·max_j similarity(i, j)`，λ 默认 0.7。
相似度用「中文 bigram 集合 Jaccard」——纯确定性、可复算。

## 后果
- 重复证据被压下去，多样性提升（`diversity_ratio` 可量化）；
- 代价：λ 需要按场景调（`short-context` profile 用 0.7，`long-doc` 用 0.6
  允许更发散）。
- 注意：`duplicates()` 能找出近似重复对（≥ 0.8）用于二次校验。
