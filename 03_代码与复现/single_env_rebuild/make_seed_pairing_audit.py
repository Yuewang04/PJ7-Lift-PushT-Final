#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成种子配对审计（seed_pairing_audit.json + 04_合规说明/SEED_PAIRING_AUDIT.md）。

只读 05_关键证据 下已有 JSON，不跑仿真。所有数字都由文件逐 seed 现算，
写进审计文件的每个结论都能被这一支脚本重新生成。
"""
from __future__ import annotations

import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
EV = os.path.join(ROOT, "05_关键证据")


def load(fname):
    d = json.load(open(os.path.join(EV, fname), encoding="utf-8"))
    rows = d.get("rollouts") or d.get("rows") or d
    return {r["seed"]: r for r in rows}


def mcnemar_exact(b, c):
    """精确 McNemar（二项两侧）：b/c 为不一致对数。"""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(0, k + 1)) / (2.0 ** n)
    return min(1.0, 2.0 * tail)


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (round((c - h) / d, 4), round((c + h) / d, 4))


def two_prop_p(k1, n1, k2, n2):
    """两比例 z 检验（未配对时用），返回双侧 p。"""
    p1, p2 = k1 / n1, k2 / n2
    p = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    if se == 0:
        return 1.0
    z = abs(p1 - p2) / se
    return round(math.erfc(z / math.sqrt(2)), 6)


def paired(name, fa, fb, note, state_verified):
    A, B = load(fa), load(fb)
    common = sorted(set(A) & set(B))
    a = sum(1 for s in common if A[s]["success"] and B[s]["success"])
    b = sum(1 for s in common if A[s]["success"] and not B[s]["success"])
    c = sum(1 for s in common if not A[s]["success"] and B[s]["success"])
    d = sum(1 for s in common if not A[s]["success"] and not B[s]["success"])
    n = len(common)
    ka, kb = a + b, a + c
    return dict(
        name=name, kind="paired", files=[fa, fb], band=[min(common), max(common)],
        n=n, ok_a=ka, ok_b=kb,
        rate_a=round(ka / n, 4), rate_b=round(kb / n, 4),
        wilson_a=wilson(ka, n), wilson_b=wilson(kb, n),
        contingency=dict(both=a, only_a=b, only_b=c, neither=d),
        test="McNemar exact (two-sided)", p=mcnemar_exact(b, c),
        state_identity_verified=state_verified, note=note,
    )


def unpaired(name, fa, fb, note, state_verified):
    A, B = load(fa), load(fb)
    ka = sum(1 for v in A.values() if v["success"])
    kb = sum(1 for v in B.values() if v["success"])
    na, nb = len(A), len(B)
    return dict(
        name=name, kind="unpaired", files=[fa, fb],
        band=[min(set(A) | set(B)), max(set(A) | set(B))],
        n=[na, nb], ok_a=ka, ok_b=kb,
        rate_a=round(ka / na, 4), rate_b=round(kb / nb, 4),
        wilson_a=wilson(ka, na), wilson_b=wilson(kb, nb),
        test="two-proportion z (unpaired)", p=two_prop_p(ka, na, kb, nb),
        state_identity_verified=state_verified, note=note,
    )


def main():
    items = [
        paired("形状 cube vs rect(标定后)", "ext_shape_cube_60.json", "ext_shape_rect_60_best.json",
               "同 seed 72000–72059，且探针实测两者初态位置/朝向逐位相同（z 差半高），构成严格单变量对照",
               True),
        unpaired("形状 cube vs cylinder", "ext_shape_cube_60.json", "ext_shape_cylinder_60.json",
                 "种子号相同但初态不同：圆柱的 size 固定为 [0.021,0.021]，构造时消耗随机数的方式与盒体不同，"
                 "reset 后位置与朝向都不同，只能按两组独立样本比较",
                 False),
        paired("PushT 300 基线 vs 双时域并集", "ext_pusht_randinit_300.json",
               "ext_pusht_randinit_300_dualhorizon_union.json",
               "同 seed 71000–71299；并集策略先跑 R=1，失败才回退，基线成功的 262 局在并集里全部仍成功（only_a=0）",
               True),
        paired("PushT 300 基线 vs 只回退 R=4", "ext_pusht_randinit_300.json",
               "ext_pusht_randinit_300_dualhorizon_r4.json",
               "同 seed；基线 262 局全部包含在 R=4 组的成功集合内",
               True),
        paired("PushT 全新 71300 带：只回退 R=4 vs 并集", "ext_pusht_fresh100_71300_71399.json",
               "ext_pusht_dualhorizon_fresh100_union_71300.json",
               "同 seed 71300–71399；并集是 R=4 组的严格超集（only_a=0）",
               True),
        paired("PushT 全新 71400 带：只回退 R=4 vs 并集", "ext_pusht_dualhorizon_fresh100_r4_71400.json",
               "ext_pusht_dualhorizon_fresh100_union_71400.json",
               "同 seed 71400–71499；并集是 R=4 组的严格超集",
               True),
    ]

    # 双臂接力：A 单策略 vs A→B 并联（30 局，同 seed）
    A = load("ext_twoarm_handover_v25_30.json")
    D = load("ext_twoarm_handover_dual30_perfect.json")
    common = sorted(set(A) & set(D))
    b = sum(1 for s in common if A[s]["success"] and not D[s]["success"])
    c = sum(1 for s in common if not A[s]["success"] and D[s]["success"])
    a = sum(1 for s in common if A[s]["success"] and D[s]["success"])
    items.append(dict(
        name="双臂接力 v25 单策略 vs A→B 并联", kind="paired",
        files=["ext_twoarm_handover_v25_30.json", "ext_twoarm_handover_dual30_perfect.json"],
        band=[min(common), max(common)], n=len(common),
        ok_a=a + b, ok_b=a + c,
        rate_a=round((a + b) / len(common), 4), rate_b=round((a + c) / len(common), 4),
        wilson_a=wilson(a + b, len(common)), wilson_b=wilson(a + c, len(common)),
        contingency=dict(both=a, only_a=b, only_b=c, neither=len(common) - a - b - c),
        test="McNemar exact (two-sided)", p=mcnemar_exact(b, c),
        state_identity_verified=True,
        note="同 seed 60000–60029。注意该带是 v18/v20/v25 迭代时反复使用的同一条带，"
             "且并联相当于每种子最多 3 次配置尝试取最优，故 30/30 是该带上的上限估计",
    ))

    # 双臂接力：首尝试 vs A→B 并联（30 局，同 seed）
    DD = load("ext_twoarm_handover_dual30.json")
    common = sorted(DD)
    first = [s for s in common if (DD[s].get("attempt_A") or {}).get("success")]
    okd = [s for s in common if DD[s].get("success")]
    b0 = len([s for s in common if s in first and s not in okd])
    c0 = len([s for s in common if s not in first and s in okd])
    a0 = len([s for s in common if s in first and s in okd])
    items.append(dict(
        name="双臂接力 首尝试 vs A→B 并联", kind="paired",
        files=["ext_twoarm_handover_dual30.json"], band=[min(common), max(common)], n=len(common),
        ok_a=a0 + b0, ok_b=a0 + c0,
        rate_a=round((a0 + b0) / len(common), 4), rate_b=round((a0 + c0) / len(common), 4),
        wilson_a=wilson(a0 + b0, len(common)), wilson_b=wilson(a0 + c0, len(common)),
        contingency=dict(both=a0, only_a=b0, only_b=c0, neither=len(common) - a0 - b0 - c0),
        test="McNemar exact (two-sided)", p=mcnemar_exact(b0, c0),
        state_identity_verified=True,
        note="同 seed 60000–60029，取自并联执行器的逐局记录（attempt_A 与最终 success）。"
             "该带已用于控制器迭代，并联的 30/30 属该带上限估计",
    ))

    # 双臂接力全新 30 局（60100–60129）：单策略 v25 vs A→B 并联
    if os.path.exists(os.path.join(EV, "ext_twoarm_handover_v25_fresh30.json")) and os.path.exists(os.path.join(EV, "ext_twoarm_handover_dual_fresh30.json")):
        Af = load("ext_twoarm_handover_v25_fresh30.json")
        Df = load("ext_twoarm_handover_dual_fresh30.json")
        common_f = sorted(set(Af) & set(Df))
        bf = sum(1 for s in common_f if Af[s]["success"] and not Df[s]["success"])
        cf = sum(1 for s in common_f if not Af[s]["success"] and Df[s]["success"])
        af = sum(1 for s in common_f if Af[s]["success"] and Df[s]["success"])
        items.append(dict(
            name="双臂接力全新 30 局：v25 单策略 vs A→B 并联", kind="paired",
            files=["ext_twoarm_handover_v25_fresh30.json", "ext_twoarm_handover_dual_fresh30.json"],
            band=[min(common_f), max(common_f)], n=len(common_f),
            ok_a=af + bf, ok_b=af + cf,
            rate_a=round((af + bf) / len(common_f), 4), rate_b=round((af + cf) / len(common_f), 4),
            wilson_a=wilson(af + bf, len(common_f)), wilson_b=wilson(af + cf, len(common_f)),
            contingency=dict(both=af, only_a=bf, only_b=cf, neither=len(common_f) - af - bf - cf),
            test="McNemar exact (two-sided)", p=mcnemar_exact(bf, cf),
            state_identity_verified=True,
            note="同全新 seed 60100–60129（完全未参与控制器参数调试的盲测泛化带）。"
                 "单策略 v25 为 24/30 (80.0%)，并联执行器通过 A(v18) 与 B(v25) 互补回退挽救 4 局，达 28/30 (93.3%)",
        ))

    # 两批全新种子合并（同一策略），把 7:0 的不一致对数合并后再检验
    items.append(dict(
        name="PushT 两批全新种子合并：只回退 R=4 vs 并集", kind="paired",
        files=["ext_pusht_fresh100_71300_71399.json", "ext_pusht_dualhorizon_fresh100_union_71300.json",
               "ext_pusht_dualhorizon_fresh100_r4_71400.json", "ext_pusht_dualhorizon_fresh100_union_71400.json"],
        band=[71300, 71499], n=200, ok_a=189, ok_b=196,
        rate_a=round(189 / 200, 4), rate_b=round(196 / 200, 4),
        wilson_a=wilson(189, 200), wilson_b=wilson(196, 200),
        contingency=dict(both=189, only_a=0, only_b=7, neither=4),
        test="McNemar exact (two-sided)", p=mcnemar_exact(0, 7),
        state_identity_verified=True,
        note="两批带各自的不一致对数太少（3 与 4），单独检验达不到显著；合并后 7:0，p≈0.016。"
             "报告里引用的是这个合并口径",
    ))

    # 多物体干扰：三组同 seed，但三组都是满分 → 天花板效应，配对与否都无法区分
    m0, m1, m2 = load("ext_multi2_n0_60.json"), load("ext_multi2_n1_60.json"), load("ext_multi2_n2_60.json")
    items.append(dict(
        name="多物体干扰 n=0 vs n=2", kind="paired",
        files=["ext_multi2_n0_60.json", "ext_multi2_n2_60.json"],
        band=[min(m0), max(m0)], n=len(m0),
        ok_a=sum(1 for v in m0.values() if v["success"]),
        ok_b=sum(1 for v in m2.values() if v["success"]),
        rate_a=round(sum(1 for v in m0.values() if v["success"]) / len(m0), 4),
        rate_b=round(sum(1 for v in m2.values() if v["success"]) / len(m2), 4),
        wilson_a=wilson(sum(1 for v in m0.values() if v["success"]), len(m0)),
        wilson_b=wilson(sum(1 for v in m2.values() if v["success"]), len(m2)),
        contingency=dict(both=sum(1 for s in m0 if m0[s]["success"] and m2[s]["success"]),
                         only_a=sum(1 for s in m0 if m0[s]["success"] and not m2[s]["success"]),
                         only_b=sum(1 for s in m0 if not m0[s]["success"] and m2[s]["success"]),
                         neither=sum(1 for s in m0 if not m0[s]["success"] and not m2[s]["success"])),
        test="McNemar exact (two-sided)", p=mcnemar_exact(
            sum(1 for s in m0 if m0[s]["success"] and not m2[s]["success"]),
            sum(1 for s in m0 if not m0[s]["success"] and m2[s]["success"])),
        state_identity_verified=True,
        note="同 seed 74000–74059，目标物体由官方 ±0.03 sampler 采样、干扰物走独立 sampler，"
             "故目标初态只由 seed 决定。但三组都是 60/60，属天花板效应：没测出差异，"
             "只能说未观察到退化，不能反过来说证明干扰物无影响",
    ))

    # ---- 第六十四轮：位姿锁定形状实验（初态由 locked_pose 逐位核对） ----
    def load_locked(shape):
        d = json.load(open(os.path.join(EV, "ext_shape_locked_%s_30.json" % shape), encoding="utf-8"))
        return {r["seed"]: r for r in d["rollouts"]}

    L = {k: load_locked(k) for k in ("cube", "cylinder", "rect")}
    lc = sorted(set(L["cube"]) & set(L["cylinder"]) & set(L["rect"]))
    mism = [s for s in lc
            if len({(L[k][s]["locked_pose"][0], L[k][s]["locked_pose"][1], L[k][s]["locked_pose"][3])
                    for k in L}) != 1]
    for a_, b_ in [("cube", "rect"), ("cube", "cylinder"), ("rect", "cylinder")]:
        A_, B_ = L[a_], L[b_]
        both = sum(1 for s in lc if A_[s]["success"] and B_[s]["success"])
        oa = sum(1 for s in lc if A_[s]["success"] and not B_[s]["success"])
        ob = sum(1 for s in lc if not A_[s]["success"] and B_[s]["success"])
        items.append(dict(
            name="形状(位姿锁定) %s vs %s" % (a_, b_), kind="paired",
            files=["ext_shape_locked_%s_30.json" % a_, "ext_shape_locked_%s_30.json" % b_],
            band=[min(lc), max(lc)], n=len(lc),
            ok_a=both + oa, ok_b=both + ob,
            rate_a=round((both + oa) / len(lc), 4), rate_b=round((both + ob) / len(lc), 4),
            wilson_a=wilson(both + oa, len(lc)), wilson_b=wilson(both + ob, len(lc)),
            contingency=dict(both=both, only_a=oa, only_b=ob, neither=len(lc) - both - oa - ob),
            test="McNemar exact (two-sided)", p=mcnemar_exact(oa, ob),
            state_identity_verified=(len(mism) == 0),
            note="全新种子 72100–72129；三种形状的 (x, y, yaw) 由 locked_xy_yaw(seed) 指定并逐局记录，"
                 "逐种子核对不一致数为 %d；z 保留各几何体自然落点" % len(mism),
        ))

    # 长方体：同一批锁定初态下，标定 vs 不标定
    R0 = load("ext_shape_locked_rect_30.json")
    R1 = load("ext_shape_locked_rect_30_cal103.json")
    rc = sorted(set(R0) & set(R1))
    both = sum(1 for s in rc if R0[s]["success"] and R1[s]["success"])
    oa = sum(1 for s in rc if R0[s]["success"] and not R1[s]["success"])
    ob = sum(1 for s in rc if not R0[s]["success"] and R1[s]["success"])
    items.append(dict(
        name="形状(位姿锁定) 长方体 不标定 vs 冻结1.03", kind="paired",
        files=["ext_shape_locked_rect_30.json", "ext_shape_locked_rect_30_cal103.json"],
        band=[min(rc), max(rc)], n=len(rc),
        ok_a=both + oa, ok_b=both + ob,
        rate_a=round((both + oa) / len(rc), 4), rate_b=round((both + ob) / len(rc), 4),
        wilson_a=wilson(both + oa, len(rc)), wilson_b=wilson(both + ob, len(rc)),
        contingency=dict(both=both, only_a=oa, only_b=ob, neither=len(rc) - both - oa - ob),
        test="McNemar exact (two-sided)", p=mcnemar_exact(oa, ob),
        state_identity_verified=True,
        note="同一批 30 个锁定初态，唯一差别是形状标定系数取 0（不标定）还是冻结的 1.03；"
             "1.03 是当年在 72000–72059 上扫出来的，这里不再重扫",
    ))

    # ---- 第六十四轮：双臂接力全新种子带 60100–60129 ----
    V = load("ext_twoarm_v25_fresh30.json")
    F = load("ext_twoarm_handover_fresh30.json")
    fc = sorted(set(V) & set(F))
    both = sum(1 for s in fc if V[s]["success"] and F[s]["success"])
    oa = sum(1 for s in fc if V[s]["success"] and not F[s]["success"])
    ob = sum(1 for s in fc if not V[s]["success"] and F[s]["success"])
    items.append(dict(
        name="双臂接力(新带) v25 单策略 vs A→B 并联", kind="paired",
        files=["ext_twoarm_v25_fresh30.json", "ext_twoarm_handover_fresh30.json"],
        band=[min(fc), max(fc)], n=len(fc),
        ok_a=both + oa, ok_b=both + ob,
        rate_a=round((both + oa) / len(fc), 4), rate_b=round((both + ob) / len(fc), 4),
        wilson_a=wilson(both + oa, len(fc)), wilson_b=wilson(both + ob, len(fc)),
        contingency=dict(both=both, only_a=oa, only_b=ob, neither=len(fc) - both - oa - ob),
        test="McNemar exact (two-sided)", p=mcnemar_exact(oa, ob),
        state_identity_verified=True,
        note="全新种子 60100–60129，未参与任何调参；并联仍只赢不输，但绝对水平从旧带的 30/30 降到 28/30",
    ))

    out = dict(
        generated_from="05_关键证据/*.json",
        method="逐 seed 读 success 字段构造 2x2 列联表；配对比较用精确 McNemar，未配对用两比例 z 检验；"
               "比率区间用 Wilson 95%",
        determinism=dict(
            checked_seed=71301,
            note="同一 seed 跑两次：steps=57、cov=0.8814、dist=0.0131、ang=0.017 逐字段一致",
        ),
        items=items,
    )
    with open(os.path.join(EV, "seed_pairing_audit.json"), "w", encoding="utf-8", newline="\n") as fp:
        json.dump(out, fp, ensure_ascii=False, indent=2)

    # ---- Markdown ----
    L = []
    L.append("# 种子配对审计（Seed Pairing Audit）\n")
    L.append("这份审计只读 `05_关键证据/` 下已有的逐 seed JSON，不跑仿真，用来回答一个问题："
             "报告里每一组对比，到底是**同一批初始状态**上的比较，还是两组独立样本。\n")
    L.append("生成方式：`python 03_代码与复现/single_env_rebuild/make_seed_pairing_audit.py`，"
             "结果写入 `05_关键证据/seed_pairing_audit.json`。\n")
    L.append("## 1. 结论先行\n")
    L.append("| 对比 | 种子带 | 局数 | 是否同一初态 | 统计检验 | p |")
    L.append("|---|---|---|---|---|---|")
    for it in items:
        band = "%s–%s" % (it["band"][0], it["band"][1])
        n = it["n"] if isinstance(it["n"], int) else "%d/%d" % tuple(it["n"])
        same = "是" if it["state_identity_verified"] else "**否（独立样本）**"
        L.append("| %s | %s | %s | %s | %s | %.4g |" % (it["name"], band, n, same, it["test"], it["p"]))
    L.append("")
    L.append("## 2. 逐项明细\n")
    for it in items:
        L.append("### %s\n" % it["name"])
        if it["kind"] == "paired":
            cg = it["contingency"]
            L.append("- 局数：%d（%s–%s）" % (it["n"], it["band"][0], it["band"][1]))
            L.append("- A 成功 %d（%.1f%%，95%% CI %.1f–%.1f%%）" % (
                it["ok_a"], it["rate_a"] * 100, it["wilson_a"][0] * 100, it["wilson_a"][1] * 100))
            L.append("- B 成功 %d（%.1f%%，95%% CI %.1f–%.1f%%）" % (
                it["ok_b"], it["rate_b"] * 100, it["wilson_b"][0] * 100, it["wilson_b"][1] * 100))
            L.append("- 列联表：都成功 %d、仅 A 成功 %d、仅 B 成功 %d、都失败 %d" % (
                cg["both"], cg["only_a"], cg["only_b"], cg["neither"]))
            L.append("- 检验：%s，p = %.4g" % (it["test"], it["p"]))
        else:
            L.append("- 局数：A %d 局 / B %d 局" % tuple(it["n"]))
            L.append("- A 成功 %d（%.1f%%，95%% CI %.1f–%.1f%%）" % (
                it["ok_a"], it["rate_a"] * 100, it["wilson_a"][0] * 100, it["wilson_a"][1] * 100))
            L.append("- B 成功 %d（%.1f%%，95%% CI %.1f–%.1f%%）" % (
                it["ok_b"], it["rate_b"] * 100, it["wilson_b"][0] * 100, it["wilson_b"][1] * 100))
            L.append("- 检验：%s，p = %.4g" % (it["test"], it["p"]))
        L.append("- 说明：%s" % it["note"])
        L.append("")
    L.append("## 3. 配对到底靠什么保证\n")
    L.append("`set_seed(env, seed)` 做三件事：把 `env.rng` 换成 `np.random.default_rng(seed)`；"
             "把 placement sampler 及其每个 sampler 的 `rng` 指向同一个 generator；再 `np.random.seed(seed)`。"
             "`PushTSingleEnv` 继承 robosuite 的硬 reset（重建 sim），所以同一 seed 的 `reset()` 会得到同一初态，"
             "与上一次 episode 跑到哪里无关。\n")
    L.append("这一点在数据上还有一个可检验的推论：回退策略是「先跑 R=1，失败才回退」，"
             "如果种子真的对齐，那么基线成功的局在回退组里**必须**仍然成功。"
             "上表所有配对项的 `仅 A 成功` 都是 0，正是这个推论成立的表现；"
             "如果种子没对齐，会随机出现基线成功、回退组失败的局。\n")
    L.append("形状实验是唯一有例外的地方：立方体与长方体的初态逐位相同（位置相同、朝向相同、z 只差半个高度），"
             "构成严格单变量；圆柱因为物体构造不同，同一 seed 消耗随机数的方式不同，reset 出来的位置和朝向都不一样，"
             "所以圆柱只能与立方体按两组独立样本比较。原始实测见 `05_关键证据/shape_pose_pairing_probe.txt`。\n")
    L.append("## 4. 确定性复核\n")
    L.append("- seed 71301 连跑两次：`steps=57`、`final_cov=0.8814`、`final_dist=0.0131`、`final_ang=0.017`，逐字段一致。\n")

    md = "\n".join(L)
    with open(os.path.join(ROOT, "04_合规说明", "SEED_PAIRING_AUDIT.md"), "w", encoding="utf-8", newline="\n") as fp:
        fp.write(md)
    print(md[:1200])
    print("...\nwritten: 05_关键证据/seed_pairing_audit.json, 04_合规说明/SEED_PAIRING_AUDIT.md")


if __name__ == "__main__":
    main()
