#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""287 - v3.39 CVR 300 DPI four-panel figure + PPT large-type asset.

A  the ONE pre-registered paired blind test (OFF vs CVR)
B  Stage-1 DEV dose arms and the frozen selection rule
C  why this is a DIFFERENT mechanism class (decision evidence, not action)
D  frozen C1-C5 clauses, DEV hard cap and the honest verdict
"""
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


def jload(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def inside(ax, bars, values, fmt="%d", size=10.5):
    for b, v in zip(bars, values):
        ax.text(b.get_x() + b.get_width() / 2, max(float(v) * 0.46, 1.6),
                fmt % v, ha="center", va="center", fontsize=size,
                color="white", fontweight="bold", zorder=7)


def text_panel(ax, title, subtitle, lines, step=0.077, y0=0.845):
    ax.set_axis_off()
    FS.headline(ax, title, subtitle)
    y = y0
    for txt, color, size, bold in lines:
        ax.text(0.035, y, txt, transform=ax.transAxes, fontsize=size,
                color=color, va="top",
                fontweight="bold" if bold else "normal")
        y -= step


def main():
    v = jload("v339_cvr_verdict.json")
    sel = jload("v339_dev_selection.json")
    P = v["blind"]
    per = P["per_pool"]
    C = P["clauses"]

    fig, ax = plt.subplots(2, 2, figsize=(15.6, 8.8))

    # ---- A: blind -------------------------------------------------------
    a = ax[0][0]
    groups = ["BLIND-1 (40)", "BLIND-2 (40)", "POOLED (80)"]
    offv = [per["B1"]["off"], per["B2"]["off"], P["off"]]
    cvrv = [per["B1"]["cvr"], per["B2"]["cvr"], P["cvr"]]
    x = np.arange(3)
    w = 0.36
    r1 = a.bar(x - w / 2, offv, w, color=FS.C["slate"], zorder=3)
    r2 = a.bar(x + w / 2, cvrv, w, color=FS.C["blue"], zorder=3)
    inside(a, r1, offv)
    inside(a, r2, cvrv)
    a.set_ylim(0, 88)
    a.set_xticks(x)
    a.set_xticklabels(groups, fontsize=10.5)
    a.set_ylabel("successful seeds", fontsize=10)
    a.legend([r1[0], r2[0]], ["OFF frozen 110", "CVR %s" % v["selected_arm"]],
             loc="upper right", fontsize=9.5, framealpha=0.95)
    FS.headline(a, "A  ·  One pre-registered paired blind test",
                "OFF %d/80 -> CVR %d/80 (%.2f pp)  ·  McNemar p = %.6f  ·  B1/B2 once"
                % (P["off"], P["cvr"], 100 * P["delta"],
                   P["mcnemar_exact_two_sided"]))
    FS.style_axes(a)

    # ---- B: DEV dose arms ------------------------------------------------
    b = ax[0][1]
    labs = ["%s\n(t>=%d)" % (r["arm"], r["t_late"]) for r in sel["arms"]]
    nets = [r["net"] for r in sel["arms"]]
    cols = [FS.C["blue"] if r["arm"] == v["selected_arm"]
            else FS.C["slate"] for r in sel["arms"]]
    rb = b.bar(np.arange(3), nets, 0.52, color=cols, zorder=3)
    for rect, n in zip(rb, nets):
        b.text(rect.get_x() + rect.get_width() / 2,
               n + (0.6 if n >= 0 else -1.2), "%+d" % n,
               ha="center", fontsize=11, fontweight="bold",
               color=FS.C["ink"])
    b.axhline(0, color=FS.C["dark"], lw=1.1, zorder=4)
    b.set_xticks(np.arange(3))
    b.set_xticklabels(labs, fontsize=9.6)
    b.set_ylabel("pooled DEV net (gained - lost)", fontsize=10)
    b.set_ylim(min(nets + [-2]) - 4, max(nets + [2]) + 4)
    FS.headline(b, "B  ·  Stage-1 DEV: late-gate dose (zero episode)",
                "ONLY t_late varies  ·  chosen by the frozen argmax-net rule"
                "  ·  no_nondegrading_arm = %s" % sel["no_nondegrading_arm"])
    FS.style_axes(b)

    # ---- C: mechanism orthogonality -------------------------------------
    lines = [
        ("16 registered mechanisms (v3.22-v3.38): ALL TIER-3",
         FS.C["red"], 10.6, True),
        ("They changed candidates / scoring / perception /",
         FS.C["ink"], 9.4, False),
        ("planning fidelity / stroke scale / memory / phase / pose.",
         FS.C["ink"], 9.4, False),
        ("v3.37 RPR first changed the PHASE, fired 52 times:",
         FS.C["dark"], 9.6, True),
        ("10 gained (8 real reachability) but 13 lost (-0.277 max_cov).",
         FS.C["ink"], 9.2, False),
        ("Report 10.36.9 wrote the next hypothesis BEFORE this block:",
         FS.C["dark"], 9.6, True),
        ("'gate to the LATE stage, fire ONLY on trajectories judged",
         FS.C["sub"], 9.0, False),
        ("unable to self-recover' -- a NEW pre-registered block.",
         FS.C["sub"], 9.0, False),
        ("CVR changes the DECISION EVIDENCE, not the action:",
         FS.C["blue"], 10.2, True),
        ("historical 55-step plateau -> planner's OWN exact-replica",
         FS.C["ink"], 9.4, False),
        ("counterfactual pred_peak; no extra rollout, no privileged state.",
         FS.C["ink"], 9.4, False),
    ]
    text_panel(ax[1][0], "C  ·  What is genuinely new here",
               "one load-bearing variable isolated  ·  action reused from RPR_LOW",
               lines, step=0.070, y0=0.855)

    # ---- D: clauses + verdict -------------------------------------------
    lines = [
        ("C1  pooled gain >= +4                 %s" % ("PASS" if C["C1"] else "FAIL"),
         FS.C["blue"] if C["C1"] else FS.C["red"], 10.0, True),
        ("C2  no degradation in either pool      %s" % ("PASS" if C["C2"] else "FAIL"),
         FS.C["blue"] if C["C2"] else FS.C["red"], 10.0, True),
        ("C3  net >= +4 and p < .05              %s" % ("PASS" if C["C3"] else "FAIL"),
         FS.C["blue"] if C["C3"] else FS.C["red"], 10.0, True),
        ("C4  bootstrap CI lower > 0             %s" % ("PASS" if C["C4"] else "FAIL"),
         FS.C["blue"] if C["C4"] else FS.C["red"], 10.0, True),
        ("C5  official_success non-degrading    %s" % ("PASS" if C["C5"] else "FAIL"),
         FS.C["blue"] if C["C5"] else FS.C["red"], 10.0, True),
        ("gained %d / lost %d / net %+d  ·  CI [%+.4f, %+.4f]"
         % (P["gained"], P["lost"], P["net"],
            P["stratified_paired_bootstrap"]["ci95"][0],
            P["stratified_paired_bootstrap"]["ci95"][1]),
         FS.C["sub"], 9.2, False),
        ("DEV hard cap active: %s  ·  blind recoveries: %d"
         % (v["dev_hard_cap_active"],
            v["mechanism_endpoint"]["n_blind_recoveries"]),
         FS.C["sub"], 9.2, False),
        ("VERDICT:  %s" % v["verdict"], FS.C["red"], 13.0, True),
        ("45/60 = 75%, Tier 1, teacher 90% and ALL history UNCHANGED",
         FS.C["dark"], 9.6, True),
        ("CAL concern (single short-horizon pred_peak may still",
         FS.C["sub"], 9.0, False),
        ("misjudge self-recovery) disclosed WITHOUT any rule change.",
         FS.C["sub"], 9.0, False),
    ]
    text_panel(ax[1][1], "D  ·  Frozen clauses and honest verdict",
               "no optional stopping  ·  one blind measurement  ·  negative published",
               lines, step=0.066, y0=0.86)

    fig.text(0.012, 0.012,
             "v3.39 CVR  |  external numbers use a DIFFERENT (>=95% single-frame) "
             "criterion and are NOT comparable to our 5-step-hold judge",
             fontsize=8.4, color=FS.C["sub"])
    fig.tight_layout(rect=[0, 0.035, 1, 1], pad=1.2)
    out = os.path.join(OUT_DIR, "fig_v3_v339_cvr.png")
    FS.save(fig, out)
    print("wrote", out)

    # ---- PPT large-type asset -------------------------------------------
    plt.rcParams["font.family"] = "Noto Sans CJK JP"
    plt.rcParams["font.sans-serif"] = ["Noto Sans CJK JP",
                                       "Droid Sans Fallback",
                                       "DejaVu Sans"]
    f2, ax2 = plt.subplots(figsize=(13.76, 6.34))
    ax2.set_axis_off()
    ax2.text(0.02, 0.93, "v3.39  · 第十七类机制：反事实否决式晚段恢复",
             fontsize=25, color=FS.C["ink"], fontweight="bold",
             transform=ax2.transAxes, va="top")
    ax2.text(0.02, 0.81,
             "不做第 17 个补丁：只改「要不要干预」的决策依据，动作沿用上轮最不有害的一档",
             fontsize=14.0, color=FS.C["sub"], transform=ax2.transAxes,
             va="top")
    items = [
        ("① 前轮教训", "v3.37 RPR 真实触发 52 次，救回 10 个却打散 13 个正在上升的轨迹"),
        ("② 事前假说", "报告 §10.36.9 在本块存在之前已写下：只救晚段、不会自恢复的轨迹"),
        ("③ 承重变量", "决策证据从「过去 55 步没涨」换成规划器自己的反事实预测峰值"),
        ("④ 零开销", "pred_peak 由冻结 phi_of() 现成给出；无额外仿真、无特权状态、无训练"),
        ("⑤ 唯一盲测", "OFF %d/80 → CVR %d/80，gained %d / lost %d / net %+d，McNemar p=%.4f"
         % (P["off"], P["cvr"], P["gained"], P["lost"], P["net"],
            P["mcnemar_exact_two_sided"])),
        ("⑥ 裁决", "%s；45/60 = 75%% 与 Tier 1 一字未改" % v["verdict"]),
    ]
    y = 0.70
    for k, txt in items:
        ax2.text(0.02, y, k, fontsize=13.5, color=FS.C["blue"],
                 fontweight="bold", transform=ax2.transAxes, va="top")
        ax2.text(0.160, y, txt, fontsize=11.7, color=FS.C["ink"],
                 transform=ax2.transAxes, va="top")
        y -= 0.105
    ax2.text(0.02, 0.045,
             "结论：按事前写死的假说做完全前瞻检验，负面结果如实发布；"
             "选做主结论仍是第七组 Tier 1 达标。",
             fontsize=12.2, color=FS.C["red"], fontweight="bold",
             transform=ax2.transAxes, va="top")
    out2 = os.path.join(OUT_DIR, "ppt_cvr.png")
    FS.save(f2, out2)
    print("wrote", out2)
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
