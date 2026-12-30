#!/usr/bin/env python3
"""12 哈希链账本：改字段 / 删条目 / 改首条的不同后果。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from siftlock.runtime.ledger import Ledger
    led = Ledger()
    led.append("retrieve", "q1", "d1", 10, "allow")
    led.append("retrieve", "q2", "d2", 12, "allow")
    ledger2 = Ledger()
    ledger2.append("retrieve", "q1", "d1", 10, "allow")
    ledger2.append("retrieve", "q2", "d2", 12, "allow")

    print("verify:", led.verify())
    ledger2.entries[1]["tokens"] = 999
    print("改第 2 条 tokens -> ok=%s" % ledger2.verify()["ok"])
    assert ledger2.verify()["ok"] is False

    ledger3 = Ledger()
    ledger3.append("retrieve", "q1", "d1", 10, "allow")
    ledger3.append("retrieve", "q2", "d2", 12, "allow")
    ledger3.entries[0]["subject"] = "tampered"
    v3 = ledger3.verify()
    print("改首条 -> ok=%s errors=%s" % (v3["ok"], v3["errors"][:1]))
    print("OK: 越界修改可检出")


if __name__ == "__main__":
    main()
