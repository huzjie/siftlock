# 04 打分：四通道混合 + 七维矩阵

## 第一层：四通道混合（retrieve/hybrid.py）
| 通道 | 权重 | 说明 |
|---|---|---|
| BM25 | 0.60 | 词频 × IDF × 长度归一化 |
| struct | 0.15 | 标题/父标题命中 |
| cover | 0.15 | 覆盖维度满足率（分段：全 1.0 / 半 0.5×比例） |
| prox | 0.10 | 查询词近邻（跨度 ≤ 40 字符） |

排序：分数降序 + chunk_id 升序（确定性 tie-break）。

## 第二层：七维矩阵（matrix/weights.py）
| 维度 | 默认权重 | 来源 |
|---|---|---|
| rel | 0.32 | 混合分 |
| auth | 0.14 | 文档 authority |
| fresh | 0.10 | age_days 半衰（90 天） |
| cov | 0.20 | 覆盖维度 |
| len | 0.10 | 长度适中度 [40, 600] 字 |
| risk | 0.09 | 守卫裁决反推 |
| consent | 0.05 | 外部来源 |

## 调参入口
profile 预设（`configs/profiles/*.json`）里的 `weights` 覆盖基准。

## 可解释性
`Hit.parts` 给出了分项分；`matrix.explain(atoms)` 给出每个维度的贡献。
