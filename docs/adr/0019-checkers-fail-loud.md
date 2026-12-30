# ADR-0019 检查器沉默失效比没有更糟

## 背景
门禁如果「什么都没扫到就通过」，就是假绿：它不但没保护，还让人以为有保护。

## 决策
- `check_layers`：扫描到 0 条 import → FAIL；
- `check_deps`：扫描到 0 个文件 → FAIL；
- `check_profiles`：预设目录为空 → FAIL；
- `doctor`：注册表零组 → ok=False；
- `check_claims`：`claims.json` 缺失 → FAIL。

## 后果
- 检查器必须「能对自己说不」；
- 代价：门禁脚本本身要写几条自检分支（已内置）。
