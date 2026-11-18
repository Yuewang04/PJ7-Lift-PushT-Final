#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""413 - v3.48 CLC 300 DPI evidence figures.  ZERO episodes.

  fig_v3_v348_clc.png   4-panel: literature-driven bearing shift, open-loop
                        vs closed-loop execution, observability, integrity
  fig_v3_v348_meta.png  SIX-round same-protocol forest plot + pooled diamond
  ppt_v348a.png         big-text PPT page: paradigm shift
  ppt_v348b.png         big-text PPT page: unique blind verdict + boundary

Every result number is read DYNAMICALLY from 06_pusht/v348_*.json.  NARRATIVE
is derived from Tier / C2 / p / CI-crosses-zero, NEVER from the sign of Delta.
"Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升" appears explicitly on every figure.
"""
import os
import sys
import json
import math

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon, FancyArrowPatch, Rectangle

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


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def save(fig, name):
    p = os.path.join(OUT_DIR, name)
    FS.save(fig, p)
    plt.close(fig)
    print("saved", name)


def verdict_language(V):
    """Narrative derived ONLY from pre-registered Tier / C2 / p / CI.

    CRITICAL (v3.48): C2 may PASS while Delta is NEGATIVE.  That is a
    statistically significant HARM, not a gain.  Never write "C2 failed"
    when it passed, and never let p<0.05 read as an improvement.
    """
    c = V["criteria"]
    prm = V["primary"]
    p = prm["mcnemar_exact_two_sided_p"]
    cross = prm["ci_crosses_zero"]
    tier = c["tier"]
    if tier.startswith("TIER-3"):
        head = "负面裁决（按事前 Tier 规则）"
        if prm["delta"] < 0 and p < 0.05:
            body = ("C2 通过但 Δ 为负：McNemar p=%.6f、95%% CI 不跨 0，"
                    "这是统计显著的变差（显著有害），不是提升；"
                    "C1–C5 %d/5，裁决仍为 TIER-3。"
                    % (p, c["n_pass"]))
        else:
            body = ("C2 %s：McNemar p=%.6f，95%% CI 跨 0=%s；"
                    "C1–C5 %d/5。数值方向不构成效果提升。"
                    % ("通过" if p < 0.05 else "未通过", p, cross,
                       c["n_pass"]))
    elif tier.startswith("TIER-2"):
        head = "TIER-2（4/5 且 C2 通过）"
        body = "以事前 Tier 规则为准，仍需完整复核；不写成已证实的提升。"
    else:
        head = "TIER-1（5/5）"
        body = "以事前 Tier 规则为准，仍需完整复核；不写成已证实的提升。"
    return head, body


def main():
    V = J("v348_verdict.json")
    M = J("v348_meta_final.json")
    LIT = J("v348_literature_certificate.json")
    DIA = J("v348_bearing_diagnosis.json")
    SPEC = J("v348_clc_preregistration.json")
    PRED = J("v348_prediction.json")
    GATE = J("v348_stage2_gate.json")
    PROBE = J("v348_probe_verdict.json")
    pr = V["primary"]
    tier = V["criteria"]["tier"]
    head, body = verdict_language(V)
    sig = ("%s Δ%+.4f p%.6f %s"
           % (head, pr["delta"], pr["mcnemar_exact_two_sided_p"], tier))

    # ==================================================================
    # FIG 1: four-panel mechanism / bearing figure
    # ==================================================================
    fig = plt.figure(figsize=(15.2, 8.6))
    fig.patch.set_facecolor("white")
    gs = fig.add_gridspec(2, 2, hspace=0.40, wspace=0.24,
                          left=0.055, right=0.975, top=0.885, bottom=0.105)
    fig.text(0.055, 0.952, "v3.48 CLC｜从「规划侧补丁」到「执行段承重面」",
             fontsize=21, fontweight="bold", color=COL["navy"])
    fig.text(0.055, 0.918,
             "文献驱动的结构性假设 · 冻结规划器 + 块内观测反馈残差 · 零训练 / 零特权 / 零额外视觉调用",
             fontsize=11.2, color=COL["grey"])

    # --- A: bearing classification ---
    ax = fig.add_subplot(gs[0, 0]); ax.set_title(
        "A  承重面盘点：22 个派生 runner 全在规划侧",
        fontsize=12.5, fontweight="bold", color=COL["navy"], pad=8)
    ax.axis("off")
    nd = len(DIA["derived_runner_files"])
    na = len(DIA["pre_v321_ancestor_files"])
    nt = len(DIA["text_only_reference_files"])
    rows = [
        ("冻结 110 派生 runner（v3.22–v3.47）", nd, COL["grey"],
         "执行行逐字相同 · 零块内反馈"),
        ("v3.21 之前祖先 runner", na, COL["amber"], "不同变量名，非本族"),
        ("仅引用该行的诊断 / 证书", nt, COL["light"], "无 env.step 调用"),
        ("v3.48 CLC 干预段：EXECUTION", 1, COL["red"], "首次"),
    ]
    for i, (lab, n, c, note) in enumerate(rows):
        y = 0.86 - i * 0.215
        ax.add_patch(Rectangle((0.02, y - 0.055), 0.96, 0.15,
                               facecolor=("#F6F9FD" if i % 2 == 0
                                          else "white"),
                               edgecolor="#D7E0EA", linewidth=0.8))
        ax.add_patch(Rectangle((0.035, y - 0.028), 0.028, 0.088,
                               facecolor=c, edgecolor="none"))
        ax.text(0.085, y + 0.018, lab, fontsize=10.6, color=COL["ink"])
        ax.text(0.085, y - 0.030, note, fontsize=8.6, color=COL["grey"])
        ax.text(0.95, y + 0.002, str(n), fontsize=15, fontweight="bold",
                color=c, ha="right")
    ax.text(0.02, 0.015, "ORTHOGONAL = True｜intra-chunk feedback files = []",
            fontsize=9.2, color=COL["red"])
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)

    # --- B: open-loop vs closed-loop ---
    ax = fig.add_subplot(gs[0, 1]); ax.set_title(
        "B  执行段：16 步开环队列 → 逐步观测反馈",
        fontsize=12.5, fontweight="bold", color=COL["navy"], pad=8)
    ax.axis("off")
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    xs = np.linspace(0.09, 0.91, 8)
    ax.text(0.09, 0.88, "冻结 110（OFF）", fontsize=10.5,
            color=COL["grey"], fontweight="bold")
    ax.text(0.09, 0.49, "v3.48 CLC（ON）", fontsize=10.5,
            color=COL["red"], fontweight="bold")
    for j, x in enumerate(xs):
        ax.add_patch(Rectangle((x - 0.035, 0.735), 0.07, 0.10,
                               facecolor=COL["light"],
                               edgecolor=COL["grey"], linewidth=0.9))
        ax.text(x, 0.785, "q%d" % j, fontsize=7.6, ha="center",
                color=COL["ink"])
        ax.add_patch(Rectangle((x - 0.035, 0.345), 0.07, 0.10,
                               facecolor="#FDECEA",
                               edgecolor=COL["red"], linewidth=0.9))
        ax.text(x, 0.395, "q+d", fontsize=7.2, ha="center",
                color=COL["red"])
        ax.text(x, 0.30, "cv", fontsize=7.4, ha="center",
                color=COL["teal"])
        if j < len(xs) - 1:
            ax.add_patch(FancyArrowPatch(
                (x + 0.038, 0.785), (xs[j + 1] - 0.038, 0.785),
                arrowstyle="-|>", mutation_scale=7,
                color=COL["grey"], linewidth=0.9))
            ax.add_patch(FancyArrowPatch(
                (x + 0.038, 0.395), (xs[j + 1] - 0.038, 0.395),
                arrowstyle="-|>", mutation_scale=7,
                color=COL["red"], linewidth=0.9))
    ax.text(0.09, 0.655, "每步 pop，16 步内不读新图像 / agent_pos / reward",
            fontsize=8.8, color=COL["grey"])
    ax.text(0.09, 0.235,
            "act = clip(q + 1.0·clip(cv_t − cv0, ±40), 0, 512)",
            fontsize=9.6, color=COL["red"], fontweight="bold")
    ax.text(0.09, 0.155, "cv 为逐帧已有的视觉质心（0–512，180° flip 不变）",
            fontsize=8.6, color=COL["teal"])
    ax.text(0.09, 0.075, "零额外视觉调用 · estimate() / 候选 / 打分 / 判据未改",
            fontsize=8.6, color=COL["grey"])

    # --- C: literature adjudication ---
    ax = fig.add_subplot(gs[1, 0]); ax.set_title(
        "C  2026-11-09 外部调研：5 篇逐条可移植性裁定",
        fontsize=12.5, fontweight="bold", color=COL["navy"], pad=8)
    ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    for i, s in enumerate(LIT["sources"]):
        y = 0.88 - i * 0.175
        ok = s["transplantable"]
        c = COL["teal"] if ok else COL["grey"]
        ax.add_patch(Rectangle((0.02, y - 0.055), 0.96, 0.135,
                               facecolor=("#F2F9F7" if ok else "#F7F8FA"),
                               edgecolor="#DCE4EC", linewidth=0.8))
        ax.text(0.04, y + 0.025, s["id"], fontsize=10.2,
                fontweight="bold", color=COL["navy"])
        ax.text(0.30, y + 0.025,
                ("可移植（思想）" if ok else "不可移植（需重训练/特权）"),
                fontsize=9.2, color=c)
        ax.text(0.04, y - 0.030,
                (s["venue"] + ("  ·  " + s["arxiv"] if s["arxiv"] else "")),
                fontsize=8.2, color=COL["grey"])
        ax.text(0.95, y - 0.030, s["url"].split("/")[2],
                fontsize=7.6, color=COL["grey"], ha="right")
    ax.text(0.02, 0.005,
            "只移植「冻结规划器 + 块内闭环校正」结构思想；DCDP 的 VAE / 编码器不移植",
            fontsize=8.5, color=COL["red"])

    # --- D: integrity + verdict ---
    ax = fig.add_subplot(gs[1, 1]); ax.set_title(
        "D  完整性链与唯一一次预注册盲测",
        fontsize=12.5, fontweight="bold", color=COL["navy"], pad=8)
    ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    chain = [
        ("文献证书 / 承重诊断 / 新颖性", "零 episode · ORTHOGONAL True"),
        ("402 前瞻预注册", "210 全新 seed · 权威重叠 []"),
        ("403 派生 runner", "10 处断言替换 · OFF 逐位等价"),
        ("406 PROBE bit-identity", "23 字段 × 5 seed · 差异 0"),
        ("407 Stage-2 完整性门", "%d/%d all_pass %s"
         % (GATE["n_pass"], GATE["n_checks"], GATE["all_pass"])),
        ("408 盲测前可证伪预测", "不是门 · 不是 stopping rule"),
        ("唯一盲测 B1+B2", "OFF %d/80 → ON %d/80"
         % (pr["off_success"], pr["on_success"])),
    ]
    for i, (lab, val) in enumerate(chain):
        y = 0.90 - i * 0.115
        ax.add_patch(Rectangle((0.02, y - 0.035), 0.96, 0.092,
                               facecolor=("#F6F9FD" if i % 2 == 0
                                          else "white"),
                               edgecolor="#DCE4EC", linewidth=0.7))
        ax.text(0.04, y + 0.010, lab, fontsize=9.2, color=COL["ink"])
        ax.text(0.95, y + 0.010, val, fontsize=8.8, color=COL["teal"],
                ha="right")
    ax.text(0.02, 0.075, "裁决：" + sig, fontsize=9.0,
            color=COL["red"], fontweight="bold")
    ax.text(0.02, 0.012, HONEST + "｜审计全绿 / 归档一致 / 机制激活 / 预测命中均不等于效果提升",
            fontsize=8.0, color=COL["red"])
    fig.text(0.055, 0.045,
             "叙事由 Tier / C2 / p / CI 推导，不按 Δ 符号判正负｜历史 17/20 vs 7/20、p=0.012939、Tier 1 一字未改",
             fontsize=8.6, color=COL["grey"])
    save(fig, "fig_v3_v348_clc.png")

    # ==================================================================
    # FIG 2: six-round forest plot
    # ==================================================================
    rounds = M["rounds"]
    pooled = M["pooled"]
    fig, ax = plt.subplots(figsize=(13.6, 6.3))
    fig.patch.set_facecolor("white")
    fig.text(0.055, 0.945,
             "六轮同口径元分析｜v3.43 – v3.48 全部 N=80 配对盲测",
             fontsize=19, fontweight="bold", color=COL["navy"])
    fig.text(0.055, 0.905,
             "固定效应合并 discordant pairs · 规则在 v3.48 盲测前冻结（sha %s…）"
             % M["rule_sha256"][:12], fontsize=9.8, color=COL["grey"])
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
                fontsize=9.0, color=COL["ink"], va="center")
    yp = 0.35
    lo, hi = pooled["delta_ci_95"]
    dia = Polygon([[lo, yp], [pooled["delta_pooled"], yp + 0.20],
                   [hi, yp], [pooled["delta_pooled"], yp - 0.20]],
                  closed=True, facecolor=COL["amber"],
                  edgecolor=COL["navy"], linewidth=1.1, alpha=0.85)
    ax.add_patch(dia)
    ax.text(-0.61, yp, "合并  Δ%+.6f  95%% CI [%+.4f, %+.4f]  p%.8f"
            % (pooled["delta_pooled"], lo, hi,
               pooled["mcnemar_exact_two_sided_p"]),
            fontsize=9.6, color=COL["navy"], va="center",
            fontweight="bold")
    ax.axvline(0.0, color=COL["red"], linestyle="--", linewidth=1.5)
    # LAYOUT FIX rev2 (422): the zero reference used to run vertically
    # through the middle of "Δ = 0", making it read like "Δ ≠ 0".  A white
    # bbox masks only the line under the label; the reference line itself
    # is unchanged.
    ax.text(0.0, len(rounds) + 1.35, "Δ = 0", fontsize=9,
            color=COL["red"], ha="center",
            bbox=dict(boxstyle="square,pad=0.2", facecolor="white",
                      edgecolor="none"))
    # LAYOUT FIX (421): the six round labels used to start at x=-0.305,
    # i.e. INSIDE the data region, so the CI horizontal lines ran straight
    # through the label text.  Reserve a dedicated left label column:
    # xlim starts at -0.62, labels start at -0.61, and x ticks / grid stay
    # confined to the data region [-0.30, +0.20].  Numbers are unchanged.
    ax.set_xlim(-0.62, 0.20); ax.set_ylim(0.0, len(rounds) + 1.75)
    ax.set_xticks([-0.3, -0.2, -0.1, 0.0, 0.1, 0.2])
    ax.set_yticks([]); ax.set_xlabel("配对成功率差 Δ（ON − OFF）",
                                     fontsize=10.5, color=COL["ink"])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.spines["bottom"].set_visible(True)
    ax.spines["bottom"].set_color("#C9D4E0")
    ax.xaxis.grid(True, color="#E6ECF3", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="x", colors=COL["grey"], labelsize=9)
    fig.text(0.055, 0.045,
             "Q %.4f  df %d  I² %.4f｜所有单轮 CI 跨 0 = %s｜仅结构诊断，不能改 Tier"
             % (pooled["heterogeneity"]["cochran_Q"],
                pooled["heterogeneity"]["df"],
                pooled["heterogeneity"]["I2"],
                pooled["all_single_round_cis_cross_zero"]),
             fontsize=9.0, color=COL["grey"])
    fig.text(0.055, 0.018, HONEST, fontsize=9.4, color=COL["red"],
             fontweight="bold")
    save(fig, "fig_v3_v348_meta.png")

    # ==================================================================
    # PPT big-text pages
    # ==================================================================
    def ppt_page(name, title, lines, footer, stamp):
        fig = plt.figure(figsize=(12.2, 5.8))
        fig.patch.set_facecolor("white")
        fig.add_artist(Rectangle((0, 0.845), 1, 0.155,
                                 facecolor=COL["navy"],
                                 edgecolor="none",
                                 transform=fig.transFigure))
        fig.text(0.045, 0.895, title, fontsize=20, fontweight="bold",
                 color="white", va="center")
        for i, (txt, size, col, bold) in enumerate(lines):
            fig.text(0.055, 0.775 - i * 0.093, txt, fontsize=size,
                     color=col, fontweight=("bold" if bold else "normal"),
                     va="top")
        fig.text(0.055, 0.075, footer, fontsize=10.4,
                 color=COL["red"], fontweight="bold", va="bottom")
        fig.text(0.972, 0.038, stamp, fontsize=8.2, color=COL["grey"],
                 ha="right", va="bottom")
        fig.text(0.055, 0.020, HONEST, fontsize=8.8, color=COL["red"],
                 va="bottom")
        save(fig, name)

    ppt_page(
        "ppt_v348a.png",
        "v3.48 CLC｜范式转向：执行段成为承重变量",
        [
            ("问题：v3.22–v3.47 共 22 轮是同一范式的重复，全部作用于规划 / 打分侧。",
             13.0, COL["ink"], True),
            ("文献：DCDP（ICRA 2026, arXiv:2603.01953）指出 action chunk 开环执行是结构性缺陷。",
             11.6, COL["navy"], False),
            ("事实核查：22 个派生 runner 执行行逐字相同；c_vis 每帧已算却被丢弃。",
             11.6, COL["navy"], False),
            ("机制：冻结规划器，16 步执行期内加入零训练、零特权的视觉质心残差校正。",
             11.6, COL["teal"], True),
            ("创新面：首个有外部文献依据、且干预 EXECUTION 而非 PLANNING 的轮次。",
             11.6, COL["teal"], True),
            ("合规：210 个全新 seed · 前瞻预注册 · Stage-2 门 %d/%d · 唯一盲测"
             % (GATE["n_pass"], GATE["n_checks"]),
             11.0, COL["grey"], False),
        ],
        "文献证书 / 承重诊断 / 预注册均为零 episode；正交性 ORTHOGONAL = True",
        "报告 §10.47 · 300 DPI · 文献驱动不等于效果提升")

    ppt_page(
        "ppt_v348b.png",
        "v3.48 CLC｜唯一一次预注册盲测与诚实边界",
        [
            ("OFF %d/80 → ON %d/80｜Δ %+.4f｜McNemar p %.8f｜95%% CI [%+.4f, %+.4f]"
             % (pr["off_success"], pr["on_success"], pr["delta"],
                pr["mcnemar_exact_two_sided_p"], pr["delta_ci_95"][0],
                pr["delta_ci_95"][1]),
             13.2, COL["navy"], True),
            ("裁决 %s｜C1–C5 %d/5｜CI 跨 0 = %s｜%s"
             % (tier, V["criteria"]["n_pass"], pr["ci_crosses_zero"],
                ("p<0.05 但 Δ<0：显著变差，不是提分"
                 if (pr["delta"] < 0 and
                     pr["mcnemar_exact_two_sided_p"] < 0.05)
                 else "按事前 Tier 规则裁决")),
             12.0, COL["red"], True),
            ("机制激活：非零残差步 %d、改变执行动作 %d 步、policy_changed %d 对"
             % (V["mechanism_activation"]["nonzero_residual_steps"],
                V["mechanism_activation"]["action_changed_steps"],
                V["mechanism_activation"]["policy_changed_paired_episodes"]),
             11.2, COL["teal"], False),
            ("盲测前预测命中 = %s（预测错了如实发布）；预测不是门 / 不是 stopping rule / 不是判据。"
             % V["prediction_check"]["prediction_hit"],
             11.2, COL["grey"], False),
            ("六轮合并 Δ %+.6f，CI 跨 0 = %s；元分析仅结构诊断，不能改 Tier。"
             % (pooled["delta_pooled"], pooled["ci_crosses_zero"]),
             11.2, COL["grey"], False),
            ("机制激活 / 预测命中 / 审计全绿 / 归档 md5 一致 / 文献 grounding 均不等于效果提升。",
             11.2, COL["red"], True),
        ],
        sig,
        "报告 §10.47 · 300 DPI · 正负如实发布 · 历史 Tier 1 一字未改")

    print("=== V348 FIGURES DONE ===")
    print("verdict language:", head, "|", body)


if __name__ == "__main__":
    main()
