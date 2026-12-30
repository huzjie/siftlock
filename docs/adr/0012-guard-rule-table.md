# ADR-0012 规则表是数据，检测器只识别不拍板

## 背景
安全规则散在 if 分支里：改一条规则要动全部代码；漏一个条件就静默失效。

## 决策
`guard/rules.py` 19 条规则，每条是 `(id, family, severity, verdict, desc, regex)`。
检测器按 family 分五族：injection / poison / citation / query / text。
引擎 `_decide()` 把 Finding 按规则表映射四值（severity 4/3→deny、2→ask、
1→allow，并与规则自声明的 verdict 取更严者）。

## 后果
- 加规则 = 加一行数据，不动检测器和引擎；
- 加检测器 = 加一个类，不动规则表；
- `engine.py` 所有检测器都必须跑（不因命中 deny 提前退出）——
  否则「为什么是 ask 不是 deny」无法解释。
- 检测器抛异常 → Wrap 成 `GuardError` → 语义上是 error，不是 deny。
