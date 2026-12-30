# Changelog

## 1.0.0 — 2026-12-30

首个版本：面向长文档的检索与证据锁定层。

### 新增
- **contract**：纯数据模型 + 四值裁决 + token 估算（Decimal）+ 词法切分
- **sift**：md/txt/html 读取 + 语义边界分块 + 句级切片 + BM25 基准
- **index**：倒排（BM25）+ 近邻位置表 + JSON 序列化 + manifest 校验
- **retrieve**：查询编译 + BM25 / 结构 / 覆盖 / 近邻 四通道混合重排
- **guard**：C0 归一化 + 19 条规则表 + 5 类检测器 + 四值引擎
- **matrix**：七维权重矩阵 + 预算三档降级装配 + MMR 去冗 + 矩阵打分
- **bench**：基准运行器 + 基线回归对比
- **runtime**：哈希链账本 + 证据网关 + 6 个模拟场景
- **render**：引文定位符 + 证据排版 + 三网关渲染
- **report**：text / md / json / html 四格式报告
- **httpapi**：最小 HTTP 服务（POST /v1/sift + GET /healthz + /stats）
- **sdk**：一站式客户端 + 配方 + 统计
- **ops**：健康检查 / 账本报告 / 覆盖报告
- **evals**：doctor 40 项自检 / 6 组
- **cli**：8 个子命令
- 9 份权重 profile / 6 份 schema / 3 份语料（34 条）/ 20 篇 ADR / 10 篇指南 / 4 篇配方 / 18 个示例 / 10 道门禁

### 设计要点
- 块级引用定位：`[doc_id#chunk_id Lstart-Lend]`
- 预算装配：full → summary → drop（丢弃可见）
- 四值裁决：ERROR > DENY > ASK > ALLOW，ASK 默认 fail-closed
- 哈希链账本：改首条只断锚点（见 ADR-0009）
