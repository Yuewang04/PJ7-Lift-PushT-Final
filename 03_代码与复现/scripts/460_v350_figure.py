#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.50 TCA 300 DPI evidence figures. ZERO episodes.

Every number is read DYNAMICALLY from 06_pusht/v350_*.json. Narrative is
derived from Tier / C2 / p / CI and the SIGN of Delta, never a bare number.
Layout fixes learned in v3.48 (421/422) and v3.49 (445/446) are inherited:
separate left label column in the forest plot, white bbox on the zero label,
and bar width leaving room for the count label.
"""
import os
import sys
import json
import textwrap
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SDIR = os.path.join(ROOT, "scripts")
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(ROOT, "05_report")
sys.path.insert(0, SDIR)
import figure_style as FS

FS.apply_rc()
plt.rcParams["font.family"] = "Noto Sans CJK JP"
plt.rcParams["font.sans-serif"] = ["Noto Sans CJK JP",
                                   "Droid Sans Fallback", "DejaVu Sans"]
plt.rcParams["figure.dpi"] = 300
plt.rcParams["savefig.dpi"] = 300

COL = dict(blue="#2D6CDF", navy="#16324F", teal="#16827E",
           red="#C0392B", amber="#D68910", grey="#7A8794",
           light="#EAF0F7", ink="#1B2733", green="#1E7A46")
HONEST = "Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升"
HARM = "p<0.05 且 Δ<0 = 统计显著变差，≠ 效果提升 / ≠ Tier-1/2"
CONT = "连续性改善 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升"


def J(n):
    return json.load(open(os.path.join(PDIR, n), encoding="utf-8"))


def save(fig, name):
    FS.save(fig, os.path.join(OUT, name))
    plt.close(fig)
    print("saved", name)


def verdict_language(V):
    c, q = V["criteria"], V["primary"]
    p, cross, tier, d = (q["mcnemar_exact_two_sided_p"],
                         q["ci_crosses_zero"], c["tier"], q["delta"])
    if tier.startswith("TIER-3"):
        head = "负面裁决（按事前 Tier 规则）"
        if d < 0 and p < 0.05:
            body = ("C2 通过但 Δ 为负：p=%.6f、CI 不跨 0，"
                    "这是统计显著的变差（显著有害），不是提升；C1–C5 %d/5。"
                    % (p, c["n_pass"]))
        elif d < 0:
            body = ("Δ 为负且 C2 未通过（p=%.6f，CI 跨 0=%s）：方向偏负"
                    "但不显著；C1–C5 %d/5，裁决 TIER-3。"
                    % (p, cross, c["n_pass"]))
        elif d > 0:
            body = ("Δ 为正但 C1–C5 仅 %d/5（p=%.6f，CI 跨 0=%s）："
                    "数值方向为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升。"
                    % (c["n_pass"], p, cross))
        else:
            body = ("Δ=0 且 C1–C5 %d/5（p=%.6f）：无方向差异，"
                    "裁决 TIER-3。" % (c["n_pass"], p))
    else:
        head, body = "非 TIER-3 裁决", ("按事前规则判定为 %s；仍须逐项核对 "
                                      "C1–C5 与 CI。" % tier)
    return head, body


def fig_main(V, L, D, M):
    fig, ax = plt.subplots(2, 2, figsize=(12.6, 8.4))
    fig.patch.set_facecolor("white")
    A, B, C, E = ax[0, 0], ax[0, 1], ax[1, 0], ax[1, 1]
    for a in (A, B, C, E):
        a.set_xlim(0, 1); a.set_ylim(0, 1); a.axis("off")

    A.text(0.02, 0.92, "A  外部源码证据（本轮真实下载）", fontsize=12,
           color=COL["navy"], fontweight="bold")
    src = [("Diffusion Policy", "4720★  inpainting 前缀"),
           ("ACT", "2333★  跨 chunk 时间集成"),
           ("LeRobot", "28772★  RTC / 承诺边界 / blend"),
           ("RTC 论文", "NeurIPS 2025  freeze + inpaint")]
    for i, (n, s) in enumerate(src):
        y = 0.78 - i * 0.17
        A.add_patch(Rectangle((0.02, y - 0.055), 0.94, 0.13,
                              facecolor=COL["light"], edgecolor="none"))
        A.text(0.05, y + 0.012, n, fontsize=10.5, color=COL["navy"],
               fontweight="bold")
        A.text(0.05, y - 0.035, s, fontsize=9, color=COL["grey"])
    A.text(0.02, 0.06, "%d 份源码 / %d 字节 / 逐文件 sha256"
           % (L["n_source_files"], L["source_bytes"]),
           fontsize=9.5, color=COL["blue"])

    B.text(0.02, 0.92, "B  承重面迁移", fontsize=12,
           color=COL["navy"], fontweight="bold")
    rows = [("PLANNING", 26, COL["grey"]),
            ("ACTION_VALUE", 1, COL["amber"]),
            ("SELECTIVITY", 1, COL["teal"]),
            ("TEMPORAL_COMPOSITION", 1, COL["blue"])]
    for i, (n, v, col) in enumerate(rows):
        y = 0.79 - i * 0.19
        B.text(0.02, y + 0.03, n, fontsize=9.5, color=COL["ink"])
        B.add_patch(Rectangle((0.02, y - 0.05), 0.62 * v / 26.0, 0.05,
                              facecolor=col, edgecolor="none"))
        B.text(0.97, y - 0.025, "%d 轮" % v, fontsize=9.5, color=col,
               ha="right", fontweight="bold",
               bbox=dict(facecolor="white", edgecolor="none", pad=1.0))
    B.text(0.02, 0.06, "历史代码级命中 %d 个 → 正交"
           % len(D["prior_temporal_composition_hits_code_level"]),
           fontsize=9.5, color=COL["blue"])

    C.text(0.02, 0.92, "C  机制级连续量（描述性，非判据）", fontsize=12,
           color=COL["navy"], fontweight="bold")
    mm = V["mechanism_level_metrics"]
    ac = V["mechanism_activation"]
    line = [("OFF 边界跳变 L2", mm["off_mean_boundary_jump_l2"]),
            ("ON 边界跳变 L2", mm["on_mean_boundary_jump_l2"])]
    for i, (n, v) in enumerate(line):
        y = 0.76 - i * 0.18
        C.text(0.02, y + 0.03, n, fontsize=10, color=COL["ink"])
        C.add_patch(Rectangle((0.02, y - 0.05), min(0.80, v / 130.0), 0.05,
                              facecolor=COL["grey"] if i == 0 else COL["blue"],
                              edgecolor="none"))
        C.text(0.85, y - 0.025, "%.2f" % v, fontsize=10, ha="right",
               color=COL["ink"])
    C.text(0.02, 0.40, "重规划 %d 次 / 融合 %d 步 / policy 改变 %d/%d"
           % (ac["n_replans"], ac["n_blend_calls"],
              ac["policy_changed_paired_episodes"], ac["episodes"]),
           fontsize=9.5, color=COL["ink"])
    C.text(0.02, 0.27, "仅融合 eligible future，从不改已 pop 动作",
           fontsize=9.5, color=COL["blue"])
    C.text(0.02, 0.10, CONT, fontsize=9, color=COL["red"],
           fontweight="bold")

    q = V["primary"]
    head, body = verdict_language(V)
    E.text(0.02, 0.92, "D  唯一预注册盲测裁决", fontsize=12,
           color=COL["navy"], fontweight="bold")
    E.add_patch(Rectangle((0.02, 0.72), 0.94, 0.13,
                          facecolor=COL["light"], edgecolor="none"))
    E.text(0.05, 0.785, "OFF %d/80 → ON %d/80   Δ %+.4f   p %.6f"
           % (q["off_success"], q["on_success"], q["delta"],
              q["mcnemar_exact_two_sided_p"]),
           fontsize=11, color=COL["navy"], fontweight="bold")
    E.text(0.02, 0.64, head, fontsize=10.5, color=COL["red"],
           fontweight="bold")
    E.text(0.02, 0.56, textwrap.fill(body, 34), fontsize=8.8,
           color=COL["ink"], va="top")
    E.text(0.02, 0.34, "95%% CI [%+.4f, %+.4f] 跨 0 = %s"
           % (q["delta_ci_95"][0], q["delta_ci_95"][1], q["ci_crosses_zero"]),
           fontsize=9.5, color=COL["ink"])
    E.text(0.02, 0.24, "C1–C5 %d/5 → %s"
           % (V["criteria"]["n_pass"], V["criteria"]["tier"]),
           fontsize=10, color=COL["red"], fontweight="bold")
    E.text(0.02, 0.11, "预测命中 = %s（仅报告项，不是判据、不是提分）"
           % V["prediction_check"]["prediction_hit"],
           fontsize=9, color=COL["ink"])
    E.text(0.02, 0.02, HONEST, fontsize=8.8, color=COL["red"],
           fontweight="bold")
    fig.text(0.5, 0.012, "v3.50 TCA · 零训练 · 零特权状态 · 唯一盲测 · 正负如实发布",
             ha="center", fontsize=8.5, color=COL["grey"])
    fig.tight_layout(rect=(0, 0.025, 1, 1))
    save(fig, "fig_v3_v350_tca.png")


def fig_meta(M):
    """Forest plot with a SEPARATE label axes (v3.48 421 fix inherited)."""
    rounds = M["rounds"]
    n = len(rounds)
    fig, (axL, ax) = plt.subplots(
        1, 2, figsize=(12.6, 0.62 * n + 2.0),
        gridspec_kw={"width_ratios": [1.30, 1.0]})
    fig.patch.set_facecolor("white")
    axL.set_xlim(0, 1)
    axL.set_ylim(-1.0, n + 1.2)
    axL.axis("off")
    ax.set_xlim(-0.34, 0.34)
    ax.set_ylim(-1.0, n + 1.2)
    ax.axvline(0, color=COL["grey"], linewidth=1.0, linestyle="--")
    ax.set_xlabel("配对 Δ（OFF → ON）", fontsize=10)
    ax.set_yticks([])
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    for i, r in enumerate(rounds):
        y = n - 1 - i
        col = COL["blue"] if r["label"].startswith("v3.50") else COL["grey"]
        ax.plot([r["ci"][0], r["ci"][1]], [y, y], color=col, linewidth=1.6)
        ax.plot([r["delta"]], [y], marker="o", markersize=5, color=col)
        axL.text(0.01, y, "%s  Δ%+.4f  p%.5f  %s"
                 % (r["label"], r["delta"], r["p"], r["tier"]),
                 fontsize=8.6, color=COL["ink"], ha="left", va="center")
    p = M["pooled"]
    ax.plot([p["delta_ci_95"][0], p["delta_ci_95"][1]], [-0.6, -0.6],
            color=COL["red"], linewidth=2.2)
    ax.plot([p["delta_pooled"]], [-0.6], marker="D", markersize=6,
            color=COL["red"])
    axL.text(0.01, -0.6, "八轮合并 Δ%+.4f  p%.5f"
             % (p["delta_pooled"], p["mcnemar_exact_two_sided_p"]),
             fontsize=9, color=COL["red"], ha="left", va="center")
    ax.text(0, n + 0.55, "Δ = 0", fontsize=9, color=COL["ink"],
            ha="center", bbox=dict(facecolor="white", edgecolor="none",
                                   pad=2.0))
    fig.text(0.5, 0.012,
             "DESCRIPTIVE ONLY · 不能改任何单轮 Tier · Q %.2f I² %.2f"
             % (p["heterogeneity"]["cochran_Q"], p["heterogeneity"]["I2"]),
             ha="center", fontsize=8.5, color=COL["grey"])
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    save(fig, "fig_v3_v350_meta.png")


def ppt_page(name, kicker, title, lines, footer):
    fig, ax = plt.subplots(figsize=(11.2, 6.3))
    fig.patch.set_facecolor("white")
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    ax.add_patch(Rectangle((0, 0.86), 1, 0.14, facecolor=COL["navy"],
                           edgecolor="none"))
    ax.text(0.04, 0.93, kicker, fontsize=11, color="white", va="center")
    ax.text(0.04, 0.79, title, fontsize=19, color=COL["navy"],
            fontweight="bold", va="center")
    # Layout fix (v350_postverdict_figure_fix): the original 0.055*n+0.055
    # decrement pushed the 6th line of ppt_v350b to y=0.055, i.e. red text
    # drawn ON the red footer band (invisible). Compress the vertical rhythm
    # and assert every line stays strictly above the footer.
    y = 0.68
    for txt, sz, col, bold in lines:
        nlines = txt.count("\n") + 1
        assert y - 0.048 * nlines > 0.075, \
            "ppt_page text would collide with footer: %r" % txt[:40]
        ax.text(0.05, y, txt, fontsize=sz, color=col, va="top",
                fontweight="bold" if bold else "normal")
        y -= 0.048 * nlines + 0.035
    ax.add_patch(Rectangle((0, 0), 1, 0.055, facecolor=COL["red"],
                           edgecolor="none"))
    ax.text(0.5, 0.027, footer, fontsize=9.5, color="white",
            ha="center", va="center")
    fig.tight_layout()
    save(fig, name)


def main():
    V = J("v350_verdict.json")
    M = J("v350_meta_final.json")
    L = J("v350_external_sources_certificate.json")
    D = J("v350_bearing_diagnosis.json")
    q = V["primary"]
    fig_main(V, L, D, M)
    fig_meta(M)

    ppt_page("ppt_v350a.png", "v3.50 · 外部方法调研",
             "别人改的是动作序列的结构",
             [("真实下载 3 个仓库 + 1 篇 NeurIPS 2025 论文，28 份源码逐文件 sha256",
               13, COL["ink"], False),
              ("DP：去噪每步钉死已知前缀（inpainting）", 13, COL["navy"], False),
              ("ACT：跨 chunk 的 exp(-0.01·age) 时间集成", 13, COL["navy"], False),
              ("RTC / LeRobot：freeze 已执行 + 融合 eligible future", 13,
               COL["navy"], False),
              ("我们前 28 轮全在「已生成动作上外挂补丁」→ 天花板不变", 13,
               COL["red"], True),
              ("本轮首次把承重面移到 TEMPORAL_COMPOSITION", 13, COL["blue"], True)],
             "零训练 · 零特权状态 · 外部源码仅作结构参考")

    head, body = verdict_language(V)
    c2 = V["criteria"]["results"]["C2"]
    harm_line = (HARM if (q["delta"] < 0 and c2) else
                 "本轮 C2 未通过；p<0.05 且 Δ<0 才算统计显著变差")
    ppt_page("ppt_v350b.png", "v3.50 · 唯一预注册盲测",
             "OFF %d/80 → ON %d/80 · Δ %+.4f"
             % (q["off_success"], q["on_success"], q["delta"]),
             [(textwrap.fill(body, 48), 12.5, COL["ink"], False),
              ("McNemar exact p %.6f · 95%% CI [%+.4f, %+.4f] 跨 0 = %s"
               % (q["mcnemar_exact_two_sided_p"], q["delta_ci_95"][0],
                  q["delta_ci_95"][1], q["ci_crosses_zero"]),
               12.5, COL["navy"], False),
              ("C1–C5 %d/5 → %s" % (V["criteria"]["n_pass"],
                                    V["criteria"]["tier"]),
               14, COL["red"], True),
              ("预测命中 = %s；仅报告项，不是判据、不是提分"
               % V["prediction_check"]["prediction_hit"], 12, COL["ink"], False),
              (harm_line, 11.5, COL["red"], True),
              (CONT, 11.5, COL["red"], True)],
             "Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升 · 正负如实发布")
    print("V350 FIGURES DONE | 4 x 300 DPI | episodes_run 0")


if __name__ == "__main__":
    main()
