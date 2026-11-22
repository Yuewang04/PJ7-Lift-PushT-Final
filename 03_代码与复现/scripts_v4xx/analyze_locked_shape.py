#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分析位姿锁定形状实验：先证明三形状初态相同，再做配对检验。"""
import json
import math
import os
import sys

EV = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "05_关键证据")


def mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2.0 * sum(math.comb(n, i) for i in range(k + 1)) / (2.0 ** n))


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (round((c - h) / d, 4), round((c + h) / d, 4))


def load(shape):
    p = os.path.join(EV, "ext_shape_locked_%s_30.json" % shape)
    d = json.load(open(p, encoding="utf-8"))
    return {r["seed"]: r for r in d["rollouts"]}


def main():
    shapes = ["cube", "cylinder", "rect"]
    data = {s: load(s) for s in shapes}
    common = sorted(set.intersection(*[set(d) for d in data.values()]))
    print("common seeds:", len(common))

    # 1. 初态一致性：x/y/yaw 必须逐位相同（z 按几何体各自保留）
    bad = []
    for seed in common:
        poses = [data[s][seed]["locked_pose"] for s in shapes]
        xy_yaw = [(p[0], p[1], p[3]) for p in poses]
        if len(set(xy_yaw)) != 1:
            bad.append((seed, xy_yaw))
    print("pose mismatch:", len(bad))
    for x in bad[:3]:
        print("  ", x)
    assert not bad, "位姿没锁住，不能做配对检验"

    # 2. 成功率与配对检验
    out = {"n_seeds": len(common), "pose_lock_verified": True, "comparisons": []}
    for i, s in enumerate(shapes):
        k = sum(1 for seed in common if data[s][seed]["success"])
        print("%-9s %d/%d (%.1f%%) CI=%s" % (s, k, len(common), 100 * k / len(common), wilson(k, len(common))))
    for a, b in [("cube", "rect"), ("cube", "cylinder"), ("rect", "cylinder")]:
        A, B = data[a], data[b]
        both = sum(1 for s in common if A[s]["success"] and B[s]["success"])
        only_a = sum(1 for s in common if A[s]["success"] and not B[s]["success"])
        only_b = sum(1 for s in common if not A[s]["success"] and B[s]["success"])
        neither = len(common) - both - only_a - only_b
        p = mcnemar(only_a, only_b)
        print("%-9s vs %-9s both=%d onlyA=%d onlyB=%d neither=%d p=%.4g" % (
            a, b, both, only_a, only_b, neither, p))
        out["comparisons"].append(dict(a=a, b=b, both=both, only_a=only_a,
                                       only_b=only_b, neither=neither, p=round(p, 6)))

    with open(os.path.join(EV, "ext_shape_locked_analysis.json"), "w", encoding="utf-8", newline="\n") as fp:
        json.dump(out, fp, ensure_ascii=False, indent=2)
    print("saved ext_shape_locked_analysis.json")


if __name__ == "__main__":
    sys.exit(main())
