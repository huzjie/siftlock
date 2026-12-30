# 01 快速开始

## 三条命令

```bash
python -m siftlock index --docs data/docs --out data/index.json
python -m siftlock sift "缓存穿透怎么解决" --index data/index.json
python -m siftlock doctor
```

## 用 Python API

```python
from siftlock.sdk.client import Siftlock

c = Siftlock.load("data/index.json")
r = c.search("缓存穿透怎么解决", top_k=3, max_tokens=300)
print(r.verdict, len(r.evidence))
for e in r.evidence:
    print(e.hit.chunk.chunk_id, e.start, e.end, e.text[:40])
```

## 下一步
- 想换权重：`docs/guides/05-profiles.md`
- 想看报告：`docs/guides/08-render.md`
- 想看守卫规则：`docs/guides/07-guard.md`
