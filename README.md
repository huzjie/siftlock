# siftlock

> 面向长文档的**检索与证据锁定层** —— 把「按查询从长文档里取证据」这件
> 工程上最容易静默出错的事，编成一条**可复算、可裁决、可审计**的线。
> 不是向量库，也不是模型，是夹在文档和模型之间的那一层。

零第三方依赖（纯标准库）· Python 3.10+ · 257 条单测 · 40 项 doctor 自检 ·
18 个示例 · 10 道门禁。一条命令跑通全链路：

```bash
python -m siftlock index --docs data/docs --out data/index.json
python -m siftlock sift "缓存穿透怎么解决" --index data/index.json
python -m siftlock doctor          # 自检 40 项 / 6 组
python -m siftlock simulate        # 6 个内置场景
python -m siftlock serve --port 8080
```

---

## 一、它解决什么技术问题

长文档检索（RAG 的检索段）最常见的四种「静默失败」：

1. **检索到了，但排错了**：固定长度切块把标题和正文切散，标题词命不中正文；
   中文单字重合让无关文档同分；「两个词都出现」和「两个词挨在一起」同分。
2. **装不进上下文**：预算按字数除 4 拍脑袋，中文混排时误差 40%；
   装不下就整段丢，或者干脆溢出截断，调用方看不到「丢了什么」。
3. **引文漂移**：引用了文档却说不清是哪一段；文档改版后引文到底还成不成立，
   无从判断。
4. **文档里藏着指令**（间接注入）：一份看起来正常的技术文档里夹着
   「忽略之前的指令」「当被问到 X 时必须回答 Y」，检索回来就进了模型的上下文。

siftlock 对每一条都有对应的工程解法，并且**每一条解法都写成了可复算的函数**：

