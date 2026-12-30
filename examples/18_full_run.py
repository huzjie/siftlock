#!/usr/bin/env python3
"""18 全流程一次跑通：建索引 → 查询 → 裁决 → 报告 → 账本校验。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from siftlock.index.builder import build_from_directory
    from siftlock.runtime.gateway import Gateway, IndexView
    from siftlock.runtime.simulate import build_scenarios, run_simulation
    from siftlock.contract.models import Query

    built = build_from_directory(os.path.join(ROOT, "data", "docs"))
    gw = Gateway(IndexView.from_built(built))
    results = run_simulation(gw, build_scenarios())
    for sc, res in results:
        print("%-4s %-30s %s" % (sc.sid, sc.note[:30],
                                 "PASS" if res["ok"] else "MISMATCH"))
    assert all(r["ok"] for _s, r in results)

    r = gw.run(Query("缓存穿透怎么解决", top_k=3, max_tokens=400))
    print("verdict=%s used=%d/%d" % (r.verdict, r.assembly.used_tokens,
                                     r.assembly.budget))
    print("ledger:", gw.ledger.verify()["ok"], len(gw.ledger.entries))
    assert gw.ledger.verify()["ok"]
    print("OK")


if __name__ == "__main__":
    main()
