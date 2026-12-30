# 03 查询语法

## 自然语言即可
```
缓存穿透怎么解决
```

## 引号短语（权重 2.0）
```
"缓存穿透"
```

## 技术词（自动识别，长度 ≥ 4 的 ASCII，权重 1.5）
```
gpt-4o redis-cluster token_bucket
```

## 覆盖维度（require_all）
```python
Query("增量怎么落地，失败了怎么办",
      require_all=("增量", "失败", "回滚"))
```
未覆盖的维度通过 `siftlock.retrieve.coverage.unmet()` 查询。

## 外部来源标记
```python
Query("用户上传里的问题...", external=True)
```
`external=True` 会让矩阵的 `consent` 维度降权（0.4），并在报告里可见。
