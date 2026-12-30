# ADR-0002 分层单向依赖

## 背景
检索系统最怕「下层偷偷 import 上层」—— 出现循环、测不了、改一处崩一片。

## 决策
七层单向：

```
contract(0) → sift/index/guard(1) → retrieve/matrix/bench(2)
→ runtime/render/report(3) → config/httpapi/sdk/ops(4) → cli(5)
```

`tools/check_layers.py` 用 AST 解析相对导入的目标层号，逆流即 FAIL。
`evals` 是旁路层（99），生产层不得 import；只有 `cli.py`（入口的 doctor
子命令）例外，写在 `BYPASS_ALLOWED`。

## 后果
- 改 `sift/chunker.py` 不可能影响 `matrix`（它只依赖 contract）。
- 单测可以只 import 契约层，2 秒跑完。
- 代价：某些「顺手」的跨层调用要走参数注入（如 `IndexView` 放在 runtime）。
