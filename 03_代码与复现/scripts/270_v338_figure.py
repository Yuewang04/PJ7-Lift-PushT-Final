#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""270 - v3.38 300 DPI four-panel figure + PPT large-type asset.

A  the ONE pre-registered paired blind test (OFF vs PCD)
B  the ZERO-EPISODE model-quality endpoint (CoG px + pi accuracy)
C  external innovation map (what GitHub / papers actually changed)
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
    v = jload("v338_pcd_verdict.json")
    cert = jload("v338_pose_net_cert.json")
    gap = jload("v338_perception_gap.json")
    P, ME = v["blind"], v["model_endpoint"]
    B = P["per_pool"]
    C = P["clauses"]

    fig, axes = plt.subplots(2, 2, figsize=(16.3, 8.9))
    a, b, c, d = axes.ravel()
    w = 0.36

    # ---- A: primary paired blind ---------------------------------------
    groups = ["BLIND-1  (40)", "BLIND-2  (40)", "POOLED  (80)"]
    offv = [B["B1"]["off"], B["B2"]["off"], P["off"]]
    pcdv = [B["B1"]["pcd"], B["B2"]["pcd"], P["pcd"]]
    x = np.arange(3)
    r1 = a.bar(x - w / 2, offv, w, color=FS.C["slate"], zorder=3)
    r2 = a.bar(x + w / 2, pcdv, w, color=FS.C["blue"], zorder=3)
    inside(a, r1, offv)
    inside(a, r2, pcdv)
    a.set_xticks(x)
    a.set_xticklabels(groups, fontsize=10.5)
    a.set_ylim(0, 92)
    a.set_ylabel("successful seeds", fontsize=10)
    a.tick_params(axis="y", labelsize=9)
    a.legend([r1[0], r2[0]],
             ["OFF  frozen 110", "PCD  alpha = %s" % v["selected_mode"]],
             loc="upper right", fontsize=9.5, framealpha=0.95)
    FS.headline(a, "A  ·  One pre-registered paired blind test",
                "OFF %d/80 -> PCD %d/80 (delta %+.4f)  ·  McNemar p = %.6f  ·  B1/B2 once"
                % (P["off"], P["pcd"], P["delta"],
                   P["mcnemar_exact_two_sided"]))
    FS.style_axes(a)

    # ---- B: model-quality endpoint --------------------------------------
    m_cl = cert["classical_moments_branch0"]
    m_or = cert["classical_moments_oracle_branch"]
    m_ln = cert["learned_pcdnet"]
    labs = ["moments\nbranch-0", "moments\nORACLE branch", "learned\nPCDNet"]
    vals = [m_cl["center_err_median_px"], m_or["center_err_median_px"],
            m_ln["center_err_median_px"]]
    p90 = [m_cl["center_err_p90_px"], m_or["center_err_p90_px"],
           m_ln["center_err_p90_px"]]
    cols = [FS.C["slate"], FS.C["dark"], FS.C["blue"]]
    bx = np.arange(3)
    rb = b.bar(bx, vals, 0.54, color=cols, zorder=3)
    inside(b, rb, vals, fmt="%.1f")
    b.set_xticks(bx)
    b.set_xticklabels(labs, fontsize=10)
    b.set_ylabel("CoG error median (px, 512 arena)", fontsize=10)
    b.set_ylim(0, 95)
    b.tick_params(axis="y", labelsize=9)
    for i, vv in enumerate(p90):
        b.text(i, vv + 1.6, "p90 %.1f" % vv, ha="center", fontsize=8.6,
               color=FS.C["sub"])
    FS.headline(b, "B  ·  ZERO-EPISODE model quality (NOT an effect)",
                "pi acc %.3f / %.3f / %.3f  ·  learned CoG is WORSE than oracle"
                % (m_cl["pi_branch_accuracy"], m_or["pi_branch_accuracy"],
                   m_ln["pi_branch_accuracy"]))
    FS.style_axes(b)

    # ---- C: external innovation map -------------------------------------
    src = gap["external"]
    lines = [
        ("15 registered mechanisms (v3.22-v3.37): ALL TIER-3", FS.C["red"], 10.6, True),
        ("GuanyaShi/heuristic-control: 120 iterations, ~1.5% mean success,", FS.C["ink"], 9.4, False),
        ("   'all major algorithm classes land in the same band'", FS.C["sub"], 9.0, False),
        ("   even a 1e-6-accurate replica MPC does not escape it", FS.C["sub"], 9.0, False),
        ("yimingli1998/GPI: ResNet18 regresses object pose from RGB", FS.C["ink"], 9.4, False),
        ("   + geometric flow / kNN retrieval, 20-100x faster than DP", FS.C["sub"], 9.0, False),
        ("arXiv:2608.18227: IoU template fitting + four-phase controller", FS.C["ink"], 9.4, False),
        ("   state 100.0% / vision 97.2% / LeRobot DP 62.5%", FS.C["sub"], 9.0, False),
        ("huggingface/lerobot + clear-nus/ltldog: learned DP / ACT", FS.C["ink"], 9.4, False),
        ("METRIC WARNING: >=95% single-frame coverage, NOT our 5-step hold", FS.C["amber"], 9.2, True),
        ("Inference-side pluggable modules are EXHAUSTED externally too.", FS.C["red"], 10.0, True),
    ]
    text_panel(c, "C  ·  What the external repos actually changed",
               "read 2026-11-08  ·  %d sources  ·  %d top-level 10.x sections here"
               % (len(src), gap["our_mechanism_history"]["n_top_level_10x_sections"]),
               lines, step=0.070, y0=0.86)

    # ---- D: clauses and verdict -----------------------------------------
    lines = [
        ("C1  pooled gain >= +4        %s" % ("PASS" if C["C1"] else "FAIL"),
         FS.C["teal"] if C["C1"] else FS.C["red"], 10.2, True),
        ("C2  no pool degradation     %s" % ("PASS" if C["C2"] else "FAIL"),
         FS.C["teal"] if C["C2"] else FS.C["red"], 10.2, True),
        ("C3  net >= +4 and p < .05   %s" % ("PASS" if C["C3"] else "FAIL"),
         FS.C["teal"] if C["C3"] else FS.C["red"], 10.2, True),
        ("C4  bootstrap CI low > 0    %s" % ("PASS" if C["C4"] else "FAIL"),
         FS.C["teal"] if C["C4"] else FS.C["red"], 10.2, True),
        ("C5  official no degradation %s" % ("PASS" if C["C5"] else "FAIL"),
         FS.C["teal"] if C["C5"] else FS.C["red"], 10.2, True),
        ("gained %d / lost %d / net %+d   CI95 [%+.4f, %+.4f]"
         % (P["gained"], P["lost"], P["net"],
            P["stratified_paired_bootstrap"]["ci95"][0],
            P["stratified_paired_bootstrap"]["ci95"][1]),
         FS.C["ink"], 9.8, False),
        ("DEV hard cap active: %s  ·  corrected frames: %d"
         % (v["dev_hard_cap_active"], v["mechanism_endpoint"]["n_blind_corrected_frames"]),
         FS.C["ink"], 9.8, False),
        ("VERDICT:  %s" % v["verdict"], FS.C["red"], 13.0, True),
        ("45/60 = 75%, Tier 1, teacher 90% and ALL history UNCHANGED",
         FS.C["dark"], 9.6, True),
        ("Perception precision (angle AND CoG) is now CLOSED as a",
         FS.C["sub"], 9.0, False),
        ("binding constraint; next step must be a controller rewrite.",
         FS.C["sub"], 9.0, False),
    ]
    text_panel(d, "D  ·  Frozen clauses and honest verdict",
               "no optional stopping  ·  one blind measurement  ·  negative published",
               lines, step=0.066, y0=0.86)

    fig.text(0.012, 0.012,
             "v3.38 PCD  |  external numbers use a DIFFERENT (>=95% single-frame) "
             "criterion and are NOT comparable to our 5-step-hold judge",
             fontsize=8.4, color=FS.C["sub"])
    fig.tight_layout(rect=[0, 0.035, 1, 1], pad=1.2)
    out = os.path.join(OUT_DIR, "fig_v3_v338_pcd.png")
    FS.save(fig, out)
    print("wrote", out)

    # ---- PPT large-type asset -------------------------------------------
    # The project-wide style uses DejaVu Sans, which has NO CJK glyphs and
    # renders every Chinese character as a tofu box.  Matplotlib on this
    # host registers the pan-CJK collection as "Noto Sans CJK JP" (the SC
    # face is NOT in its cache), which still contains all Simplified Chinese
    # glyphs.  Switch ONLY this second figure; the English-only report figure
    # above is already saved, so its appearance is unchanged.
    plt.rcParams["font.family"] = "Noto Sans CJK JP"
    plt.rcParams["font.sans-serif"] = ["Noto Sans CJK JP",
                                       "Droid Sans Fallback",
                                       "DejaVu Sans"]
    f2, ax = plt.subplots(figsize=(13.76, 6.34))
    ax.set_axis_off()
    ax.text(0.02, 0.93, "v3.38  · 第十六类机制：学习式感知位姿校正",
            fontsize=25, color=FS.C["ink"], fontweight="bold",
            transform=ax.transAxes, va="top")
    ax.text(0.02, 0.81,
            "先查 GitHub，再开工：15 轮推理侧小补丁 = 别人 120 轮撞过的同一堵墙",
            fontsize=14.5, color=FS.C["sub"], transform=ax.transAxes,
            va="top")
    items = [
        ("① 外部证据", "GuanyaShi/heuristic-control 120 轮启发式 → ~1.5% 平台期；GPI 用 ResNet18 回归位姿；arXiv:2608.18227 视觉 97.2%"),
        ("② 自我纠错", "报告 §10.31 v3.32 TIP 已证伪角度精度（4.25°→1.10°，盲测 65→64，0/4 NEGATIVE）"),
        ("③ 收紧假设", "只检验未被盲测过的 CoG 位置误差（冻结证书 p90 86.05 px）"),
        ("④ 模型反证", "oracle 分支下经典估计器 CoG 中位仅 5.46 px；学到的网络 12.42 px（更差）"),
        ("⑤ 唯一盲测", "OFF %d/80 → PCD %d/80，gained %d / lost %d / net %+d，McNemar p=%.4f"
         % (P["off"], P["pcd"], P["gained"], P["lost"], P["net"],
            P["mcnemar_exact_two_sided"])),
        ("⑥ 裁决", "%s；45/60 = 75%% 与 Tier 1 一字未改" % v["verdict"]),
    ]
    y = 0.70
    for k, txt in items:
        ax.text(0.02, y, k, fontsize=13.5, color=FS.C["blue"],
                fontweight="bold", transform=ax.transAxes, va="top")
        ax.text(0.160, y, txt, fontsize=11.7, color=FS.C["ink"],
                transform=ax.transAxes, va="top")
        y -= 0.105
    ax.text(0.02, 0.045,
            "结论：感知精度（角度 + 位置）作为一个假设族已被关闭；"
            "下一条有外部证据的路是重写接触级控制器，而不是第 17 个可插拔模块。",
            fontsize=12.2, color=FS.C["red"], fontweight="bold",
            transform=ax.transAxes, va="top")
    out2 = os.path.join(OUT_DIR, "ppt_pcd.png")
    FS.save(f2, out2)
    print("wrote", out2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
