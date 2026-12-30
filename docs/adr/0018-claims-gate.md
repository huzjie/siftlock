# ADR-0018 文档口径门禁

## 背景
文档里的「N 条单测 / N 份预设 / N 篇 ADR」很容易写旧：改完代码忘更新文档，
读者信了错误数字。

## 决策
`tools/check_claims.py` 计算实测数字（单测数 / profile 数 / schema 数 /
语料数 / 示例数 / ADR 数 / doctor 项数与组数 / py 模块数）与 `docs/claims.json`
比对，不一致即 FAIL。`tools/bump_claims.py` 负责按实测写入。

## 后果
- 改完代码必须重新 bump，否则 CI 红；
- 数字必须在全部测试补完之后重新统计再定稿（沿用 12-13 的教训）；
- 代价：多一步操作，但换来「文档不撒谎」。
