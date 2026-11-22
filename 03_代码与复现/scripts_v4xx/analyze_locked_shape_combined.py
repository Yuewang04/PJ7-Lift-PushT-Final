#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""位姿锁定形状实验的合并分析（可跨多条种子带）。

用法：
    python analyze_locked_shape_combined.py
默认读取：
    ext_shape_locked_{cube,cylinder,rect}_30.json        （72100–72129，不标定）
    ext_shape_locked_rect_30_cal103.json                 （72100–72129，长方体标定）
    ext_shape_locked2_{cube,cylinder,rect}_60.json       （72200–72259，不标定）
    ext_shape_locked2_rect_60_cal103.json                （72200–72259，长方体标定）
把同名的两份按 seed 合并后统一算列联表与精确 McNemar，并核对每个 seed 的
(x, y, yaw) 在四种条件下是否逐位一致。
"""
from __future__ import annotations

import glob
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
EV = os.path.join(os.path.dirname(os.path.dirname(HERE)), "05_关键证据")

COND = {
    "cube": ["ext_shape_locked_cube_30.json", "ext_shape_locked2_cube_60.json"],
    "cylinder": ["ext_shape_locked_cylinder_30.json", "ext_shape_locked2_cylinder_60.json"],
    "rect": ["ext_shape_locked_rect_30.json", "ext_shape_locked2_rect_60.json"],
    "rect_cal": ["ext_shape_locked_rect_30_cal103.json", "ext_shape_locked2_rect_60_cal103.json"],
}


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


def load_all(files):
    out = {}
    for f in files:
        p = os.path.join(EV, f)
        if not os.path.exists(p):
            continue
        d = json.load(open(p, encoding="utf-8"))
        for r in d["rollouts"]:
            out[r["seed"]] = r
    return out


def main():
    data = {k: load_all(v) for k, v in COND.items()}
    for k, v in data.items():
        print("%-9s %d 局" % (k, len(v)))
    common = sorted(set.intersection(*[set(v) for v in data.values()]))
    print("共同种子:", len(common), common[0], "-", common[-1])

    # 位姿一致性：四种条件的 (x, y, yaw) 必须完全相同
    mism = [s for s in common
            if len({(data[k][s]["locked_pose"][0], data[k][s]["locked_pose"][1],
                    data[k][s]["locked_pose"][3]) for k in data}) != 1]
    print("pose mismatch:", len(mism))
    assert not mism, "位姿不一致，不能合并"

    print("\n条件成功率：")
    res = {}
    for k in data:
        ok = sum(1 for s in common if data[k][s]["success"])
        res[k] = ok
        print("  %-9s %3d/%d (%.1f%%) CI=%s" % (k, ok, len(common),
                                                100 * ok / len(common), wilson(ok, len(common))))

    pairs = [("rect", "rect_cal"), ("cube", "rect"), ("cube", "rect_cal"),
             ("cylinder", "rect_cal"), ("cube", "cylinder")]
    print("\n配对检验：")
    comps = []
    for a, b in pairs:
        A, B = data[a], data[b]
        both = sum(1 for s in common if A[s]["success"] and B[s]["success"])
        oa = sum(1 for s in common if A[s]["success"] and not B[s]["success"])
        ob = sum(1 for s in common if not A[s]["success"] and B[s]["success"])
        p = mcnemar(oa, ob)
        print("  %-9s vs %-9s both=%3d onlyA=%2d onlyB=%2d p=%.4g" % (a, b, both, oa, ob, p))
        comps.append(dict(a=a, b=b, both=both, only_a=oa, only_b=ob,
                          neither=len(common) - both - oa - ob, p=round(p, 6)))

    total = len(common)
    out = dict(n_seeds=total, band=[common[0], common[-1]], pose_lock_verified=True,
               success={k: dict(ok=v, n=total, rate=round(v / total, 4), wilson=wilson(v, total))
                        for k, v in res.items()},
               comparisons=comps,
               pooled=dict(uncalibrated_ok=res["cube"] + res["cylinder"] + res["rect"],
                           calibrated_ok=res["cube"] + res["cylinder"] + res["rect_cal"],
                           n=3 * total))
    with open(os.path.join(EV, "ext_shape_locked_analysis_combined.json"), "w",
              encoding="utf-8", newline="\n") as fp:
        json.dump(out, fp, ensure_ascii=False, indent=2)
    print("\n合计：不标定 %d/%d、标定后 %d/%d" % (
        out["pooled"]["uncalibrated_ok"], out["pooled"]["n"],
        out["pooled"]["calibrated_ok"], out["pooled"]["n"]))
    print("saved ext_shape_locked_analysis_combined.json")


if __name__ == "__main__":
    main()