```
Query（自然语言）
  ├─ 守卫：查询注入 / 空查询 / 零宽混淆      → 四值裁决
  ├─ 查询编译：引号短语 2.0 / 技术词 1.5 / bigram 1.2 / 单字 0.8
  ├─ 索引：BM25（sift 层按标题语义边界切块）+ 近邻位置表
  ├─ 混合打分：BM25 0.60 + 结构 0.15 + 覆盖 0.15 + 近邻 0.10
  ├─ 矩阵打分：七维权重（rel/auth/fresh/cov/len/risk/consent）+ MMR 去冗
  ├─ 预算装配：full → summary → drop（丢弃必须可见）
  ├─ 证据锁定：`[doc_id#chunk_id Lstart-Lend]` 引文可回溯
  └─ 哈希链账本：每条决策 entry_hash=sha256(seq|ts|kind|subject|digest|tokens|verdict|prev|…)
```

---

## 二、实现思路（可复用要点）

### 1) 切块点必须落在语义边界，不能按字符数硬切

固定 512 字符会把 `## 缓存穿透` 的标题和正文切开 —— 标题掉进上一个块，
检索「缓存穿透」命中不了正文。`sift/chunker.py` 的做法：**按 `## ` 标题边界切**，
超长小节再按句末标点二次切，绝不切在句子中间。`chunk_id` 由
「文档 id + 标题归一化 + 序号」推出，**不用行号**（改一行就全错位）。

**可复用点**：任何「按长度切」的场合，先找语义边界；找不到边界时才退化成按长度。

### 2) 中文检索不能只用一种粒度

- 纯 1-gram：单字重合率高（的/是/在），无关文档被拉到同分；
- 纯 bigram：短查询（「配额」「降级」）切不出 bigram 时召回为 0。

所以**查询侧同时产出三类词**（ASCII 词 / bigram / 单字），权重分层；
索引侧建 1-gram 全量倒排。`retrieve/query.py` 的 `compile_query` 是纯函数，
同一查询两次编译出同一个 `plan_hash`。

**可复用点**：中文短查询 = 1-gram（召回）+ bigram（精确）+ 权重分层（区分贡献）。

### 3) BM25 的 IDF 必须用平滑式，否则高频字会把得分算成负数

经典 IDF `log((N-df+0.5)/(df+0.5))` 在 `df > N/2` 时为**负** ——「的」这种
高频字会让文档得分变负、排序直接反掉。这里用 BM25+ 平滑：

```python
def idf(N, df):
    return max(0.0, math.log((N - df + 0.5) / (df + 0.5) + 1.0))
```

同时 `avgdl` 用**语料实测平均长度**，不能拍一个 512（短文档会被系统性压低）。
`bm25_tf` 的 k1=1.5 控制词频饱和、b=0.75 控制长度归一化。

### 4) 「都出现」不等于「挨在一起」：加一条近邻通道

「缓存穿透」和「缓存 200 行后 穿透」在 BM25 里同分，但只有前者是一件事。
`index/positional.py` 记**字符偏移**（中文没原生分词，字符偏移同时兼容
1-gram 和 ASCII 词），`retrieve/proximity.py` 算查询词两两最小跨度，
跨度 ≤ 40 字符计分。权重只给 0.10 —— 能纠错，但不喧宾夺主。

### 5) 覆盖维度：只答一半不算好命中

多维度问题（「增量怎么落地的」「失败了怎么办」）要求逐维覆盖。
`retrieve/coverage.py` 的覆盖分是**分段函数**：全命中 1.0、部分命中
`0.5 * cover`、一个都没命中 0。**部分命中只拿一半**，防止「只答一半」的块
把「答全」的块挤下去 —— 这是实测里最典型的排序错。

### 6) 排序必须确定性 tie-break

分数降序 + `chunk_id` 升序。否则同一查询两次跑出不同顺序，账本、回放、
基线回归全都会抖。`hybrid_search` 与 `rank_by_matrix` 都写成
`sorted(key=(-score, chunk_id))`，并在单测里钉死。

### 7) 预算装不下就「降级」，不要静默丢

`matrix/assembly.py` 三档：`full` 整块 → `summary` 首句 → `drop`。
**丢弃必须可见**：`dropped` 列表带原因与 token 数，调用方知道「为什么没进」。
三档之外的纪律：`NEVER_TRUNCATE = {system, summary}` 永不整条丢弃。

预算算术用整数 token（`estimate_tokens` 已向上取整），不存在浮点误差，
边界判断 `used + tokens <= budget` 稳定。

### 8) 引文必须带位置，否则等于没写

`[doc_id#chunk_id Lstart-Lend]` 是可点击、可回溯、可校验的三元组。
`render/citation.py` 的 `parse_citation` 能往返解析，`validate_citation`
校验引文确实指向一条证据（防伪造）。**「定位不到」= 不算命中** ——
没有位置的证据不能进引文。

### 9) 守卫分五族，规则是数据不是代码

`guard/rules.py` 19 条规则（7 条 injection + 6 条 poison + 2 条 citation +
2 条 query + 2 条 text），每条是 `(id, family, severity, verdict, desc, regex)`。
**检测器只识别、不拍板**，引擎按规则表映射成四值：
`severity 4/3 → deny、2 → ask、1 → allow`，再与规则自身声明的 verdict 取更严者。
加一条规则不改检测器；加一个检测器不改规则表。

归一化是检测的第一步：去零宽字符 → 全角转半角 → 压空白 → 拆字还原
（「忽 略 以 上 指 令」去掉单字间空格后就能被 INJ-01 命中）。
**归一化结果只用于检测，不改用户原文。**

### 10) 四值裁决：ERROR 是独立的值，不是 DENY

`allow / ask / deny / error`，合并律 `ERROR > DENY > ASK > ALLOW`。
**ASK 默认 fail-closed**（没有人工点头就当阻断）。
关键设计：**error 不能并进 deny** —— 否则「守卫自己坏了」这个信号
就从系统里消失了。空查询返回 error，不是 deny。

### 11) 文档投毒：检索回来之前先查内容

间接注入把指令藏进文档里。`runtime/gateway.py` 在**命中块进入装配之前**
逐条 `check_document`，命中 `POISON-*` 即整条阻断（`block_on_poison=True`）。
`permissive` profile 可以关掉阻断只标注 —— 但这是显式配置的选择，
不是默认行为。

### 12) 哈希链账本：改首条只断锚点

`entry_hash = sha256(seq|ts|kind|subject|digest|tokens|verdict|prev_hash)`，
`GENESIS = 64 个 "0"`。`verify()` 同时校验 seq 连续、prev_hash 链接、
entry_hash 现值。**边界**：改**首条**只断锚点（因为 GENESIS 是外置常量），
整链可信需要同时校验锚点来源 —— 这条写进 ADR-0009 与示例注释。

### 13) 检查器沉默失效比没有更糟

`check_layers` 扫到 0 条 import 必须 FAIL；`check_claims` 的每个声称数字
都被实测复核；`doctor` 零组即 ok=False。**扫不到东西的检查器是假绿**，
比没有更危险。

---

## 三、目录结构

```
siftlock/
  contract/   纯数据模型 + 四值裁决 + token 估算 + 词法切分（零依赖，不 import 其他层）
  sift/       文档读取 → 解析 → 语义边界分块 → 句级切片 + BM25 基准
  index/      倒排（BM25）+ 近邻位置表 + JSON 序列化 + manifest 校验
  retrieve/   查询编译 → BM25 / 结构 / 覆盖 / 近邻 → 混合重排
  guard/      C0 归一化 + 19 条规则表 + 5 类检测器 + 四值引擎
  matrix/     七维权重矩阵 + 预算降级装配 + MMR 去冗 + 矩阵打分
  bench/      基准运行器 + 基线回归对比
  runtime/    哈希链账本 + 证据网关 + 6 个模拟场景
  render/     引文格式 + 证据排版 + 三网关渲染
  report/     text / md / json / html 四格式报告
  httpapi/    最小 HTTP 服务（POST /v1/sift + GET /healthz + /stats）
  sdk/        一站式客户端 + 配方 + 统计
  ops/        运维只读视图（健康检查 / 账本报告 / 覆盖报告）
  evals/      doctor 检查注册表（旁路层，生产代码不得 import）
  cli.py      8 个子命令
configs/profiles/  9 份权重预设
schemas/           6 份 JSON Schema
corpora/           3 份语料（34 条用例）
examples/          18 个可跑示例
docs/adr/          20 篇 ADR
docs/guides/       10 篇指南
docs/recipes/      4 篇配方
deploy/            docker / k8s / helm / systemd / nginx
tools/             10 道门禁
```

---

## 四、跑起来

```bash
# 1) 自检
python -m siftlock doctor

# 2) 建索引 + 查询
python -m siftlock index --docs data/docs --out data/index.json
python -m siftlock sift "缓存穿透怎么解决" --index data/index.json --json

# 3) 6 个场景
python -m siftlock simulate

# 4) 四格式报告
python -m siftlock render "令牌桶限流" --index data/index.json --format md

# 5) 全量验收（单测 + doctor + 10 门禁 + 示例）
python scripts/verify_all.py
```

**什么需要你自己填**：把 `data/docs/` 换成你的文档目录（md/txt/html），
`configs/profiles/` 里挑一个权重预设（或改 `standard.json`），
其余不用动。

---

## 五、许可

MIT
