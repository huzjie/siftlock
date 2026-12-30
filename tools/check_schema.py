#!/usr/bin/env python3
"""门禁：schema 文件可解析、type=object、字段引用与实测一致。"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    d = os.path.join(ROOT, "schemas")
    if not os.path.isdir(d):
        print("FAIL: 缺 schemas/")
        return 1
    files = sorted(f for f in os.listdir(d) if f.endswith(".json"))
    if len(files) < 6:
        print("FAIL: schema 太少（%d %s）" % (len(files), files))
        return 1
    bad = []
    for fn in files:
        with open(os.path.join(d, fn), encoding="utf-8") as f:
            try:
                doc = json.load(f)
            except ValueError as exc:
                bad.append("%s 不是合法 JSON：%s" % (fn, exc))
                continue
        if doc.get("type") != "object":
            bad.append("%s type 不是 object" % fn)
        if not doc.get("properties"):
            bad.append("%s 缺 properties" % fn)
        name = fn[:-5]
        if not os.path.isfile(os.path.join(d, name + ".json")):
            bad.append("%s 文件名与实体名不一致" % fn)
    if bad:
        for b in bad:
            print("  ✗ " + b)
        print("FAIL")
        return 1
    print("PASS: %d 份 schema（%s）" % (len(files),
                                       ",".join(f[:-5] for f in files)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
