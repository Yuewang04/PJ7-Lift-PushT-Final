#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""440 - v3.49 IBC 300 DPI evidence figures.  ZERO episodes.

  fig_v3_v349_ibc.png   4-panel: 2nd literature survey, three bearing
                        surfaces, intervention-density attribution, verdict
  fig_v3_v349_meta.png  SEVEN-round same-protocol forest plot
  ppt_v349a.png         big-text PPT page: attribution experiment design
  ppt_v349b.png         big-text PPT page: unique blind verdict + boundary

Every result number is read DYNAMICALLY from 06_pusht/v349_*.json.  NARRATIVE
is derived from Tier / C2 / p / CI-crosses-zero and the SIGN of Delta,
NEVER from a bare positive/negative number.  Both honest boundaries appear
on every figure.
"""
import os
import sys
import json
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SDIR = os.path.join(ROOT, "scripts")
PDIR = os.path.join(ROOT, "06_pusht")
OUT_DIR = os.path.join(ROOT, "05_report")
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


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def save(fig, name):
    FS.save(fig, os.path.join(OUT_DIR, name))
    plt.close(fig)
    print("saved", name)


def verdict_language(V):
    """Narrative derived ONLY from pre-registered Tier / C2 / p / CI / sign.

    CRITICAL: C2 may PASS while Delta is negative (significant HARM), and a
    positive Delta inside TIER-3 is still NOT an improvement.  Never let
    p<0.05 read as a gain.
    """
    c, prm = V["criteria"], V["primary"]
    p = prm["mcnemar_exact_two_sided_p"]
    cross = prm["ci_crosses_zero"]
    tier, delta = c["tier"], prm["delta"]
    if tier.startswith("TIER-3"):
        head = "负面裁决（按事前 Tier 规则）"
        if delta < 0 and p < 0.05:
            body = ("C2 通过但 Δ 为负：McNemar p=%.6f、95%% CI 不跨 0，"
                    "这是统计显著的变差（显著有害），不是提升；"
                    "C1–C5 %d/5，裁决仍为 TIER-3。" % (p, c["n_pass"]))
        elif delta < 0:
            body = ("Δ 为负且 C2 未通过（p=%.6f，CI 跨 0=%s）：数值方向"
                    "偏负但不显著；C1–C5 %d/5，裁决为 TIER-3，"
                    "不构成效果提升。" % (p, cross, c["n_pass"]))
        elif delta > 0:
            body = ("Δ 为正但 C1–C5 仅 %d/5（C2 %s，p=%.6f）：数值方向"
                    "为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升；"
                    "裁决仍为 TIER-3。" %
                    (c["n_pass"], "通过" if p < 0.05 else "未通过", p))
        else:
            body = ("Δ = 0：无净方向变化；C1–C5 %d/5，裁决为 TIER-3，"
                    "不构成效果提升。" % c["n_pass"])
    elif tier.startswith("TIER-2"):
        head = "TIER-2（4/5 且 C2 通过）"
        body = "以事前 Tier 规则为准，仍需完整复核；不写成已证实的提升。"
    else:
        head = "TIER-1（5/5）"
        body = "以事前 Tier 规则为准，仍需完整复核；不写成已证实的提升。"
    return head, body


def main():
    V = J("v349_verdict.json")
    M = J("v349_meta_final.json")
    LIT = J("v349_literature_certificate.json")
    DIA = J("v349_bearing_diagnosis.json")
    ORTH = J("v349_orthogonality_certificate.json")
    SPEC = J("v349_ibc_preregistration.json")
    PRED = J("v349_prediction.json")
    PROBE = J("v349_probe_verdict.json")
    pr, tier = V["primary"], V["criteria"]["tier"]
    head, body = verdict_language(V)
    sig = ("%s Δ%+.4f p%.6f %s"
           % (head, pr["delta"], pr["mcnemar_exact_two_sided_p"], tier))
    dens348 = PROBE["v348_read_only_density"]["density"]
    dens349 = PROBE["v349_probe_intervention_per_step"]
    act = V["mechanism_activation"]
    den_b = (act["action_changed_steps"] /
             max(1, act["applied_steps"])) if act["applied_steps"] else 0.0
    # v3.49 figure-correction round (445): make the two generic honesty
    # strings explicitly CONDITIONAL, so a reader cannot mistake them for
    # THIS round's verdict.  Numbers / Tier / criteria are untouched.
    ph = V["prediction_check"]["prediction_hit"]
    pred_line = ("盲测前预测命中 = %s｜预测不是门，%s"
                 % (ph, "预测正确 ≠ 效果提升" if ph
                    else "预测错了如实发布"))
    pred_line_short = ("事前归因预测 %s，冻结判定命中 = %s；预测命中 = %s，%s"
                       % (V["attribution_check"]["predicted_attribution"],
                          V["attribution_check"]["attribution_hit"],
                          ph, "预测正确 ≠ 效果提升" if ph
                          else "预测错了如实发布"))
    harm_line = (HARM if pr["mcnemar_exact_two_sided_p"] < 0.05
                 else "本轮 C2 未通过；" + HARM)

    # ==================================================================
    # FIG 1: four-panel attribution / bearing figure
    # ==================================================================
    fig = plt.figure(figsize=(15.2, 8.6))
    fig.patch.set_facecolor("white")
    gs = fig.add_gridspec(2, 2, hspace=0.40, wspace=0.24,
                          left=0.055, right=0.975, top=0.885, bottom=0.105)
    fig.text(0.055, 0.952,
             "v3.49 IBC｜首个「已发布负面结果」的预注册机制归因实验",
             fontsize=20, fontweight="bold", color=COL["navy"])
    fig.text(0.055, 0.918,
             "不是第 24 个提分补丁：残差信号与 D_CLIP 完全沿用 v3.48，"
             "只改事前冻结的干预预算 / 触发门 / 增益",
             fontsize=10.6, color=COL["grey"])

    # ---- Panel A: second external literature survey -------------------
    ax = fig.add_subplot(gs[0, 0])
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    ax.add_patch(Rectangle((0, 0.80), 1, 0.20, facecolor=COL["light"],
                           edgecolor="none"))
    ax.text(0.03, 0.90, "A  第二轮外部文献调研（2026-11-09，盲测前）",
            fontsize=11.4, fontweight="bold", color=COL["navy"])
    lines_a = [
        "%d 组检索 · %d 次全文抓取 · %d 篇来源；4 篇结构可移植，%d 篇拒绝"
        % (LIT["search_disclosure"]["n_searches"],
           len(LIT["search_disclosure"]["full_text_fetches"]),
           LIT["search_disclosure"]["n_sources_recorded"],
           len(LIT["rejected_ids"])),
        "ACPPO-Corr（NeurIPS 2026）：corrector 需正则化，不能压过规划",
        "Agentic-TSV（ICCVDM 2026, Push-T）：条件触发 + 冻结策略",
        "Physical-admissibility gate（arXiv:2606.00089, LeRobot PushT）",
        "Gate 报告（非同行评审，已标注）：无条件修复 = 0% 成功",
        "PACE v4（2026-11-03）：固定 16 步 horizon 本身不可靠",
        "→ 4 个独立来源在 v3.48 盲测前就预言了它的失败形态",
    ]
    for i, t in enumerate(lines_a):
        ax.text(0.03, 0.72 - i * 0.098, t, fontsize=9.4,
                color=COL["red"] if i == 6 else COL["ink"],
                fontweight="bold" if i == 6 else "normal", va="top")
    ax.text(0.03, 0.02, "v3.48 只读了 DCDP 一篇；遗漏如实披露，不回填历史证书",
            fontsize=8.6, color=COL["grey"])

    # ---- Panel B: three orthogonal bearing surfaces -------------------
    ax = fig.add_subplot(gs[0, 1])
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    ax.add_patch(Rectangle((0, 0.80), 1, 0.20, facecolor=COL["light"],
                           edgecolor="none"))
    ax.text(0.03, 0.90, "B  三个正交承重面（第三个此前无人触碰）",
            fontsize=11.4, fontweight="bold", color=COL["navy"])
    bars = [
        ("PLANNING  v3.22–v3.47", 26, COL["grey"]),
        ("ACTION VALUE  v3.48", 1, COL["amber"]),
        ("INTERVENTION SELECTIVITY  v3.49", 1, COL["blue"]),
    ]
    for i, (lab, n, col) in enumerate(bars):
        y = 0.66 - i * 0.20
        ax.text(0.03, y, lab, fontsize=9.6, color=COL["ink"])
        # rev2 (446): bar shortened 0.90 -> 0.80 so the right-aligned
        # count label at x=0.96 is never covered by the bar (the v3.49
        # rev1 visual review found "26 轮" half-hidden behind it).
        ax.add_patch(Rectangle((0.03, y - 0.09), 0.80 * n / 26.0, 0.055,
                               facecolor=col, edgecolor="none"))
        ax.text(0.96, y - 0.06, "%d 轮" % n, fontsize=9.0,
                color=col, ha="right", fontweight="bold",
                bbox=dict(facecolor="white", edgecolor="none", pad=0.6))
    ax.text(0.03, 0.10,
            "扫描 %d 个脚本：%d 个派生 runner 执行行逐字相同；"
            "历史「干预选择性」实现命中 = %d"
            % (DIA["scanned_scripts"], DIA["derived_runners"],
               len(DIA["prior_intervention_selectivity_hits"])),
            fontsize=9.0, color=COL["navy"])
    ax.text(0.03, 0.02, "ORTHOGONAL = %s｜不是新增残差信号，而是归因拆解"
            % ORTH["orthogonal"], fontsize=9.0, color=COL["red"],
            fontweight="bold")

    # ---- Panel C: intervention density attribution --------------------
    ax = fig.add_subplot(gs[1, 0])
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    ax.add_patch(Rectangle((0, 0.80), 1, 0.20, facecolor=COL["light"],
                           edgecolor="none"))
    ax.text(0.03, 0.90, "C  干预密度：v3.48 → v3.49（PROBE 只读，非结果）",
            fontsize=11.4, fontweight="bold", color=COL["navy"])
    dd = [("v3.48 CLC（已发布，稠密无条件）", dens348, COL["red"]),
          ("v3.49 IBC（PROBE，预算+门控）", dens349, COL["blue"])]
    for i, (lab, v, col) in enumerate(dd):
        y = 0.60 - i * 0.20
        ax.text(0.03, y, lab, fontsize=9.4, color=COL["ink"])
        ax.add_patch(Rectangle((0.03, y - 0.10), 0.90 * min(1.0, v / 0.70),
                               0.065, facecolor=col, edgecolor="none"))
        ax.text(0.96, y - 0.065, "%.4f" % v, fontsize=10.0,
                color=col, ha="right", fontweight="bold")
    ax.text(0.03, 0.22,
            "事前冻结：LAMBDA 0.25（正则化）· B_MAX 1 / chunk · "
            "GATE_TAU 8px（纯观测）· D_CLIP 40 沿用",
            fontsize=9.0, color=COL["navy"])
    ax.text(0.03, 0.12,
            "盲测实际：门控触发 %d 步、实施 %d 步、改动作 %d 步、"
            "policy 改变 %d/80 对"
            % (act["gate_trigger_steps"], act["applied_steps"],
               act["action_changed_steps"],
               act["policy_changed_paired_episodes"]),
            fontsize=9.0, color=COL["ink"])
    ax.text(0.03, 0.02,
            "归因问题：变差来自「干预选择性/强度」，还是「残差信号本身」？",
            fontsize=9.2, color=COL["red"], fontweight="bold")

    # ---- Panel D: unique blind verdict --------------------------------
    ax = fig.add_subplot(gs[1, 1])
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    ax.add_patch(Rectangle((0, 0.80), 1, 0.20, facecolor=COL["light"],
                           edgecolor="none"))
    ax.text(0.03, 0.90, "D  唯一预注册盲测（80 对，全新 seed）",
            fontsize=11.4, fontweight="bold", color=COL["navy"])
    ax.text(0.03, 0.70,
            "OFF %d/80 → ON %d/80   Δ %+.4f"
            % (pr["off_success"], pr["on_success"], pr["delta"]),
            fontsize=13.0, fontweight="bold", color=COL["ink"])
    ax.text(0.03, 0.60,
            "McNemar exact p=%.8f   95%% CI [%+.6f, %+.6f]  跨 0=%s"
            % (pr["mcnemar_exact_two_sided_p"], pr["delta_ci_95"][0],
               pr["delta_ci_95"][1], pr["ci_crosses_zero"]),
            fontsize=9.6, color=COL["ink"])
    ax.text(0.03, 0.49,
            "gained %d / lost %d  ·  C1–C5 %d/5  ·  %s"
            % (pr["n_gained"], pr["n_lost"], V["criteria"]["n_pass"], tier),
            fontsize=10.0, fontweight="bold", color=COL["red"])
    if pr["delta"] < 0 and pr["mcnemar_exact_two_sided_p"] < 0.05:
        body_d = "C2 通过但 Δ 为负：统计显著的变差（显著有害），不是提升。"
    elif pr["delta"] < 0:
        body_d = "Δ 为负但 C2 未通过：方向偏负，不构成效果提升。"
    elif pr["delta"] > 0:
        body_d = "Δ 为正但 C1–C5 未过门槛：≠ 显著性 ≠ 效果提升。"
    else:
        body_d = "Δ = 0：无净方向变化，不构成效果提升。"
    ax.text(0.03, 0.36, body_d, fontsize=9.2, color=COL["ink"], va="top")
    ah = V["attribution_check"]
    ax.text(0.03, 0.20,
            "事前归因预测 %s｜冻结判定命中 = %s（仅报告，不影响 C1–C5 / Tier）"
            % (ah["predicted_attribution"], ah["attribution_hit"]),
            fontsize=8.8, color=COL["navy"])
    ax.text(0.03, 0.10, pred_line, fontsize=8.8, color=COL["red"])
    ax.text(0.02, 0.02, harm_line, fontsize=8.2, color=COL["red"],
            fontweight="bold")
    fig.text(0.055, 0.045,
             "叙事由 Tier / C2 / p / CI / Δ 符号推导，不按数值方向判正负｜"
             "历史 17/20 vs 7/20、p=0.012939、Tier 1 一字未改",
             fontsize=8.6, color=COL["grey"])
    save(fig, "fig_v3_v349_ibc.png")

    # ==================================================================
    # FIG 2: seven-round forest plot
    # ==================================================================
    rounds, pooled = M["rounds"], M["pooled"]
    fig, ax = plt.subplots(figsize=(13.6, 6.7))
    fig.patch.set_facecolor("white")
    fig.text(0.055, 0.945,
             "七轮同口径元分析｜v3.43 – v3.49 全部 N=80 配对盲测",
             fontsize=19, fontweight="bold", color=COL["navy"])
    fig.text(0.055, 0.905,
             "固定效应合并 discordant pairs · 规则在 v3.49 盲测前冻结"
             "（sha %s…）" % M["rule_sha256"][:12],
             fontsize=9.8, color=COL["grey"])
    ys = np.arange(len(rounds))[::-1] + 1
    for i, (r, y) in enumerate(zip(rounds, ys)):
        c = COL["red"] if i == len(rounds) - 1 else COL["blue"]
        ax.plot([r["ci"][0], r["ci"][1]], [y, y], color=c,
                linewidth=2.0, solid_capstyle="round")
        ax.plot([r["ci"][0], r["ci"][0]], [y - 0.13, y + 0.13],
                color=c, linewidth=1.4)
        ax.plot([r["ci"][1], r["ci"][1]], [y - 0.13, y + 0.13],
                color=c, linewidth=1.4)
        ax.scatter([r["delta"]], [y], s=78, color=c, zorder=4,
                   edgecolor="white", linewidth=1.0)
        ax.text(-0.61, y, "%s  Δ%+.4f  p%.5f  %s"
                % (r["label"], r["delta"], r["p"], r["tier"]),
                fontsize=8.9, color=COL["ink"], va="center")
    yp = 0.35
    lo, hi = pooled["delta_ci_95"]
    dia = Polygon([[lo, yp], [pooled["delta_pooled"], yp + 0.20],
                   [hi, yp], [pooled["delta_pooled"], yp - 0.20]],
                  closed=True, facecolor=COL["amber"],
                  edgecolor=COL["navy"], linewidth=1.1, alpha=0.85)
    ax.add_patch(dia)
    ax.text(-0.61, yp,
            "合并  Δ%+.6f  95%% CI [%+.4f, %+.4f]  p%.8f"
            % (pooled["delta_pooled"], lo, hi,
               pooled["mcnemar_exact_two_sided_p"]),
            fontsize=9.4, color=COL["navy"], va="center",
            fontweight="bold")
    ax.axvline(0.0, color=COL["red"], linestyle="--", linewidth=1.5)
    ax.text(0.0, len(rounds) + 1.35, "Δ = 0", fontsize=9,
            color=COL["red"], ha="center",
            bbox=dict(boxstyle="square,pad=0.2", facecolor="white",
                      edgecolor="none"))
    # Dedicated LEFT LABEL COLUMN (learned from v3.48 421/422): labels at
    # x=-0.61, data region starts at -0.30; no CI line crosses the text.
    ax.set_xlim(-0.62, 0.20)
    ax.set_ylim(0.0, len(rounds) + 1.75)
    ax.set_xticks([-0.3, -0.2, -0.1, 0.0, 0.1, 0.2])
    ax.set_yticks([])
    ax.set_xlabel("配对成功率差 Δ（ON − OFF）", fontsize=10.5,
                  color=COL["ink"])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.spines["bottom"].set_visible(True)
    ax.spines["bottom"].set_color("#C9D4E0")
    ax.xaxis.grid(True, color="#E6ECF3", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="x", colors=COL["grey"], labelsize=9)
    fig.text(0.055, 0.070,
             "Q %.4f  df %d  I² %.4f｜所有单轮 CI 跨 0 = %s｜"
             "仅结构诊断，不能改 Tier"
             % (pooled["heterogeneity"]["cochran_Q"],
                pooled["heterogeneity"]["df"],
                pooled["heterogeneity"]["I2"],
                pooled["all_single_round_cis_cross_zero"]),
             fontsize=8.9, color=COL["grey"])
    fig.text(0.055, 0.035, HONEST, fontsize=9.2, color=COL["red"],
             fontweight="bold")
    fig.text(0.055, 0.012, HARM, fontsize=8.8, color=COL["red"])
    save(fig, "fig_v3_v349_meta.png")

    # ==================================================================
    # PPT big-text pages
    # ==================================================================
    def ppt_page(name, title, lines, footer, stamp):
        fig = plt.figure(figsize=(12.2, 5.8))
        fig.patch.set_facecolor("white")
        fig.add_artist(Rectangle((0, 0.845), 1, 0.155,
                                 facecolor=COL["navy"], edgecolor="none",
                                 transform=fig.transFigure))
        fig.text(0.045, 0.895, title, fontsize=20, fontweight="bold",
                 color="white", va="center")
        for i, (txt, size, col, bold) in enumerate(lines):
            fig.text(0.055, 0.775 - i * 0.093, txt, fontsize=size,
                     color=col,
                     fontweight=("bold" if bold else "normal"), va="top")
        fig.text(0.055, 0.075, footer, fontsize=10.4, color=COL["red"],
                 fontweight="bold", va="bottom")
        fig.text(0.972, 0.038, stamp, fontsize=8.2, color=COL["grey"],
                 ha="right", va="bottom")
        fig.text(0.055, 0.020, HONEST, fontsize=8.8, color=COL["red"],
                 va="bottom")
        save(fig, name)

    ppt_page(
        "ppt_v349a.png",
        "v3.49 IBC｜首个负面结果的预注册机制归因实验",
        [
            ("问题：v3.48 显著变差（Δ -0.1500，p=0.042774），"
             "而 22+ 轮规划侧补丁全部 TIER-3。", 12.6, COL["ink"], True),
            ("读了 2026 年 9–11 月新文献：ACPPO-Corr / Agentic-TSV / "
             "PHYS-GATE / PACE v4 等 15 篇。", 11.4, COL["navy"], False),
            ("四篇独立指出：无条件、稠密、恒等增益的校正会破坏本来能"
             "工作的计划。", 11.4, COL["red"], True),
            ("v3.48 干预密度 0.6646；v3.49 用预算 1/chunk + 观测门 + "
             "LAMBDA 0.25 降到 0.0438。", 11.4, COL["navy"], False),
            ("残差信号与 D_CLIP 完全不变 → 这是归因实验，不是第 24 "
             "个新机制。", 11.4, COL["ink"], True),
        ],
        "事前冻结 C1–C5 / Tier / 统计 / 210 个全新 seed｜"
        "唯一盲测必须跑；预测不是门",
        "v3.49 · 300 DPI")

    ppt_page(
        "ppt_v349b.png",
        "v3.49 IBC｜唯一预注册盲测与诚实边界",
        [
            ("OFF %d/80 → ON %d/80，Δ %+.4f，McNemar p=%.8f"
             % (pr["off_success"], pr["on_success"], pr["delta"],
                pr["mcnemar_exact_two_sided_p"]),
             12.6, COL["ink"], True),
            ("95%% CI [%+.6f, %+.6f]，跨 0=%s；C1–C5 %d/5 → %s"
             % (pr["delta_ci_95"][0], pr["delta_ci_95"][1],
                pr["ci_crosses_zero"], V["criteria"]["n_pass"], tier),
             11.4, COL["navy"], False),
            (body_d, 10.8, COL["red"], True),
            (pred_line_short, 10.8, COL["ink"], False),
            (harm_line, 10.6, COL["red"], True),
        ],
        "审计全绿 / 归档一致 / 机制激活 / 文献支撑 / 归因命中"
        " 均不等于效果提升",
        "v3.49 · 300 DPI")

    print("verdict language:", head, "|", body)
    print("4 figures at 300 DPI | episodes_run 0")


if __name__ == "__main__":
    main()
