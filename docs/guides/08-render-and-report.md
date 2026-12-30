# 08 渲染与报告

## 四种格式
```bash
python -m siftlock render "查询" --format text|md|json|html
```

## 引文格式
`[doc_id#chunk_id Lstart-Lend]`

## 证据块
```python
from siftlock.render.evidence import render_evidence_block, render_evidence_list
from siftlock.render.citation import format_citation, parse_citation
```

## HTML 安全
`report/render.py` 的 `render_html` 所有字段都 `html.escape`（防 XSS：
报告会渲染用户查询与文档文本）。

## 报告字段
- verdict：四值
- used_tokens / budget
- evidence：每条带 chunk_id / text / start / end / tier / verdict
- dropped：被丢掉的证据（必须可见）
- reasons：决策原因
