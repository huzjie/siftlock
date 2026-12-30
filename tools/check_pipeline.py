#!/usr/bin/env python3
"""门禁：管线冒烟（建索引 → 6 场景 → 账本完整）。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from siftlock.index.builder import build_from_directory
    from siftlock.runtime.gateway import Gateway, IndexView
    from siftlock.runtime.simulate import build_scenarios, run_simulation
    built = build_from_directory(os.path.join(ROOT, "data", "docs"))
    gw = Gateway(IndexView.from_built(built))
    results = run_simulation(gw, build_scenarios())
    bad = 0
    for sc, res in results:
        if not res["ok"]:
            bad += 1
            print("  ✗ %s 期望 %s 实得 %s" % (sc.sid, sc.expect_verdict,
                                              res["verdict"]))
    if bad:
        print("FAIL")
        return 1
    led = gw.ledger.verify()
    if not led["ok"]:
        print("FAIL: 账本校验失败 %s" % led["errors"])
        return 1
    print("PASS: 管线冒烟（%d 场景，账本 %d 条）" % (len(results),
                                                   led["entries"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
