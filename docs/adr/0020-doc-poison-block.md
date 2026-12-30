# ADR-0020 文档投毒：命中即整条阻断

## 背景
间接注入把指令藏进文档：检索回来就进了模型上下文。这是 RAG 最常见的一类
攻击面。

## 决策
`runtime/gateway.py` 在命中块进入装配**之前**逐条 `check_document`；
命中 `POISON-*`（deny/error）且 `block_on_poison=True`（默认）时，
**整条查询返回 deny，不返回任何证据**。
`permissive` profile 可显式关闭阻断（只标注），这是配置选择，不是默认。

## 后果
- 被投毒的文档不会污染上下文；
- 误识别会阻断正常查询（保守方向）—— 可用 `permissive` 降级；
- 代价：每次查询多一轮内容扫描（O(命中块数)）。
