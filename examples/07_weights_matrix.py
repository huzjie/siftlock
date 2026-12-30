#!/usr/bin/env python3
"""07 七维权重矩阵：各 profile 的权重和解释。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from siftlock.matrix.weights import PROFILES, explain, weights_for
    for name in PROFILES:
        w = weights_for(name)
        top = max(w.items(), key=lambda kv: kv[1])
        print("%-16s sum=%.4f 主维度=%s(%.2f)" % (
            name, sum(w.values()), top[0], top[1]))
    atoms = {"rel": 0.9, "auth": 1.0, "cov": 1.0, "fresh": 0.5, "len": 1.0,
             "risk": 1.0, "consent": 1.0}
    for row in explain(atoms):
        print("  %-8s val=%.2f w=%.2f contrib=%.4f" % (
            row["dim"], row["value"], row["weight"], row["contribution"]))


if __name__ == "__main__":
    main()
