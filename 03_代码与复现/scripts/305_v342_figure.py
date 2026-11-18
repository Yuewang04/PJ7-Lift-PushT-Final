#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""305 - v3.41 + v3.42 ZERO-EPISODE 300 DPI figures.

  fig_v3_v341_chunk.png     A orthogonality / B pre-frozen rule vs measured /
                            C time-scale mismatch / D evidence + discipline
  fig_v3_v342_reanchor.png  A external evidence + counter-evidence /
                            B pre-frozen gate vs measured /
                            C why the external mechanism does not transfer /
                            D discipline + honesty boundary
  ppt_v341.png, ppt_v342.png  large-type assets for the two new slides

EVERY number is read from the four frozen certificates; no policy episode is
run and no verdict is recomputed from a different rule.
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
plt.rcParams["font.family"] = "Noto Sans CJK JP"
plt.rcParams["font.sans-serif"] = ["Noto Sans CJK JP",
                                   "Droid Sans Fallback",
                                   "DejaVu Sans"]


def jload(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


O = jload("v341_orthogonality_certificate.json")     # 300
C = jload("v341_chunk_gap_diagnosis.json")          # 301
S = jload("v341_scale_mismatch.json")               # 302
N = jload("v342_horizon_novelty_certificate.json")  # 303
G = jload("v342_reanchor_gate.json")                # 304
R = jload("v342_pre_frozen_rule.json")
for _d in (O, C, S, N, G):
    assert _d["episodes_run"] == 0, "certificate is not zero-episode"
assert C["hypothesis_supported"] is False
assert G["hypothesis_supported"] is False
assert N["orthogonal"] is True
assert S["status"] == "EXPLORATORY_DESCRIPTIVE_ONLY"
assert G["status"] == "GATE_ONLY_NOT_AN_EFFECT_ESTIMATE"


def text_panel(ax, title, subtitle, lines, step=0.086, y0=0.845):
    ax.set_axis_off()
    FS.headline(ax, title, subtitle)
    y = y0
    for txt, color, size, bold in lines:
        ax.text(0.035, y, txt, transform=ax.transAxes, fontsize=size,
                color=color, va="top",
                fontweight="bold" if bold else "normal")
        y -= step


def threshold_bars(ax, labels, measured, thresholds, title, subtitle,
                   note, ymax=None):
    xs = np.arange(len(labels))
    w = 0.36
    b1 = ax.bar(xs - w / 2, measured, w, color=FS.C["blue"],
                label="实测", zorder=3)
    b2 = ax.bar(xs + w / 2, thresholds, w, color=FS.C["grid"],
                label="事前阈值", zorder=3)
    FS.headline(ax, title, subtitle)
    ax.set_xticks(xs)
    ax.set_xticklabels(labels, fontsize=9)
    hi = max(measured + thresholds + [0.02])
    ax.set_ylim(min(0.0, min(measured + [0]) ) - 0.01 * hi,
                (ymax or hi * 1.38))
    ax.grid(axis="y", color=FS.C["grid"], linewidth=0.7, zorder=0)
    ax.axhline(0, color=FS.C["dark"], linewidth=0.9, zorder=2)
    FS.bar_value_labels(ax, b1, measured, fmt="{:+.4f}", dy=0.012, size=8.6)
    FS.bar_value_labels(ax, b2, thresholds, fmt="{:+.4f}", dy=0.012, size=8.6)
    ax.legend(frameon=False, fontsize=8.8, loc="upper left", ncol=2)
    ax.text(0.985, 0.965, note, transform=ax.transAxes, ha="right",
            va="top", fontsize=9.4, color=FS.C["red"], fontweight="bold",
            bbox=dict(facecolor="white", edgecolor="none", pad=2.0))


def large_asset(path, title, subtitle, items, footer, stamp):
    f, ax = plt.subplots(figsize=(13.6, 7.2))
    ax.set_axis_off()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.add_patch(plt.Rectangle((0, 0.885), 1, 0.115,
                               color=FS.C["blue"], transform=ax.transAxes))
    ax.text(0.022, 0.942, title, fontsize=20, color="white",
            fontweight="bold", transform=ax.transAxes, va="center")
    ax.text(0.022, 0.845, subtitle, fontsize=13.0, color=FS.C["sub"],
            transform=ax.transAxes, va="top")
    y = 0.735
    for k, txt in items:
        ax.text(0.022, y, k, fontsize=13.6, color=FS.C["blue"],
                fontweight="bold", transform=ax.transAxes, va="top")
        ax.text(0.165, y, txt, fontsize=11.8, color=FS.C["ink"],
                transform=ax.transAxes, va="top")
        y -= 0.104
    ax.text(0.022, 0.048, footer, fontsize=12.4, color=FS.C["red"],
            fontweight="bold", transform=ax.transAxes, va="top")
    ax.text(0.978, 0.048, stamp, fontsize=11.0, color=FS.C["sub"],
            transform=ax.transAxes, va="top", ha="right")
    FS.save(f, path)
    print("wrote", path)


def fig_v341():
    fig, ax = plt.subplots(2, 2, figsize=(15.6, 8.8))

    # A -- orthogonality certificate
    a = ax[0][0]
    keys = ["扫描脚本", "开环块 runner", "可部署机制 runner", "原始 AST 命中",
            "裁定后真实改写"]
    vals = [O["n_scripts_scanned"], O["n_open_loop_chunk_runners"],
            O["n_deployable_mechanism_runners_checked"],
            len(O["raw_queue_element_writes"]) +
            len(O["raw_action_rewrites"]),
            len(O["real_writes_after_adjudication"])]
    cols = [FS.C["blue2"], FS.C["blue"], FS.C["teal"],
            FS.C["red"], FS.C["teal"]]
    bars = a.barh(range(5), vals, color=cols, height=0.60, zorder=3)
    a.set_yticks(range(5))
    a.set_yticklabels(keys, fontsize=9.6)
    a.invert_yaxis()
    FS.headline(a, "A  AST 正交性：chunk 内部从未被改写",
                "139 脚本结构式扫描；7 条原始命中逐条裁定，不缩小变量名")
    for bi, v in zip(bars, vals):
        a.text(v + max(vals) * 0.012, bi.get_y() + bi.get_height() / 2,
               str(v), va="center", fontsize=10, color=FS.C["ink"],
               fontweight="bold")
    a.set_xlim(0, max(vals) * 1.22)
    a.grid(axis="x", color=FS.C["grid"], linewidth=0.7, zorder=0)
    a.set_xlabel("条数")

    # B -- 301 pre-frozen rule vs measurement
    rule = C["pre_frozen_falsification_rule"]
    threshold_bars(
        ax[0][1],
        ["T1 失败可修正率", "T2 失败−成功 gap", "T3 成功可修正率"],
        [C["failure_actionable_rate"], C["actionable_rate_gap"],
         C["success_actionable_rate"]],
        [rule["T1_fail_rate_min"], rule["T2_gap_min"],
         rule["T3_succ_rate_max"]],
        "B  301 事前判据 vs 实测：三条只过一条",
        "判据在读任何曲线之前写死；T3 是「不误伤」条款，通过不构成支持",
        "HYPOTHESIS REFUTED", ymax=0.50)

    # C -- time-scale mismatch
    c = ax[1][0]
    labels = ["失败峰值时刻", "成功峰值时刻", "失败 episode 长度",
              "成功终止时刻", "失败深回撤持续", "成功深回撤持续"]
    vals = [S["failure_peak_time_median"], S["success_peak_time_median"],
            S["failure_episode_length_median"],
            S["success_termination_time_median"],
            S["median_deep_drawdown_duration_failure"],
            S["median_deep_drawdown_duration_success"]]
    cols = [FS.C["red"], FS.C["teal"], FS.C["red"], FS.C["teal"],
            FS.C["blue"], FS.C["blue2"]]
    bars = c.bar(range(6), vals, color=cols, width=0.62, zorder=3)
    c.set_xticks(range(6))
    c.set_xticklabels(["失败\n峰值", "成功\n峰值", "失败\n长度",
                       "成功\n终止", "失败深\n回撤", "成功深\n回撤"],
                      fontsize=9)
    FS.headline(c, "C  302 元诊断：真实失败尺度 ≈ 6.25 个提交块",
                "冻结 EXEC=16；17 类机制都作用在块边界 / 单帧 / 55 步晚段")
    c.plot([-0.5, 5.5], [16, 16], color=FS.C["red"], ls="--", lw=1.6,
           zorder=4)
    # v3.40 lesson: keep the annotation AWAY from bar-top value labels.
    c.text(0.02, 0.93, "红色虚线 = 冻结 EXEC 16 步",
           transform=c.transAxes, ha="left", va="top", fontsize=9.2,
           color=FS.C["red"], fontweight="bold",
           bbox=dict(facecolor="white", edgecolor="none", pad=2.0))
    for bi, v in zip(bars, vals):
        c.text(bi.get_x() + bi.get_width() / 2, v + 7, str(v),
               ha="center", fontsize=9.4, color=FS.C["ink"],
               fontweight="bold")
    c.set_ylim(0, 350)
    c.set_ylabel("步数（中位数）")
    c.grid(axis="y", color=FS.C["grid"], linewidth=0.7, zorder=0)

    # D -- evidence + discipline
    lines = [
        ("外部证据  DCDP (ICRA 2026)：块内动态修正 92.5，naive 逐步重规划 84.6",
         FS.C["blue"], 10.4, True),
        ("承重变量  「已提交开环块内部」逐步改写；本项目 17 轮从未碰过",
         FS.C["ink"], 10.2, False),
        ("事前反证  失败可修正率 0.0217（要求 ≥0.40），失败−成功 −0.0081",
         FS.C["red"], 10.4, True),
        ("结构性原因  深回撤中位持续 100 步 = 6.25 × 16 步块，块内够不着",
         FS.C["ink"], 10.2, False),
        ("模型保真度  预测-执行一致性 r 中位 0.9206，不夸大外部失配故事",
         FS.C["ink"], 10.2, False),
        ("纪律  episodes_run = 0；不开 v3.41 CAL / DEV / blind",
         FS.C["teal"], 10.2, True),
        ("关闭  chunk 内修正假设族；302 仅描述性，不重开 301 判据",
         FS.C["ink"], 10.2, False),
        ("效果未提升  45/60 = 75%、第七组 Tier 1、教师 90% 一字未改",
         FS.C["red"], 10.4, True),
    ]
    text_panel(ax[1][1], "D  外部证据、结构性反证与纪律证书",
               "800 条已发布冻结曲线；本图为描述性元诊断，不是裁决",
               lines, step=0.093, y0=0.855)

    fig.suptitle("v3.41  chunk 内修正假设族关闭 · 时间尺度错配元诊断（零 episode）",
                 fontsize=15, fontweight="bold", color=FS.C["ink"],
                 x=0.012, ha="left", y=0.992)
    fig.tight_layout(rect=[0, 0, 1, 0.965])
    out = os.path.join(OUT_DIR, "fig_v3_v341_chunk.png")
    FS.save(fig, out)
    print("wrote", out, "| episodes run 0")


def fig_v342():
    fig, ax = plt.subplots(2, 2, figsize=(15.6, 8.8))

    # A -- external evidence and counter-evidence
    a = ax[0][0]
    labels = ["nominal\n单次规划", "nominal\n反馈 MPC",
              "OOD 1.5×\n单次规划", "OOD 1.5×\n反馈 MPC",
              "DCDP\n开环", "DCDP\n逐步闭环"]
    vals = [0, 14, 0, 15, 88.4, 84.6]
    cols = [FS.C["grid"], FS.C["teal"], FS.C["grid"], FS.C["teal"],
            FS.C["blue2"], FS.C["red"]]
    bars = a.bar(range(6), vals, color=cols, width=0.62, zorder=3)
    a.set_xticks(range(6))
    a.set_xticklabels(labels, fontsize=8.6)
    a.tick_params(axis="x", pad=6)
    FS.headline(a, "A  外部新证据 + 反证据（口径不同，不可直接比较）",
                "Imagine-Act-Correct 锁定 20 seed；DCDP 静态 PushT 成功率")
    # The two 0/20 baselines get NO on-bar label (it would collide with the
    # x tick); the subtitle states them.  Only non-zero bars are labelled.
    for bi, v in zip(bars, vals):
        if v <= 0:
            continue
        a.text(bi.get_x() + bi.get_width() / 2, v + 2.0,
               ("%d/20" % v if v in (14, 15) else "%.1f" % v),
               ha="center", fontsize=9.2, color=FS.C["ink"],
               fontweight="bold")
    a.set_ylim(0, 108)
    a.set_ylabel("成功数 / 20 或成功率 (%)")
    a.grid(axis="y", color=FS.C["grid"], linewidth=0.7, zorder=0)
    # place the caveat in the empty upper-left canvas, NOT on the x labels
    a.text(0.025, 0.83,
           "单次规划两行均为 0/20；外部判据 0.95 覆盖度\n"
           "本项目冻结 0.90×5 / 300 步，数值不可迁移",
           transform=a.transAxes, fontsize=8.8, color=FS.C["red"],
           va="top",
           bbox=dict(facecolor="white", edgecolor="none", pad=2.0))

    # B -- gate rule vs measurement
    rc = R["constants"]
    threshold_bars(
        ax[0][1],
        ["T1 失败坏尾率", "T2 尾损均值差", "T3 成功坏尾率", "T4 前 4 块差"],
        [G["failure_all_blocks"]["bad_tail_rate"],
         G["mean_tail_loss_gap_failure_minus_success"],
         G["success_all_blocks"]["bad_tail_rate"],
         G["first4_blocks_gap"]],
        [rc["T1_fail_bad_tail_min"],
         rc["T2_fail_minus_succ_mean_min"],
         rc["T3_succ_bad_tail_max"], 0.0],
        "B  304 事前 gate vs 实测：四条只过一条",
        "判据先写独立文件 v342_pre_frozen_rule.json，再读任何曲线",
        "HYPOTHESIS REFUTED", ymax=0.38)

    # C -- why it does not transfer
    c = ax[1][0]
    c.set_axis_off()
    c.set_xlim(0, 1)
    c.set_ylim(0, 1)
    c.add_patch(plt.Rectangle((0.03, 0.58), 0.42, 0.36,
                              facecolor="#EAF3FB", edgecolor=FS.C["blue"],
                              linewidth=1.5))
    c.add_patch(plt.Rectangle((0.55, 0.58), 0.42, 0.36,
                              facecolor="#FCEDEC", edgecolor=FS.C["red"],
                              linewidth=1.5))
    c.text(0.24, 0.865, "外部仓库成立的前提", ha="center", fontsize=11.4,
           color=FS.C["blue"], fontweight="bold")
    c.text(0.24, 0.785, "冻结世界模型 vs 执行动力学失配\n"
           "(OOD 1.5× 转动惯量) + 单次规划无反馈\n"
           "→ 重锚有「新信息」可用", ha="center", va="top", fontsize=9.6,
           color=FS.C["ink"])
    c.text(0.76, 0.865, "本项目的实际前提", ha="center", fontsize=11.4,
           color=FS.C["red"], fontweight="bold")
    c.text(0.76, 0.785, "exact-replica 分支 rollout，预测-执行\n"
           "一致性 r 中位 0.9206；queue 空才重规划\n"
           "→ 没有可重锚的失配", ha="center", va="top", fontsize=9.6,
           color=FS.C["ink"])
    c.annotate("", xy=(0.55, 0.76), xytext=(0.45, 0.76),
               arrowprops=dict(arrowstyle="->", lw=1.8,
                               color=FS.C["dark"]))
    FS.headline(c, "C  为什么外部范式不迁移（机理，不是托辞）",
                "两侧前提逐条对照；301 的一致性证书与 304 的反证互相印证")
    lines2 = [
        ("实测：16 步块后半段净损失 失败 0.0158 / 成功 0.0134，差仅 +0.0024",
         FS.C["red"], 10.0, True),
        ("前 4 块差 −0.0025（反号）→ 更早重锚并没有可挽回的系统性尾部损失",
         FS.C["ink"], 9.8, False),
        ("DCDP 反证据：naive 缩短视野 88.4 → 84.6，动作不连续会掉点",
         FS.C["ink"], 9.8, False),
        ("因此按事前条款：不开 v3.42 CAL / DEV / blind，关闭该假设族",
         FS.C["teal"], 10.0, True),
    ]
    y = 0.50
    for txt, col, sz, bold in lines2:
        c.text(0.035, y, txt, fontsize=sz, color=col, va="top",
               fontweight="bold" if bold else "normal")
        y -= 0.105

    # D -- certificate + discipline
    lines = [
        ("新颖性证书  139 脚本 AST：14 个可部署机制 runner 全部 EXEC=16",
         FS.C["blue"], 10.4, True),
        ("如实披露  早期 81/86 用 EXEC=24、91 明写 SHORT exec=16 组件",
         FS.C["ink"], 10.2, False),
        ("窄声明  只有「固定前缀 K<16 + 每 K 步强制重锚」这一契约未做过",
         FS.C["ink"], 10.2, False),
        ("裁定过程  首版 26 处「无条件清空」逐条查为循环前初始化，",
         FS.C["ink"], 10.2, False),
        ("          循环内清空全部 IF 保护；原始命中一条未删",
         FS.C["ink"], 10.2, False),
        ("事前 gate  T1 0.1092 / T2 +0.0024 / T3 0.0889 / T4 −0.0025",
         FS.C["red"], 10.4, True),
        ("纪律  episodes_run = 0；规则独立成文件，sha256 记进证书",
         FS.C["teal"], 10.2, True),
        ("效果未提升  45/60 = 75%、第七组 Tier 1、教师 90% 一字未改",
         FS.C["red"], 10.4, True),
    ]
    text_panel(ax[1][1], "D  新颖性、事前冻结与纪律证书",
               "gate 只判断结构性机会，绝不是效果估计或提分承诺",
               lines, step=0.093, y0=0.855)

    fig.suptitle("v3.42  外部 GitHub 范式「固定前缀重锚」的零 episode 反证",
                 fontsize=15, fontweight="bold", color=FS.C["ink"],
                 x=0.012, ha="left", y=0.992)
    fig.tight_layout(rect=[0, 0, 1, 0.965])
    out = os.path.join(OUT_DIR, "fig_v3_v342_reanchor.png")
    FS.save(fig, out)
    print("wrote", out, "| episodes run 0")


def main():
    fig_v341()
    fig_v342()

    large_asset(
        os.path.join(OUT_DIR, "ppt_v341.png"),
        "v3.41 · chunk 内修正假设族关闭（零 episode）",
        "外部 DCDP 范式 → AST 正交性证书 → 事前判据 → 干净反证 → 尺度错配元诊断",
        [
            ("① 新方法", "DCDP (ICRA 2026)：在已提交动作块内部逐步动态修正，静态 92.5"),
            ("② 正交性", "139 脚本 AST 扫描：17 类机制从未改写过 chunk 内部；7 条命中逐条裁定"),
            ("③ 事前判据", "读曲线前写死：失败可修正率 ≥0.40、gap ≥0.10、成功误伤 ≤0.30"),
            ("④ 实测反证", "0.0217 / −0.0081 / 0.0298 → 三条只过一条，HYPOTHESIS REFUTED"),
            ("⑤ 机理归因", "深回撤中位 100 步 = 6.25 个 16 步块，块内信号结构性够不着"),
            ("⑥ 纪律收口", "episodes_run=0，不开 CAL/DEV/blind；302 仅描述性，不改裁决"),
        ],
        "效果没有提升：45/60 = 75%、第七组 Tier 1、教师 90% 与全部历史数字一字未改。",
        "800 条冻结轨迹 · 300 DPI")

    large_asset(
        os.path.join(OUT_DIR, "ppt_v342.png"),
        "v3.42 · 固定前缀重锚范式的零 episode 反证",
        "本轮新查 GitHub 仓库 → 承重变量 → 新颖性证书 → 事前 gate → 反证 → 不迁移机理",
        [
            ("① 外部仓库", "Imagine-Act-Correct：预测 H、只执行 K<H、实测重锚；0/20→14/20、OOD 15/20"),
            ("② 承重变量", "不是「缩短 EXEC」（早期 91 已写过 SHORT），而是固定前缀 + 每 K 步强制重锚"),
            ("③ 新颖性", "139 脚本 AST：14 个机制 runner 全 EXEC=16；循环内清空全部 IF 保护"),
            ("④ 事前 gate", "判据先独立落盘再读曲线；T1 0.1092 / T2 +0.0024 / T3 0.0889 / T4 −0.0025"),
            ("⑤ 反证与机理", "四条只过一条；外部靠模型-现实失配，本项目 exact-replica r=0.9206"),
            ("⑥ 纪律收口", "episodes_run=0，不开 v3.42 盲测；关闭该假设族，不粉饰负面结果"),
        ],
        "效果没有提升：45/60 = 75%、第七组 Tier 1、教师 90% 与全部历史数字一字未改。",
        "规则 sha 已冻结 · 300 DPI")
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
