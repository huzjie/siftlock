# 02 文档与切块

## 支持格式
- `.md` / `.markdown`：按 `## ` 标题切（语义边界）
- `.txt` / `.log`：无标题 → 按句切
- `.html` / `.htm`：去标签 → 按标题/段落切

## 切块规则
1. 先按 Markdown 标题边界（`## `）切；
2. 超长小节（> 900 字符）按句末标点二次切；
3. `chunk_id = doc_id/标题归一化`，重复标题加 `-1/-2` 后缀。

## 为什么不用固定长度
固定长度会把标题和正文切散 → 标题词命不中正文（见 ADR-0005）。

## 你可以改什么
- `MAX_CHUNK_CHARS`（`sift/chunker.py`）默认 900；
- 文档没有 Markdown 标题时，自动退化为按句切。

## 检查你的切块
```bash
python -m siftlock index --docs data/docs --out /tmp/i.json
python -c "import json;d=json.load(open('/tmp/i.json'));print(len(d['chunks']));print(d['chunks'][0]['heading'])"
```
