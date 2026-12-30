# ADR-0001 零第三方依赖

## 背景
siftlock 要在任意 Python 3.10+ 环境里直接跑，不能因为装不上 numpy / tiktoken /
rank_bm25 就起不来。检索与守卫本该是确定性计算，依赖越少越可复算。

## 决策
只用标准库。`tools/check_deps.py` 用 AST 扫描 `siftlock/` 全部 import，
出现非标准库条目即 FAIL；扫到 0 个文件也 FAIL（检查器沉默失效）。

## 后果
- 好处：`pip install` 零运行时依赖，Docker 镜像 ~120MB，CI 秒装。
- 代价：token 计数、BM25、哈希链、MMR 全部自己实现，需要单测钉死。
- 代价：中文分词没有 jieba，用 1-gram + bigram 双通道替代（见 ADR-0003）。
