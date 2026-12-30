# 配方 02 加一个权重 profile

## 步骤
1. 复制 `configs/profiles/standard.json` 为 `configs/profiles/my-team.json`；
2. 改 `name` 为 `"my-team"`（必须与文件名一致）；
3. 改 `weights`（七维：rel / auth / fresh / cov / len / risk / consent）；
4. 跑门禁：

```bash
python tools/check_profiles.py
```

## 校验
```bash
python -m siftlock sift "查询" --profile my-team --index data/index.json
```

## 注意
- 权重和不用等于 1（引擎会归一化），但必须 > 0；
- `mmr_lambda` 在 0-1 之间；
- `block_on_poison=false` 只在明确要宽松策略时用（见 `permissive`）。
