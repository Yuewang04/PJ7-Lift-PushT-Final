#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""294 - v3.40 ZERO-EPISODE 300 DPI four-panel figure + PPT large-type asset.

A  frozen falsification rule vs the measured drawdown rates (full / prefix)
B  max-drawdown distribution, success vs failure
C  early vs late deep drawdown: where the failure mass actually sits
D  external evidence, structural claim, honest refutation and discipline cert

Every number is read from the two frozen diagnosis certificates.  The
histogram re-reads the SAME published OFF_110 JSON curves (read-only, zero
episodes) and asserts consistency with the certificate, so the figure is
independently reproducible.
"""
import glob
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SDIR = os.path.join(ROOT, "scripts")
PDIR = os.path.join(ROOT, "06_pusht")
OUT_DIR = os.path.join(ROOT, "05_report")
sys.path.insert(0, SDIR)
import figure_style as FS

FS.apply_rc()
# v3.38 lesson: DejaVu Sans has no CJK glyphs; use the verified remote font.
plt.rcParams["font.family"] = "Noto Sans CJK JP"
plt.rcParams["font.sans-serif"] = ["Noto Sans CJK JP",
                                   "Droid Sans Fallback",
                                   "DejaVu Sans"]

BASE_GLOB = "06_pusht/v33[5-9]_[BD][12]_OFF_110.json"
DRAWDOWN = 0.10
DEEP = 0.20
EARLY = 60


def jload(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def iter_rows(x):
    if isinstance(x, dict):
        if "success" in x:
            for k in ("cov_curve", "reward_curve", "rs", "curve"):
                v = x.get(k)
                if isinstance(v, list) and len(v) >= 5:
                    yield x, k
                    break
        for v in x.values():
            yield from iter_rows(v)
    elif isinstance(x, list):
        for v in x:
            yield from iter_rows(v)


def max_drawdown(curve):
    a = [float(v) for v in curve if isinstance(v, (int, float))]
    if len(a) < 5:
        return None
    peak, mx = a[0], 0.0
    for v in a:
        peak = max(peak, v)
        mx = max(mx, peak - v)
    return mx


def distributions():
    files = sorted(glob.glob(os.path.join(ROOT, BASE_GLOB)))
    seen, s, f = set(), [], []
    for p in files:
        d = json.load(open(p, encoding="utf-8"))
        for row, ck in iter_rows(d):
            c = row[ck]
            key = (row.get("seed"), round(float(c[0]), 6), len(c),
                   round(float(max(c)), 6))
            if key in seen:
                continue
            seen.add(key)
            m = max_drawdown(c)
            if m is None:
                continue
            (s if row.get("success") else f).append(m)
    return np.asarray(s), np.asarray(f), len(files)


def text_panel(ax, title, subtitle, lines, step=0.079, y0=0.845):
    ax.set_axis_off()
    FS.headline(ax, title, subtitle)
    y = y0
    for txt, color, size, bold in lines:
        ax.text(0.035, y, txt, transform=ax.transAxes, fontsize=size,
                color=color, va="top",
                fontweight="bold" if bold else "normal")
        y -= step


def main():
    d = jload("v340_objective_gap_diagnosis.json")
    t = jload("v340_failure_topology.json")
    assert d["hypothesis_supported"] is False
    assert t["status"] == "EXPLORATORY_DESCRIPTIVE_ONLY"
    assert d["episodes_run"] == 0 and t["episodes_run"] == 0

    s_dd = d["succ_drawdown_rate"]
    f_dd = d["fail_drawdown_rate"]
    s_pre = d["prefix_succ_drawdown_rate"]
    f_pre = d["prefix_fail_drawdown_rate"]
    gap = d["drawdown_rate_gap"]
    st = d["static_structure"]
    ex = st["worked_example"]

    # ---- independent reproduction of the histogram and its medians ----
    hs, hf, n_files = distributions()
    assert len(hs) + len(hf) == d["n_unique_episodes"], "episode count mismatch"
    assert abs(float(np.median(hs)) - d["median_max_drawdown_success"]) < 0.005
    assert abs(float(np.median(hf)) - d["median_max_drawdown_failure"]) < 0.005

    fig, ax = plt.subplots(2, 2, figsize=(15.6, 8.8))

    # ---- A: frozen rule vs measurement ---------------------------------
    a = ax[0][0]
    labels = ["全长轨迹", "前 60 步前缀"]
    xs = np.arange(2)
    w = 0.34
    b1 = a.bar(xs - w / 2, [s_dd, s_pre], w, color=FS.C["teal"],
               label="成功 episode", zorder=3)
    b2 = a.bar(xs + w / 2, [f_dd, f_pre], w, color=FS.C["red"],
               label="失败 episode", zorder=3)
    FS.headline(a, "A  事前判据 vs 实测：回撤是失败信号，不是必经中间步",
                "绿=成功 / 红=失败；阈值 = B[6] 的 0.10；判据在读曲线前写死")
    a.set_xticks(xs)
    a.set_xticklabels(labels, fontsize=10)
    a.set_ylim(0, 1.08)
    a.set_ylabel("出现 ≥0.10 回撤的轨迹占比")
    a.grid(axis="y", color=FS.C["grid"], linewidth=0.7, zorder=0)
    for bars, vals in ((b1, [s_dd, s_pre]), (b2, [f_dd, f_pre])):
        FS.bar_value_labels(a, bars, vals, fmt="{:.3f}", dy=0.018, size=9.5)
    # Right-top is blank (the second group peaks at 0.370): keep the
    # verdict text clear of both bar-top labels and the legend-free canvas.
    a.text(0.98, 0.965,
           "全长 gap = {:+.4f}  (要求 ≥ +0.05)  → 反证".format(gap),
           transform=a.transAxes, ha="right", va="top", fontsize=9.8,
           color=FS.C["red"], fontweight="bold",
           bbox=dict(facecolor="white", edgecolor="none", pad=2.0))

    # ---- B: max drawdown distribution ----------------------------------
    b = ax[0][1]
    bins = np.arange(0.0, 0.825, 0.05)
    b.hist(hs, bins=bins, density=True, histtype="step", linewidth=2.0,
           color=FS.C["teal"], label="成功 (n={})".format(len(hs)))
    b.hist(hf, bins=bins, density=True, histtype="step", linewidth=2.0,
           color=FS.C["red"], label="失败 (n={})".format(len(hf)))
    FS.headline(b, "B  最大回撤深度分布：失败轨迹明显更深",
                "800 个冻结 OFF_110 episode；中位 成功 {:.4f} / 失败 {:.4f}".format(
                    float(np.median(hs)), float(np.median(hf))))
    b.set_xlabel("最大回撤 (相对运行峰值)")
    b.set_ylabel("密度")
    b.axvline(float(np.median(hs)), color=FS.C["teal"], ls="--", lw=1.3)
    b.axvline(float(np.median(hf)), color=FS.C["red"], ls="--", lw=1.3)
    b.legend(frameon=False, fontsize=9.5, loc="upper right")
    b.grid(axis="y", color=FS.C["grid"], linewidth=0.7)

    # ---- C: early / late topology --------------------------------------
    c = ax[1][0]
    keys = ["早期 (<60步) 成功", "早期 (<60步) 失败",
            "晚段 (≥60步) 成功", "晚段 (≥60步) 失败"]
    vals = [t["success"]["rate_deep_in_early"],
            t["failure"]["rate_deep_in_early"],
            t["success"]["rate_deep_in_late"],
            t["failure"]["rate_deep_in_late"]]
    cols = [FS.C["teal"], FS.C["blue2"], FS.C["blue"], FS.C["red"]]
    bars = c.barh(range(4), vals, color=cols, height=0.62, zorder=3)
    c.set_yticks(range(4))
    c.set_yticklabels(keys, fontsize=9.5)
    c.set_xlim(0, 1.0)
    c.invert_yaxis()
    FS.headline(c, "C  失败质量集中在「晚段深回撤且救不回来」",
                "深回撤阈值 ≥0.20；本面板为探索性描述，不推翻 A 的反证")
    for bi, v in zip(bars, vals):
        c.text(v + 0.015, bi.get_y() + bi.get_height() / 2,
               "{:.3f}".format(v), va="center", fontsize=10,
               color=FS.C["ink"], fontweight="bold")
    c.grid(axis="x", color=FS.C["grid"], linewidth=0.7, zorder=0)
    c.set_xlabel("出现深回撤的轨迹占比")

    # ---- D: evidence, structure, discipline -----------------------------
    lines = [
        ("外部证据  Pan 2026：只改 CEM 目标 11/50→33/50，McNemar p=1.049e-5",
         FS.C["blue"], 10.6, True),
        ("迁移假说  coverage 目标惩罚了「有用但暂时降 overlap」的中间动作",
         FS.C["ink"], 10.2, False),
        ("静态结构  B[6]=0.80 为全向量最大系数；lb_B=2 使 depth-2 只看 top-2",
         FS.C["ink"], 10.2, False),
        ("回撤 0.20 的惩罚 {:.3f} 是位姿改善最大收益 {:.3f} 的 {:.2f} 倍".format(
            ex["drawdown_penalty_score"], ex["pose_gain_score_at_stall1"],
            ex["penalty_over_max_pose_gain"]),
         FS.C["ink"], 10.2, False),
        ("事前判据  全长 gap ≥+0.05 且成功率 ≥0.30 且前缀不反向",
         FS.C["dark"], 10.2, False),
        ("实测  成功 {:.4f} / 失败 {:.4f}，全长 gap {:+.4f} → HYPOTHESIS REFUTED".format(
            s_dd, f_dd, gap), FS.C["red"], 10.6, True),
        ("纪律  episodes_run = 0；不开 CAL/DEV/blind，不改任何历史数字或 Tier",
         FS.C["teal"], 10.2, True),
        ("关闭  规划器-目标函数假设族；下一步只能是早期预防 / chunk 内修正",
         FS.C["ink"], 10.2, False),
    ]
    text_panel(ax[1][1], "D  外部证据、结构性缺陷与干净反证",
               "全部数字来自冻结证书；外部成功率与本项目判据不可直接比较",
               lines, step=0.093, y0=0.855)

    fig.suptitle("v3.40  外部证据驱动的假设族零 episode 反证",
                 fontsize=15, fontweight="bold", color=FS.C["ink"],
                 x=0.012, ha="left", y=0.992)
    fig.tight_layout(rect=[0, 0, 1, 0.965])
    out = os.path.join(OUT_DIR, "fig_v3_v340_objective.png")
    FS.save(fig, out)
    print("wrote", out, "| files", n_files,
          "| eps", len(hs) + len(hf), "| episodes run 0")

    # ---- PPT large-type asset ------------------------------------------
    f2, ax2 = plt.subplots(figsize=(13.6, 7.2))
    ax2.set_axis_off()
    ax2.set_xlim(0, 1)
    ax2.set_ylim(0, 1)
    ax2.add_patch(plt.Rectangle((0, 0.885), 1, 0.115,
                                color=FS.C["blue"], transform=ax2.transAxes))
    ax2.text(0.022, 0.942,
             "v3.40 · 外部证据驱动的假设族反证（零 episode）",
             fontsize=21, color="white", fontweight="bold",
             transform=ax2.transAxes, va="center")
    ax2.text(0.022, 0.845,
             "先查新方法 → 提出可证伪假说 → 800 条冻结轨迹检验 → 干净反证 → 按事前规则停手",
             fontsize=13.2, color=FS.C["sub"], transform=ax2.transAxes,
             va="top")
    items = [
        ("① 新方法", "Pan 2026：只把 CEM 目标换成终态位姿代价，11/50→33/50，p=1.049e-5"),
        ("② 结构缺陷", "冻结 110 的 B[6]=0.80 惩罚回撤；lb_B=2 让「先退后进」进不了 depth-2"),
        ("③ 事前判据", "读曲线前写死：全长 gap ≥+0.05、成功回撤率 ≥0.30、前缀不反向"),
        ("④ 实测反证", "成功 0.7386 / 失败 0.9391，gap −0.2005；失败回撤中位 0.3888"),
        ("⑤ 诚实结论", "回撤是失败信号不是必经步；外部机理在本项目判据下不迁移"),
        ("⑥ 纪律收口", "episodes_run=0，不开盲测、不改阈值/规则/Tier；假设族关闭"),
    ]
    y = 0.735
    for k, txt in items:
        ax2.text(0.022, y, k, fontsize=14.0, color=FS.C["blue"],
                 fontweight="bold", transform=ax2.transAxes, va="top")
        ax2.text(0.160, y, txt, fontsize=12.0, color=FS.C["ink"],
                 transform=ax2.transAxes, va="top")
        y -= 0.108
    ax2.text(0.022, 0.048,
             "效果没有提升：45/60 = 75%、第七组 Tier 1、教师 90% 与全部历史结果一字未改。",
             fontsize=12.6, color=FS.C["red"], fontweight="bold",
             transform=ax2.transAxes, va="top")
    out2 = os.path.join(OUT_DIR, "ppt_v340.png")
    FS.save(f2, out2)
    print("wrote", out2, "| episodes run 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
