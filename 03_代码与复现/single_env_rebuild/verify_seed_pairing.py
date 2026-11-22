#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""种子配对的可执行校验（CI 用）。

做三件事：
  1. 静态检查：每个评测脚本在 reset 之前确实调用了 set_seed（否则同一 seed 复现不了初态）；
  2. 数据检查：配对的两份证据文件，种子集合必须完全相等；
  3. 一致性检查：回退类对比里「基线成功、回退组失败」的局数必须为 0
     —— 种子对齐时这个数必然是 0，不对齐会随机冒出来。

任一项不通过就以非零码退出。
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EV = os.path.join(ROOT, "05_关键证据")

FAILS = []


def check(name, cond, detail=""):
    print(("[PASS] " if cond else "[FAIL] ") + name + ((" | " + detail) if detail else ""))
    if not cond:
        FAILS.append(name)


def load(fname):
    d = json.load(open(os.path.join(EV, fname), encoding="utf-8"))
    rows = d.get("rollouts") or d.get("rows") or d
    return {r["seed"]: r for r in rows}


def _episode_body(src):
    """截出「每局评测」的那个函数体：优先 run_episode，其次 rollout。"""
    for marker in ("def run_episode", "def rollout"):
        i = src.find(marker)
        if i == -1:
            continue
        nxt = len(src)
        for m in ("\ndef ", "\nclass "):
            j = src.find(m, i + len(marker))
            if j != -1:
                nxt = min(nxt, j)
        return src[i:nxt]
    return ""


def static_set_seed_check():
    scripts = [
        "03_代码与复现/single_env_rebuild/03_eval_pusht_dualhorizon.py",
        "03_代码与复现/scripts_v4xx/ext_eval_lift_multi.py",
    ]
    for rel in scripts:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            check("static: %s 存在" % rel, False, "文件缺失")
            continue
        body = _episode_body(open(path, encoding="utf-8").read())
        seed_at = body.find("set_seed(")
        reset_at = body.find(".reset()")
        ordered = seed_at != -1 and reset_at != -1 and seed_at < reset_at
        check("static: %s 每局 reset 前先 set_seed" % os.path.basename(rel), ordered,
              "set_seed@%d reset@%d" % (seed_at, reset_at))


def seed_set_equal(name, fa, fb):
    A, B = load(fa), load(fb)
    check("%s 种子集合相同" % name, set(A) == set(B),
          "A=%d B=%d 交集=%d" % (len(A), len(B), len(set(A) & set(B))))


def containment(name, fa, fb):
    """fa 为基线（无回退），fb 为加了回退的策略。基线成功而回退失败应为 0。"""
    A, B = load(fa), load(fb)
    common = sorted(set(A) & set(B))
    bad = [s for s in common if A[s]["success"] and not B[s]["success"]]
    check("%s 无「基线成功但回退失败」" % name, len(bad) == 0,
          "n=%d 违规=%d %s" % (len(common), len(bad), bad[:5]))


def main():
    print("=" * 62)
    print("Seed pairing verification")
    print("=" * 62)

    static_set_seed_check()

    seed_set_equal("PushT 300", "ext_pusht_randinit_300.json",
                   "ext_pusht_randinit_300_dualhorizon_union.json")
    seed_set_equal("PushT 71300 带", "ext_pusht_fresh100_71300_71399.json",
                   "ext_pusht_dualhorizon_fresh100_union_71300.json")
    seed_set_equal("PushT 71400 带", "ext_pusht_dualhorizon_fresh100_r4_71400.json",
                   "ext_pusht_dualhorizon_fresh100_union_71400.json")
    seed_set_equal("形状三构型", "ext_shape_cube_60.json", "ext_shape_rect_60_best.json")
    seed_set_equal("形状 cube/cylinder", "ext_shape_cube_60.json", "ext_shape_cylinder_60.json")
    seed_set_equal("双臂接力全新 30 局", "ext_twoarm_handover_v25_fresh30.json",
                   "ext_twoarm_handover_dual_fresh30.json")

    containment("PushT 300", "ext_pusht_randinit_300.json",
                "ext_pusht_randinit_300_dualhorizon_union.json")
    containment("PushT 71300 带", "ext_pusht_fresh100_71300_71399.json",
                "ext_pusht_dualhorizon_fresh100_union_71300.json")
    containment("PushT 71400 带", "ext_pusht_dualhorizon_fresh100_r4_71400.json",
                "ext_pusht_dualhorizon_fresh100_union_71400.json")

    # 多物体干扰：三组必须同 seed；三组都是满分时这一项属于天花板效应，只能说明未观察到退化
    m0, m1, m2 = (load("ext_multi2_n0_60.json"), load("ext_multi2_n1_60.json"),
                  load("ext_multi2_n2_60.json"))
    same = set(m0) == set(m1) == set(m2)
    check("多物体 0/1/2 组种子集合相同", same,
          "n=%d/%d/%d" % (len(m0), len(m1), len(m2)))
    rates = [sum(1 for v in m.values() if v["success"]) / len(m) for m in (m0, m1, m2)]
    ceiling = all(abs(r - 1.0) < 1e-9 for r in rates)
    print("[INFO] 多物体成功率 0/1/2 = %.1f%% / %.1f%% / %.1f%%%s" % (
        rates[0] * 100, rates[1] * 100, rates[2] * 100,
        "（三组均满分，属天花板效应，只能说明未观察到退化）" if ceiling else ""))

    # 第六十四轮：位姿锁定的形状实验，三形状 locked_pose 的 (x, y, yaw) 必须逐位一致
    lk = {}
    for sh in ("cube", "cylinder", "rect"):
        lk[sh] = load("ext_shape_locked_%s_30.json" % sh)
    seeds = sorted(set(lk["cube"]) & set(lk["cylinder"]) & set(lk["rect"]))
    mism = [s for s in seeds
            if len({(lk[k][s]["locked_pose"][0], lk[k][s]["locked_pose"][1], lk[k][s]["locked_pose"][3])
                    for k in lk}) != 1]
    check("位姿锁定实验 三形状 (x,y,yaw) 逐位一致", len(mism) == 0,
          "n=%d 不一致=%d" % (len(seeds), len(mism)))

    # 第六十四轮：双臂全新种子带
    seed_set_equal("双臂新带 60100–60129", "ext_twoarm_v25_fresh30.json",
                   "ext_twoarm_handover_fresh30.json")

    print("-" * 62)
    if FAILS:
        print("FAILED: %d 项" % len(FAILS))
        return 1
    print("All seed-pairing checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
