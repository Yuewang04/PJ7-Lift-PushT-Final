#!/usr/bin/env python3
"""Generate publication-grade 450 DPI figures (fig0..fig19) from archived E1-E11 JSON evidence."""
from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from matplotlib.offsetbox import AnnotationBbox, OffsetImage
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import numpy as np
from PIL import Image

TOOLS_DIR = Path(__file__).resolve().parent
CODE_DIR = TOOLS_DIR.parent
REPO = CODE_DIR.parent
EV = REPO / "05_关键证据"
OUT_FIGS = REPO / "assets" / "pub_figs"
OUT_SCENES = REPO / "assets" / "clean_scenes"
OUT_FIGS.mkdir(parents=True, exist_ok=True)

# Swiss Gallery · Warm Alabaster Editorial Palette (high contrast even on dark bars)
INK = "#1A1B1E"
NAVY_BAR = "#2C353D"
STEEL = "#385670"
STEEL_SOFT = "#95ADC0"
TEAL = "#2A6B5C"
TEAL_SOFT = "#A6C8BE"
SLATE = "#706C64"
SAND = "#DCD7CC"
BRICK = "#B44E42"
OCHRE = "#B07C30"
GOLD = "#C89B3C"
PANEL_BG = "#FAF9F6"
GRID_COL = "#EAE6DE"

SAVE_DPI = 450

plt.rcParams.update({
    "font.sans-serif": ["Microsoft YaHei", "SimHei", "DejaVu Sans"],
    "axes.unicode_minus": True,
    "figure.facecolor": "#FFFFFF",
    "axes.facecolor": PANEL_BG,
    "axes.edgecolor": "#D8D2C7",
    "axes.linewidth": 0.9,
    "axes.titlesize": 15.8,
    "axes.titleweight": "bold",
    "axes.labelsize": 13.8,
    "axes.labelweight": "bold",
    "axes.labelcolor": INK,
    "xtick.color": "#26272B",
    "ytick.color": "#26272B",
    "xtick.labelsize": 12.6,
    "ytick.labelsize": 12.6,
    "xtick.major.size": 4.2,
    "ytick.major.size": 4.2,
    "xtick.major.width": 0.95,
    "ytick.major.width": 0.95,
    "grid.color": GRID_COL,
    "grid.linewidth": 0.80,
    "grid.linestyle": "-",
    "legend.frameon": False,
    "legend.fontsize": 12.2,
})


def wilson_err(k: int, n: int, z: float = 1.96):
    p = k / n
    den = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / den
    half = z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n) / den
    lo = max(0.0, center - half) * 100.0
    hi = min(1.0, center + half) * 100.0
    pct = p * 100.0
    return pct, max(0.0, pct - lo), max(0.0, hi - pct)


def halo_errorbar(ax, x, y, yerr=None, xerr=None, capsize=3.4):
    """Draw dual-halo errorbar (white outer stroke + ink inner stroke) so CIs never vanish on dark bars."""
    ax.errorbar(
        x, y, yerr=yerr, xerr=xerr, fmt="none",
        ecolor="#FFFFFF", elinewidth=2.9, capthick=2.6, capsize=capsize, zorder=4,
    )
    ax.errorbar(
        x, y, yerr=yerr, xerr=xerr, fmt="none",
        ecolor=INK, elinewidth=1.25, capthick=1.25, capsize=capsize, zorder=5,
    )


def style_ax(ax, grid_axis="y", x_bounds=None, y_bounds=None):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#A39E93")
    ax.spines["bottom"].set_color("#A39E93")
    if x_bounds is not None:
        ax.spines["bottom"].set_bounds(*x_bounds)
    if y_bounds is not None:
        ax.spines["left"].set_bounds(*y_bounds)
    if grid_axis:
        ax.grid(axis=grid_axis, zorder=0, alpha=0.9)
    ax.set_axisbelow(True)


def fig0_system_architecture():
    fig, ax = plt.subplots(figsize=(12.0, 6.25))
    ax.set_xlim(0, 12.8)
    ax.set_ylim(-0.36, 5.06)
    ax.axis("off")
    fig.patch.set_facecolor("#FFFFFF")

    def box(x, y, w, h, fc, ec, lw=1.3, r=0.10, ls="-"):
        p = FancyBboxPatch(
            (x, y), w, h, boxstyle=f"round,pad=0.02,rounding_size={r}",
            facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls, zorder=2,
        )
        ax.add_patch(p)
        return p

    def arrow(x1, y1, x2, y2, col=INK, lw=1.7):
        ax.add_patch(
            FancyArrowPatch(
                (x1, y1), (x2, y2),
                arrowstyle="-|>,head_length=6.8,head_width=4.0",
                color=col, linewidth=lw, zorder=5,
            )
        )

    # Stage 1: Unified MuJoCo + robosuite Environment
    box(0.14, 0.44, 3.12, 4.04, "#F6F4EF", INK, lw=1.5)
    ax.text(1.70, 4.21, "1. 统一物理仿真栈", ha="center", va="center", fontsize=15.0, fontweight="bold", color=INK, zorder=4)
    ax.text(1.70, 3.87, "robosuite 1.5.2 + MuJoCo 3.3.7", ha="center", va="center", fontsize=11.6, color=STEEL, fontweight="bold", zorder=4)

    for img_name, cx, lbl in [
        ("lift_s1.png", 0.90, "主视角 (84×84)\nAgentview"),
        ("lift_wrist.png", 2.50, "腕部视角 (84×84)\nWrist"),
    ]:
        im = Image.open(OUT_SCENES / img_name).resize((500, 400), Image.Resampling.LANCZOS)
        oi = OffsetImage(np.asarray(im), zoom=0.132)
        ab = AnnotationBbox(oi, (cx, 3.00), frameon=True, pad=0.05, bboxprops=dict(edgecolor="#706C64", linewidth=1.1))
        ax.add_artist(ab)
        ax.text(cx, 2.24, lbl, ha="center", va="top", fontsize=10.8, fontweight="bold", color=INK, zorder=4)

    box(0.28, 0.56, 2.84, 1.00, "#FFFFFF", "#D8D2C7", lw=1.0, r=0.07)
    ax.text(1.70, 1.32, "共享硬件与控制接口", ha="center", va="center", fontsize=12.2, fontweight="bold", color=INK, zorder=4)
    ax.text(1.70, 0.87, "Franka Panda · 20 Hz OSC_POSE\nLift / PushT / TwoArm", ha="center", va="center", fontsize=11.2, color="#3E3C38", zorder=4)

    # External Read-Only Evaluator Badge
    box(0.14, 4.58, 3.12, 0.40, "#EFECE5", "#706C64", lw=1.0, r=0.06)
    ax.text(1.70, 4.78, "独立裁判（仅计判据，策略不可读）", ha="center", va="center", fontsize=11.2, fontweight="bold", color=INK, zorder=4)

    # Stage 2: ZeroOracleEnvProxy Firewall
    box(3.46, 0.44, 1.72, 4.04, "#F9F1EF", BRICK, lw=1.5, ls="--")
    ax.text(4.32, 4.16, "2. 零特权隔离", ha="center", va="center", fontsize=14.0, fontweight="bold", color=BRICK, zorder=4)
    ax.text(4.32, 3.80, "ZeroOracleProxy", ha="center", va="center", fontsize=11.4, fontweight="bold", color=INK, zorder=4)

    box(3.56, 2.40, 1.52, 1.14, "#FFFFFF", TEAL, lw=1.1, r=0.06)
    ax.text(4.32, 3.28, "允许通过", ha="center", va="center", fontsize=12.4, fontweight="bold", color=TEAL, zorder=4)
    ax.text(4.32, 2.75, "双目 RGB 图像\n16D 本体状态", ha="center", va="center", fontsize=11.4, color=INK, zorder=4)

    box(3.56, 0.66, 1.52, 1.48, "#FFFFFF", BRICK, lw=1.1, r=0.06)
    ax.text(4.32, 1.88, "物理阻断", ha="center", va="center", fontsize=12.4, fontweight="bold", color=BRICK, zorder=4)
    ax.text(4.32, 1.18, "env.sim\ncube_pos\ncoverage()", ha="center", va="center", fontsize=11.4, fontweight="bold", color=BRICK, zorder=4)

    arrow(3.28, 3.00, 3.45, 3.00, INK, 1.9)
    arrow(5.20, 3.00, 5.40, 3.00, TEAL, 1.9)

    # Stage 3: CoordConv-ACT Policy Architecture
    box(5.42, 0.44, 7.24, 4.04, "#F1F6F4", TEAL, lw=1.5)
    ax.text(9.04, 4.20, "3. 纯视觉策略架构：8 通道 CoordConv-ACT（零外部预训练）",
            ha="center", va="center", fontsize=14.6, fontweight="bold", color=INK, zorder=4)

    # 3a
    box(5.56, 2.26, 1.94, 1.58, "#FFFFFF", STEEL, lw=1.2, r=0.07)
    ax.text(6.53, 3.56, "多通道视觉输入", ha="center", va="center", fontsize=12.6, fontweight="bold", color=STEEL, zorder=4)
    ax.text(6.53, 2.84, "双目 RGB (6ch)\n+ CoordGrid (2ch)\n= 8×84×84 张量", ha="center", va="center", fontsize=11.4, color=INK, zorder=4)

    box(5.56, 0.60, 1.94, 1.40, "#FFFFFF", OCHRE, lw=1.2, r=0.07)
    ax.text(6.53, 1.74, "训练期朗伯换色", ha="center", va="center", fontsize=12.6, fontweight="bold", color=OCHRE, zorder=4)
    ax.text(6.53, 1.08, "28% 原生红\n56% 光照对齐 HSV\n16% 亮度灰度", ha="center", va="center", fontsize=11.4, color=INK, zorder=4)

    # 3b
    box(7.72, 2.26, 2.34, 1.58, "#FFFFFF", TEAL, lw=1.2, r=0.07)
    ax.text(8.89, 3.56, "轻卷积视觉编码器", ha="center", va="center", fontsize=12.6, fontweight="bold", color=TEAL, zorder=4)
    ax.text(8.89, 2.84, "4 层卷积保留 6×6\n36 视觉 + 16D 本体\nCVAE (推理 $z=0$)",
            ha="center", va="center", fontsize=11.4, color=INK, zorder=4)

    box(7.72, 0.60, 2.34, 1.40, "#FFFFFF", INK, lw=1.2, r=0.07)
    ax.text(8.89, 1.74, "Transformer 编解码", ha="center", va="center", fontsize=12.6, fontweight="bold", color=INK, zorder=4)
    ax.text(8.89, 1.08, "4 层 Enc + 4 层 Dec\n32 动作 Query\n权值 EMA (0.996)", ha="center", va="center", fontsize=11.4, color=INK, zorder=4)

    # 3c
    box(10.34, 0.60, 2.18, 3.24, "#FFFFFF", TEAL, lw=1.4, r=0.07)
    ax.text(11.43, 3.55, "动作块与时序集成", ha="center", va="center", fontsize=12.6, fontweight="bold", color=TEAL, zorder=4)
    ax.text(11.43, 2.66, "输出 32 步动作块\n(7-DoF 末端+夹爪)\n指数时序集成:\n$w_k = e^{-0.025k}$",
            ha="center", va="center", fontsize=11.4, color=INK, zorder=4)
    box(10.46, 0.74, 1.94, 1.06, "#EAF3F0", TEAL, lw=1.1, r=0.06)
    ax.text(11.43, 1.27, "7.58M 参数\n8.03 ms (125 Hz)\n四色均 92.0%",
            ha="center", va="center", fontsize=11.5, fontweight="bold", color=INK, zorder=4)

    arrow(7.52, 3.04, 7.70, 3.04, STEEL, 1.6)
    arrow(6.53, 2.02, 6.53, 2.24, OCHRE, 1.5)
    arrow(8.89, 2.24, 8.89, 2.02, INK, 1.6)
    ax.plot([10.08, 10.20, 10.20], [1.30, 1.30, 2.52], color=TEAL, linewidth=1.7, zorder=5)
    arrow(10.20, 2.52, 10.33, 2.52, TEAL, 1.7)

    ax.plot([11.43, 11.43, 1.70], [0.42, -0.04, -0.04], color=SLATE, linewidth=1.7, zorder=4)
    ax.add_patch(FancyArrowPatch((1.70, -0.04), (1.70, 0.42), arrowstyle="-|>", mutation_scale=15, color=SLATE, linewidth=1.7, zorder=5))
    ax.text(6.55, -0.04, "  闭环动作 $a_t$（20 Hz OSC_POSE 增量）反馈至统一仿真栈执行下一物理步  ",
            ha="center", va="center", fontsize=12.4, color="#26272B", fontweight="bold", zorder=6,
            bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=2.5))

    fig.tight_layout(pad=0.3)
    fig.savefig(OUT_FIGS / "fig0_system_architecture.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def fig1_lift_progression_and_democount():
    dc = json.loads((EV / "ext_democount_20v50.json").read_text(encoding="utf-8"))
    call20_pts = [r["k"] / r["n"] * 100 for r in dc["runs"] if r["mode"] == "call" and r["n_demo"] == 20]
    call50_pts = [r["k"] / r["n"] * 100 for r in dc["runs"] if r["mode"] == "call" and r["n_demo"] == 50]
    aug20_pts = [r["k"] / r["n"] * 100 for r in dc["runs"] if r["mode"] == "aug" and r["n_demo"] == 20]
    aug50_pts = [r["k"] / r["n"] * 100 for r in dc["runs"] if r["mode"] == "aug" and r["n_demo"] == 50]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 5.1), gridspec_kw={"width_ratios": [1.32, 1.0]})

    stages = ["单视角 RGB\n基线 ACT", "单目 3D\n几何估计", "抓取状态\n锁存机制", "标定残差\n多项式修正", "双视角 16K\n最终策略"]
    ks = [1, 5, 16, 18, 20]
    steps = [137.0, 60.6, 58.0, 52.3, 43.9]
    pcts, lo_e, hi_e = zip(*[wilson_err(k, 20) for k in ks])
    colors = [SAND, "#C5BFB4", STEEL_SOFT, STEEL, TEAL]

    x = np.arange(len(stages))
    bars = ax1.bar(x, pcts, width=0.55, color=colors, edgecolor="#FFFFFF", linewidth=1.0, zorder=3)
    halo_errorbar(ax1, x, pcts, yerr=[lo_e, hi_e], capsize=3.5)

    for b, p, hi, st in zip(bars, pcts, hi_e, steps):
        cx = b.get_x() + b.get_width() / 2
        if p < 50:
            ax1.text(cx, p + hi + 2.2, f"{p:.0f}%\n({st:.1f} 步)", ha="center", va="bottom", fontsize=12.3, fontweight="bold", color=INK)
        else:
            ax1.text(cx, p + hi + 2.2, f"{p:.0f}%", ha="center", va="bottom", fontsize=13.4, fontweight="bold", color=TEAL if p == 100 else INK)
            ax1.text(cx, 19.0, f"{st:.1f} 步", ha="center", va="center", fontsize=11.6, color="#FFFFFF" if p >= 90 else INK, fontweight="bold", zorder=6)

    style_ax(ax1, y_bounds=(0, 100))
    ax1.set_xticks(x)
    ax1.set_xticklabels(stages, fontsize=12.3)
    ax1.set_ylim(0, 126)
    ax1.set_yticks([0, 20, 40, 60, 80, 100])
    ax1.set_ylabel("固定测试集成功率 (%) · Wilson 95% CI")
    ax1.set_title("A. 必做 Lift 策略演进（固定 20 初态，n = 20）", color=INK, pad=11)

    labels = ["纯视觉可部署分支\n(state_call, 3 种子)", "含位置真值特权对照\n(state_aug, 2~3 种子)"]
    v20 = [np.mean(call20_pts), np.mean(aug20_pts)]
    v50 = [np.mean(call50_pts), np.mean(aug50_pts)]
    x2 = np.arange(len(labels))
    w = 0.30
    ax2.bar(x2 - w / 2, v20, width=w, color=STEEL_SOFT, edgecolor="#FFFFFF", linewidth=1.0, label="20 条示范", zorder=3)
    ax2.bar(x2 + w / 2, v50, width=w, color=NAVY_BAR, edgecolor="#FFFFFF", linewidth=1.0, label="50 条示范", zorder=3)

    dot_groups = [
        (x2[0] - w / 2, call20_pts, STEEL, v20[0], ""),
        (x2[0] + w / 2, call50_pts, TEAL, v50[0], ""),
        (x2[1] - w / 2 - 0.05, aug20_pts, STEEL, v20[1], "\n(n=2)"),
        (x2[1] + w / 2 + 0.04, aug50_pts, BRICK, v50[1], ""),
    ]
    for cx, pts, dcol, mean_val, tag in dot_groups:
        jitter = np.linspace(-0.055, 0.055, len(pts))
        ax2.scatter(cx + jitter, pts, s=38, color="#FFFFFF", edgecolors=dcol, linewidth=1.6, zorder=5)
        y_lbl = max(mean_val, max(pts)) + 5.2
        ax2.text(cx, y_lbl, f"{mean_val:.1f}%{tag}", ha="center", va="bottom", fontsize=12.0, fontweight="bold", color=INK)

    ax2.annotate("+23.3 pp\n(3 种子一致上升)", xy=(x2[0] + w / 2, 96.5), xytext=(x2[0] - 0.02, 117.0),
                 ha="center", fontsize=12.0, fontweight="bold", color=TEAL,
                 arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.2))
    ax2.annotate("跨种子极差 45 pp\n(55% ~ 100%)", xy=(x2[1] + w / 2 - 0.05, 55.0), xytext=(0.54, 34.0),
                 ha="center", va="center", fontsize=11.6, color=BRICK, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.32", facecolor="#FFFFFF", edgecolor=BRICK, lw=1.0),
                 arrowprops=dict(arrowstyle="->", color=BRICK, lw=1.1, connectionstyle="arc3,rad=0.12"), zorder=6)

    style_ax(ax2, y_bounds=(0, 100))
    ax2.set_xticks(x2)
    ax2.set_xticklabels(labels, fontsize=12.3)
    ax2.set_ylim(0, 148)
    ax2.set_yticks([0, 20, 40, 60, 80, 100])
    ax2.set_ylabel("未见种子带成功率 (%) · 空心点为单种子实测")
    ax2.set_title("B. 示范数量 20 vs 50 对照（未见带 9500–9519）", color=INK, pad=11)
    ax2.legend(loc="upper right", ncol=2, bbox_to_anchor=(1.0, 1.01))

    fig.tight_layout(w_pad=2.4)
    fig.savefig(OUT_FIGS / "fig1_lift_progression_and_democount.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def fig2_pusht_progression_and_zero_reset():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 5.1), gridspec_kw={"width_ratios": [1.22, 1.0]})

    # Panel A: Discrete bars + dual-halo Wilson 95% CI + dashed step trendline
    stages = ["同栈基线\n(4K 步)", "延长训练\n(12K 步)", "60 条示范\n(24K 步)", "成功即终止\n(48K 步)", "时序帧栈\n(H=2, 48K)"]
    ks = [4, 7, 13, 18, 19]
    pcts, lo_e, hi_e = zip(*[wilson_err(k, 20) for k in ks])
    x = np.arange(len(stages))
    b_cols = [SAND, "#C5BFB4", STEEL_SOFT, STEEL, TEAL]

    bars1 = ax1.bar(x, pcts, width=0.52, color=b_cols, edgecolor="#FFFFFF", linewidth=1.0, zorder=3)
    ax1.plot(x, pcts, color=INK, linestyle="--", linewidth=1.1, alpha=0.55, zorder=3)
    halo_errorbar(ax1, x, pcts, yerr=[lo_e, hi_e], capsize=3.4)
    ax1.axhline(80.0, color=TEAL, linestyle=":", linewidth=1.35, zorder=2)
    ax1.text(0.02, 82.0, "选做参考线 80%", color=TEAL, fontsize=12.1, fontweight="bold")
    for b, r, hi in zip(bars1, pcts, hi_e):
        ax1.text(b.get_x() + b.get_width() / 2, r + hi + 2.2, f"{r:.0f}%",
                 ha="center", va="bottom", fontsize=13.2, fontweight="bold", color=TEAL if r == 95 else INK)

    style_ax(ax1, y_bounds=(0, 100))
    ax1.set_xticks(x)
    ax1.set_xticklabels(stages, fontsize=12.2)
    ax1.set_ylim(0, 122)
    ax1.set_yticks([0, 20, 40, 60, 80, 100])
    ax1.set_ylabel("固定测试集成功率 (%) · Wilson 95% CI")
    ax1.set_title("A. 统一仿真栈 PushT 策略演进（固定 20 初态）", color=INK, pad=11)

    # Panel B: Zero-reset vs Multi-reset union with lighter navy + halo CI
    cats = ["固定集\n单回合\n(n=20)", "未见基线\n单回合\n(n=200)", "视觉刹车\n单回合\n(n=200)", "新带集成\n3 种子\n(n=100)", "重试并集\n对照\n(n=200)"]
    kn = [(19, 20), (176, 200), (178, 200), (87, 100), (196, 200)]
    p2, lo2, hi2 = zip(*[wilson_err(k, n) for k, n in kn])
    cols = [NAVY_BAR, STEEL, TEAL, STEEL_SOFT, SAND]
    x2 = np.arange(len(cats))
    bars = ax2.bar(x2, p2, width=0.54, color=cols, edgecolor="#FFFFFF", linewidth=1.0, zorder=3)
    halo_errorbar(ax2, x2, p2, yerr=[lo2, hi2], capsize=3.2)
    for b, v, hi in zip(bars, p2, hi2):
        ax2.text(b.get_x() + b.get_width() / 2, v + hi + 2.0, f"{v:.1f}%" if v % 1 else f"{v:.0f}%",
                 ha="center", va="bottom", fontsize=12.2, fontweight="bold", color=INK)
    ax2.axvline(3.5, color="#A39E93", linestyle="--", linewidth=1.0)
    ax2.text(1.5, 116, "严格单回合 · 零重置", ha="center", fontsize=12.0, fontweight="bold", color=TEAL)
    ax2.text(4.12, 116, "非单局口径", ha="center", fontsize=11.4, color=SLATE)
    style_ax(ax2, y_bounds=(0, 100))
    ax2.set_xticks(x2)
    ax2.set_xticklabels(cats, fontsize=11.2)
    ax2.set_xlim(-0.55, 4.68)
    ax2.set_ylim(0, 126)
    ax2.set_yticks([0, 20, 40, 60, 80, 100])
    ax2.set_ylabel("闭环成功率 (%) · Wilson 95% CI")
    ax2.set_title("B. PushT 严格零重置与多回合重置并集区分", color=INK, pad=11)

    fig.tight_layout(w_pad=2.4)
    fig.savefig(OUT_FIGS / "fig2_pusht_progression_and_zero_reset.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def fig3_color_invariance_v3():
    v3 = json.loads((EV / "ext_lift_color_v3_coord_3seed.json").read_text(encoding="utf-8"))["summary_50"]
    v2 = json.loads((EV / "ext_lift_color_v2_3seed.json").read_text(encoding="utf-8"))["summary_by_color"]

    colors_cn = ["原生红块\n(域内)", "未见蓝块\n(OOD)", "未见绿块\n(OOD)", "未见黄块\n(OOD)"]
    keys = ["red", "blue", "green", "yellow"]

    v456_vals = [99.0, 0.0, 0.0, 0.0]
    v2_means = [v2[k]["mean_rate"] * 100 for k in keys]
    v2_stds = [v2[k]["std_rate"] * 100 for k in keys]
    v3_means = [v3[k]["mean_rate"] * 100 for k in keys]
    v3_stds = [v3[k]["std_rate"] * 100 for k in keys]

    fig, ax = plt.subplots(figsize=(11.4, 5.2))
    x = np.arange(len(keys))
    w = 0.25
    b0 = ax.bar(x - w, v456_vals, width=w, color=SAND, edgecolor="#FFFFFF", label="红色分割策略 (v456)", zorder=3)
    b1 = ax.bar(x, v2_means, width=w, color=STEEL_SOFT, edgecolor="#FFFFFF", label="对象换色 + EMA v2 (3 种子)", zorder=3)
    halo_errorbar(ax, x, v2_means, yerr=v2_stds, capsize=3.0)
    b2 = ax.bar(x + w, v3_means, width=w, color=TEAL, edgecolor="#FFFFFF", label="CoordConv-ACT v3 (8 通道 + 朗伯匹配, 3 种子)", zorder=3)
    halo_errorbar(ax, x + w - 0.052, v3_means, yerr=v3_stds, capsize=3.0)

    v3_max_pts = []
    for i, k in enumerate(keys):
        s_pts = [v3[k]["per_seed_n_ok"][s] / 50.0 * 100.0 for s in ("1111", "2222", "3333")]
        v3_max_pts.append(max(s_pts))
        offsets = np.array([0.025, 0.055, 0.085])
        ax.scatter(x[i] + w + offsets, s_pts, s=30, color="#FFFFFF", edgecolors=INK, linewidth=1.35, zorder=6)

    for idx_b, (b, v) in enumerate(zip(b0, v456_vals)):
        lbl = f"{v:.0f}%\n(单种子 n=100)" if idx_b == 0 else f"{v:.0f}%"
        ax.text(b.get_x() + b.get_width() / 2, v + 2.2, lbl,
                ha="center", va="bottom", fontsize=11.4 if idx_b == 0 else 10.4,
                color=BRICK if v == 0 else SLATE, fontweight="bold")
    for b, m, s in zip(b1, v2_means, v2_stds):
        ax.text(b.get_x() + b.get_width() / 2, m + s + 2.4, f"{m:.1f}%", ha="center", va="bottom", fontsize=12.1, color=STEEL)
    for b, m, s, mp in zip(b2, v3_means, v3_stds, v3_max_pts):
        ax.text(b.get_x() + b.get_width() / 2, max(m + s, mp) + 2.8, f"{m:.1f}%", ha="center", va="bottom", fontsize=12.6, fontweight="bold", color=INK)

    style_ax(ax, y_bounds=(0, 100))
    ax.set_xticks(x)
    ax.set_xticklabels(colors_cn, fontsize=13.2)
    ax.set_ylim(0, 138)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_ylabel("3 种子未见初态成功率 (%) · 空心点为单种子值")
    ax.set_title("纯视觉零颜色分割泛化：CoordConv-ACT v3 四色均达 91.3%–94.0%（552/600, std ≤ 3.5%）", color=INK, pad=13)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.01), ncol=3)
    fig.tight_layout()
    fig.savefig(OUT_FIGS / "fig3_color_invariance_v3.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def fig4_arch_benchmark_7models():
    d7 = json.loads((EV / "ext_lift_arch_benchmark_7models.json").read_text(encoding="utf-8"))["models"]
    dp = json.loads((EV / "ext_lift_representation_probe_7models.json").read_text(encoding="utf-8"))["models"]

    order = [
        ("coordconv_act_v3", "CoordConv-ACT (本文)"),
        ("resnet18_act", "ResNet18-ACT (GN)"),
        ("flow_matching", "Flow Matching (ODE-6)"),
        ("diffusion_unet", "Diffusion Policy (DDIM)"),
        ("bc_spatial_mlp", "BC-SpatialMLP (单步)"),
        ("vit_act", "ViT-ACT (12×12 Patch)"),
        ("bc_lstm_gmm", "BC-LSTM-GMM"),
    ]

    names = [lbl for _, lbl in order]
    ks = [d7[k]["total_ok_200"] for k, _ in order]
    totals, lo_e, hi_e = zip(*[wilson_err(k, 200) for k in ks])
    params = [dp[k]["efficiency"]["params_m"] for k, _ in order]
    lat = [dp[k]["efficiency"]["amortized_step_ms"] for k, _ in order]
    mat = np.array([[d7[k]["per_color"][c]["n_ok_50"] / 50 * 100 for c in ("red", "blue", "green", "yellow")] for k, _ in order])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 5.5), gridspec_kw={"width_ratios": [1.42, 1.02]})

    y = np.arange(len(order))
    bar_cols = [TEAL] + [STEEL] * 2 + [STEEL_SOFT] + [SAND] * 3
    bars = ax1.barh(y, totals, height=0.58, color=bar_cols, edgecolor="#FFFFFF", linewidth=1.0, zorder=3)
    halo_errorbar(ax1, totals, y, xerr=[lo_e, hi_e], capsize=2.8)
    ax1.invert_yaxis()
    for i, (b, t, hi, pm, ms) in enumerate(zip(bars, totals, hi_e, params, lat)):
        ax1.text(t + hi + 1.8, b.get_y() + b.get_height() / 2,
                 f"{t:.1f}% ({pm:.1f}M · {ms:.1f}ms)",
                 va="center", ha="left", fontsize=11.8,
                 fontweight="bold" if i == 0 else "normal",
                 color=TEAL if i == 0 else INK)
    style_ax(ax1, grid_axis="x", x_bounds=(0, 100))
    ax1.set_yticks(y)
    ax1.set_yticklabels(names, fontsize=12.4, fontweight="bold")
    ax1.set_xlim(0, 168)
    ax1.set_xticks([0, 20, 40, 60, 80, 100])
    ax1.set_xlabel("四色总均成功率 (%, n = 200 · Wilson 95% CI)")
    ax1.set_title("A. 七大模仿学习架构受控横评（总 1,400 局）", color=INK, pad=12)

    im = ax2.imshow(mat, cmap="YlGnBu", vmin=15, vmax=96, aspect="auto")
    ax2.set_xticks(np.arange(4))
    ax2.set_xticklabels(["原生红", "未见蓝", "未见绿", "未见黄"], fontsize=12.6, fontweight="bold")
    ax2.set_yticks(y)
    ax2.set_yticklabels([n.split(" (")[0] for n in names], fontsize=12.2)
    ax2.set_xticks(np.arange(-0.5, 4, 1), minor=True)
    ax2.set_yticks(np.arange(-0.5, 7, 1), minor=True)
    ax2.grid(which="minor", color="#FFFFFF", linestyle="-", linewidth=2.2)
    ax2.tick_params(which="minor", bottom=False, left=False)
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            val = mat[i, j]
            ax2.text(j, i, f"{val:.0f}%", ha="center", va="center", fontsize=12.8, fontweight="bold",
                     color="#FFFFFF" if val >= 62 else INK)
    # High-contrast double highlight frame (white inner + bright gold outer) with extra y margin
    ax2.set_ylim(6.58, -0.66)
    ax2.add_patch(mpatches.Rectangle((-0.47, -0.47), 3.94, 0.94, fill=False, edgecolor="#FFFFFF", linewidth=3.4, zorder=5))
    ax2.add_patch(mpatches.Rectangle((-0.47, -0.47), 3.94, 0.94, fill=False, edgecolor=GOLD, linewidth=1.8, zorder=6))
    for spine in ax2.spines.values():
        spine.set_visible(False)
    cbar = fig.colorbar(im, ax=ax2, fraction=0.042, pad=0.03)
    cbar.ax.tick_params(labelsize=10.0)
    cbar.outline.set_visible(False)
    ax2.set_title("B. 各颜色细分成功率矩阵 (%)", color=INK, pad=12)

    fig.tight_layout(w_pad=2.8)
    fig.savefig(OUT_FIGS / "fig4_arch_benchmark_7models.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def fig5_mechanistic_probe_and_failures():
    d7 = json.loads((EV / "ext_lift_arch_benchmark_7models.json").read_text(encoding="utf-8"))["models"]
    dp = json.loads((EV / "ext_lift_representation_probe_7models.json").read_text(encoding="utf-8"))

    order = [
        ("coordconv_act_v3", "CoordConv-ACT (本文)"),
        ("resnet18_act", "ResNet18-ACT"),
        ("flow_matching", "Flow Matching"),
        ("diffusion_unet", "Diffusion Policy"),
        ("bc_spatial_mlp", "BC-SpatialMLP"),
        ("vit_act", "ViT-ACT"),
        ("bc_lstm_gmm", "BC-LSTM-GMM"),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 5.3), gridspec_kw={"width_ratios": [1.05, 1.15]})

    # Panel A: Neutral/teal-navy palette so brick & ochre stay strictly bound to failure modes in Panel B!
    errs = np.array([dp["models"][k]["linear_probe_3d_cube"]["ood_mean_mm"] for k, _ in order])
    ood_succs = np.array([d7[k]["ood_mean_50"] * 100 for k, _ in order])
    p_cols = [TEAL, NAVY_BAR, STEEL, "#52728C", SLATE, "#7E868C", "#3E3C38"]

    slope, intercept = np.polyfit(errs, ood_succs, 1)
    xs_line = np.linspace(2.0, 22.5, 100)
    ys_line = slope * xs_line + intercept
    resid = ood_succs - (slope * errs + intercept)
    s_err = np.sqrt(np.sum(resid ** 2) / (len(errs) - 2))
    se_band = s_err * np.sqrt(1.0 / len(errs) + (xs_line - errs.mean()) ** 2 / np.sum((errs - errs.mean()) ** 2))
    ax1.fill_between(xs_line, np.clip(ys_line - se_band, 0, 108), np.clip(ys_line + se_band, 0, 108),
                     color=STEEL_SOFT, alpha=0.18, zorder=1)
    ax1.plot(xs_line, ys_line, color=SLATE, linestyle="--", linewidth=1.35, zorder=2)

    label_pos = {
        "coordconv_act_v3": (2.2, 98.5, "left", "bottom", True),
        "resnet18_act": (7.8, 82.0, "left", "center", False),
        "flow_matching": (2.0, 58.0, "left", "top", True),
        "diffusion_unet": (11.5, 63.0, "left", "bottom", False),
        "bc_spatial_mlp": (2.3, 19.5, "left", "bottom", True),
        "vit_act": (10.8, 28.5, "left", "top", True),
        "bc_lstm_gmm": (19.0, 37.5, "center", "bottom", True),
    }
    for (k, lbl), ex, sy, c in zip(order, errs, ood_succs, p_cols):
        ax1.scatter(ex, sy, s=118 if k == "coordconv_act_v3" else 84, color=c, edgecolors="#FFFFFF", linewidth=1.5, zorder=4)
        tx, ty, ha_al, va_al, use_arrow = label_pos[k]
        kw = dict(arrowprops=dict(arrowstyle="-", color="#A39E93", lw=0.85)) if use_arrow else {}
        if k == "flow_matching":
            kw["bbox"] = dict(boxstyle="round,pad=0.14", facecolor="#FFFFFF", edgecolor="none", alpha=0.85)
        ax1.annotate(f"{lbl}\n({ex:.1f} mm)", (ex, sy), xytext=(tx, ty), textcoords="data",
                     ha=ha_al, va=va_al, fontsize=11.6,
                     fontweight="bold" if k == "coordconv_act_v3" else "normal",
                     color=TEAL if k == "coordconv_act_v3" else INK, zorder=6, **kw)

    r_val = dp["pearson_r_ood_probe_mm_vs_succ_pct"]
    ax1.text(0.96, 0.94, f"Pearson $r = \u2212{abs(r_val):.4f}$\n(Spearman $\\rho = \u22120.7857$)",
             transform=ax1.transAxes, ha="right", va="top", fontsize=12.2, fontweight="bold",
             color=INK, bbox=dict(boxstyle="round,pad=0.35", facecolor="#FFFFFF", edgecolor="#D8D2C7"))
    style_ax(ax1, grid_axis="both", y_bounds=(0, 100))
    ax1.set_xlim(1.6, 24.4)
    ax1.set_ylim(0, 118)
    ax1.set_yticks([0, 20, 40, 60, 80, 100])
    ax1.set_xlabel("冻结编码器 OOD 3D 定位探针误差 (mm ↓)")
    ax1.set_ylabel("OOD 三色闭环成功率 (% ↑)")
    ax1.set_title("A. 视觉表征 3D 定位误差与闭环成功率关系", color=INK, pad=11)

    y = np.arange(len(order))
    f1 = np.array([d7[k]["failure_taxonomy_200"]["F1_reach_miss"] for k, _ in order])
    f2 = np.array([d7[k]["failure_taxonomy_200"]["F2_grasp_slip"] for k, _ in order])
    f3 = np.array([d7[k]["failure_taxonomy_200"]["F3_lift_short"] for k, _ in order])

    ax2.barh(y, f1, height=0.56, color=BRICK, edgecolor="#FFFFFF", linewidth=0.7, label="接近偏离（未触达方块）", zorder=3)
    ax2.barh(y, f2, left=f1, height=0.56, color=OCHRE, edgecolor="#FFFFFF", linewidth=0.7, label="抓取滑脱（触达未锁稳）", zorder=3)
    ax2.barh(y, f3, left=f1 + f2, height=0.56, color=SAND, edgecolor="#FFFFFF", linewidth=0.7, label="抬升不足（高度未达标）", zorder=3)
    ax2.invert_yaxis()
    for i, (a, b, c) in enumerate(zip(f1, f2, f3)):
        tot = a + b + c
        ax2.text(tot + 2.5, i, f"失败 {tot} 局", va="center", ha="left", fontsize=12.0, color=INK)
        if a >= 9:
            ax2.text(a / 2, i, f"{a}", va="center", ha="center", fontsize=11.4, color="#FFFFFF", fontweight="bold")
        if b >= 12:
            ax2.text(a + b / 2, i, f"{b}", va="center", ha="center", fontsize=11.4, color="#FFFFFF", fontweight="bold")
        if c >= 9:
            ax2.text(a + b + c / 2, i, f"{c}", va="center", ha="center", fontsize=11.4, color=INK, fontweight="bold")
    style_ax(ax2, grid_axis="x")
    ax2.set_yticks(y)
    ax2.set_yticklabels([lbl.split(" (")[0] for _, lbl in order], fontsize=12.3)
    ax2.set_xlim(0, 188)
    ax2.set_xlabel("200 局盲测中的失败局数拆分")
    ax2.set_title("B. 失败机理三分类统计", color=INK, pad=11)
    ax2.legend(loc="upper right", frameon=True, facecolor="#FFFFFF", edgecolor="#EAE6DE")

    fig.tight_layout(w_pad=2.2)
    fig.savefig(OUT_FIGS / "fig5_mechanistic_probe_and_failures.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def fig6_pusht_cross_paradigm():
    pt = json.loads((EV / "ext_pusht_arch_compare_100.json").read_text(encoding="utf-8"))["paradigms"]
    labels = ["Temporal-ACT\n+视觉刹车\n(本文)", "Temporal-ACT\n(基线)", "Flow\nMatching\n(ODE-6)", "Diffusion\nPolicy\n(DDIM-10)"]
    ks = [
        pt["temporal_act_v448"]["vis_brake_71300_100"]["n_ok"],
        pt["temporal_act_v448"]["standalone_71300_100"]["n_ok"],
        pt["flow_matching"]["standalone_71300_100"]["n_ok"],
        pt["diffusion_unet"]["standalone_71300_100"]["n_ok"],
    ]
    pcts, lo_e, hi_e = zip(*[wilson_err(k, 100) for k in ks])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.9), gridspec_kw={"width_ratios": [1.26, 1.05]})
    x = np.arange(len(labels))
    cols = [TEAL, STEEL, STEEL_SOFT, BRICK]
    bars = ax1.bar(x, pcts, width=0.52, color=cols, edgecolor="#FFFFFF", linewidth=1.0, zorder=3)
    halo_errorbar(ax1, x, pcts, yerr=[lo_e, hi_e], capsize=3.2)
    for b, s, hi in zip(bars, pcts, hi_e):
        ax1.text(b.get_x() + b.get_width() / 2, s + hi + 2.0, f"{s:.0f}%", ha="center", va="bottom", fontsize=13.4, fontweight="bold", color=INK)
    style_ax(ax1, y_bounds=(0, 100))
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=11.6, fontweight="bold")
    ax1.set_ylim(0, 118)
    ax1.set_yticks([0, 20, 40, 60, 80, 100])
    ax1.set_ylabel("单回合零重置成功率 (%, n = 100 · Wilson CI)")
    ax1.set_title("A. PushT 跨生成范式零重置对比（未见 100 局）", color=INK, pad=11)

    # Consistent ordering and consistent colors matching Panel A!
    p_labels = ["Temporal-ACT\n(基线 4.6 ms)", "Flow Matching\n(OT-CFM ODE-6)", "Diffusion Policy\n(DDIM-10)"]
    p_ms = [4.62, 13.40, 12.19]
    p_cols = [STEEL, STEEL_SOFT, BRICK]
    p_notes = ["4.62 ms  (216 Hz)", "13.40 ms  (75 Hz · 2.9× 慢)", "12.19 ms  (82 Hz · 2.6× 慢)"]
    y2 = np.arange(len(p_labels))
    b2 = ax2.barh(y2, p_ms, height=0.46, color=p_cols, edgecolor="#FFFFFF", zorder=3)
    ax2.invert_yaxis()
    for b, m, nt, pc in zip(b2, p_ms, p_notes, p_cols):
        ax2.text(m + 0.45, b.get_y() + b.get_height() / 2, nt, va="center", ha="left", fontsize=12.3, fontweight="bold",
                 color=BRICK if pc == BRICK else INK)
    style_ax(ax2, grid_axis="x")
    ax2.set_yticks(y2)
    ax2.set_yticklabels(p_labels, fontsize=12.3, va="center")
    ax2.set_xlim(0, 28.5)
    ax2.set_xlabel("均摊单步推理延迟 (ms ↓ · 不含刹车模块 < 0.3 ms)")
    ax2.set_title("B. 闭环推理延迟与控制带宽对比", color=INK, pad=11)

    fig.tight_layout(w_pad=2.4)
    fig.savefig(OUT_FIGS / "fig6_pusht_cross_paradigm.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def _draw_shape_panel(ax):
    shapes = ["立方体\n(Cube)", "圆柱体\n(Cylinder)", "长方体\n(Rect)"]
    base_k, n_90 = [87, 69, 86], 90
    v482_k = [88, 90, 90]
    v485_k, n_30 = [30, 30, 21], 30

    b0_p, b0_lo, b0_hi = zip(*[wilson_err(k, n_90) for k in base_k])
    b1_p, b1_lo, b1_hi = zip(*[wilson_err(k, n_90) for k in v482_k])
    b2_p, b2_lo, b2_hi = zip(*[wilson_err(k, n_30) for k in v485_k])

    x = np.arange(len(shapes)) * 1.28
    w = 0.28
    gap = 0.03
    b0 = ax.bar(x - w - gap, b0_p, width=w, color=SAND, edgecolor="#FFFFFF", label="零样本基线 (242/270)", zorder=3)
    b1 = ax.bar(x, b1_p, width=w, color=TEAL, edgecolor="#FFFFFF", label="混合微调 + 防死锁 (268/270)", zorder=3)
    b2 = ax.bar(x + w + gap, b2_p, width=w, color=BRICK, edgecolor="#FFFFFF", label="反证：增补 Cube 示范 (Rect \u22128 局)", zorder=3)

    halo_errorbar(ax, x - w - gap, b0_p, yerr=[b0_lo, b0_hi], capsize=2.8)
    halo_errorbar(ax, x, b1_p, yerr=[b1_lo, b1_hi], capsize=2.8)
    halo_errorbar(ax, x + w + gap, b2_p, yerr=[b2_lo, b2_hi], capsize=2.8)

    for bars_grp, his, col in [(b0, b0_hi, SLATE), (b1, b1_hi, INK), (b2, b2_hi, BRICK)]:
        for b, hi in zip(bars_grp, his):
            h = b.get_height()
            ax.text(b.get_x() + b.get_width() / 2, h + hi + 2.2, f"{h:.0f}%", ha="center", va="bottom", fontsize=11.4, fontweight="bold", color=col)

    style_ax(ax, y_bounds=(0, 100))
    ax.set_xticks(x)
    ax.set_xticklabels(shapes, fontsize=12.8)
    ax.set_ylim(0, 150)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_ylabel("配对评测成功率 (%) · Wilson 95% CI")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.02), ncol=1, fontsize=11.6)


def _draw_clutter_panel(ax):
    conds = ["无干扰\n(基线)", "远距 2 块\n异色绿块", "远距 3 块\n异色绿块", "贴近 5 cm\n异色绿块", "同色红块\n(原始质心)", "同色红块\n+ 连通域消歧"]
    ks = [60, 60, 60, 48, 0, 58]
    pcts, lo_e, hi_e = zip(*[wilson_err(k, 60) for k in ks])
    cols = [SAND, STEEL_SOFT, STEEL_SOFT, OCHRE, BRICK, TEAL]
    y2 = np.arange(len(conds))
    bars2 = ax.barh(y2, pcts, height=0.56, color=cols, edgecolor="#FFFFFF", zorder=3)
    halo_errorbar(ax, pcts, y2, xerr=[lo_e, hi_e], capsize=2.8)
    ax.invert_yaxis()
    ann = [
        "60/60 (100%)",
        "60/60 (100%)",
        "60/60 (100%)",
        "48/60 (80.0%, 真实边界)",
        "0/60 (劫持 55% / 犹豫 45%)",
        "58/60 (96.7%, $p = 6.9 \\times 10^{-18}$)",
    ]
    for b, v, hi, txt in zip(bars2, pcts, hi_e, ann):
        ax.text(v + hi + 2.5, b.get_y() + b.get_height() / 2, txt,
                va="center", ha="left", fontsize=12.0,
                fontweight="bold" if v in (0.0, 96.7) else "normal",
                color=BRICK if v == 0.0 else (TEAL if v == 96.7 else INK))
    style_ax(ax, grid_axis="x", x_bounds=(0, 100))
    ax.set_yticks(y2)
    ax.set_yticklabels(conds, fontsize=12.2)
    ax.set_xlim(-3.0, 182)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_xlabel("闭环抓取成功率 (%, 每组 n = 60 · Wilson CI)")


def fig7_all():
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.2, 8.2), gridspec_kw={"height_ratios": [1.0, 1.05]})
    _draw_shape_panel(ax1)
    ax1.set_title("A. 跨形状配对迁移与 Cube/Rect 竞争反证", color=INK, pad=10)
    _draw_clutter_panel(ax2)
    ax2.set_title("B. 无干扰基线与五组干扰边界及同色消歧", color=INK, pad=10)
    fig.tight_layout(h_pad=1.8)
    fig.savefig(OUT_FIGS / "fig7_shape_and_clutter.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.8, 4.95))
    _draw_shape_panel(ax)
    ax.set_title("跨几何形状配对迁移与 Cube/Rect 竞争反证", color=INK, pad=11)
    fig.tight_layout()
    fig.savefig(OUT_FIGS / "fig7a_shape_transfer.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.6, 4.95))
    _draw_clutter_panel(ax)
    ax.set_title("无干扰基线与五组单变量多物体干扰边界", color=INK, pad=11)
    fig.tight_layout()
    fig.savefig(OUT_FIGS / "fig7b_clutter_boundary.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def fig8_twoarm_breakthrough():
    e8b = json.loads((EV / "ext_e8b_twoarm_zero_oracle_servo.json").read_text(encoding="utf-8"))
    k_cross = e8b["viskin_cross_dual"]["combined_60"]["n_ok"]
    n_cross = e8b["viskin_cross_dual"]["combined_60"]["n"]
    cats = [
        "纯像素端到端\nACT / Diff\n(n=30)",
        "零特权\n纯运动学\n(n=30)",
        "零特权\n+ StageVis\n(n=30)",
        "零特权纯神经\nVisPoseChunk\n(n=30)",
        "零特权\n+ 主动变焦\n(n=30)",
        "零特权双配置\nVisKin-Dual\n(n=60)",
        "零特权横截面\nCrossServo\n(n=60)",
        "特权控制栈\n双策略并联\n(新带 n=30)",
    ]
    kn = [(0, 30), (4, 30), (5, 30), (6, 30), (6, 30), (23, 60), (k_cross, n_cross), (28, 30)]
    pcts, lo_e, hi_e = zip(*[wilson_err(k, n) for k, n in kn])
    cols = [BRICK, STEEL_SOFT, STEEL_SOFT, STEEL, STEEL, TEAL, TEAL, NAVY_BAR]

    fig, ax = plt.subplots(figsize=(11.8, 5.1))
    ax.axvspan(-0.55, 6.48, color="#EAF3F0", alpha=0.55, zorder=0)
    x = np.arange(len(cats))
    bars = ax.bar(x, pcts, width=0.56, color=cols, edgecolor="#FFFFFF", linewidth=1.0, zorder=3)
    halo_errorbar(ax, x, pcts, yerr=[lo_e, hi_e], capsize=3.0)

    notes = ["0/30", "4/30", "5/30", "6/30\n(Arm0 87%)", "6/30", "23/60", f"{k_cross}/{n_cross}\n(1次5→10/30)", "28/30\n(两批 58/60)"]
    for b, r, hi, nt in zip(bars, pcts, hi_e, notes):
        ax.text(b.get_x() + b.get_width() / 2, r + hi + 2.2, f"{r:.1f}%\n{nt}",
                ha="center", va="bottom", fontsize=11.4,
                fontweight="bold" if r == 0.0 or r > 35 else "normal",
                color=BRICK if r == 0 else (TEAL if 35 < r < 50 else INK))
    ax.axvline(6.48, color="#A39E93", linestyle="--", linewidth=1.1)
    ax.text(2.95, 130, "100% 零特权视觉学习区域（ZeroOracleEnvProxy 物理隔离）", ha="center", fontsize=12.8, fontweight="bold", color=TEAL)
    ax.text(7.0, 130, "特权对照", ha="center", fontsize=12.6, fontweight="bold", color=INK)
    style_ax(ax, y_bounds=(0, 100))
    ax.set_xticks(x)
    ax.set_xticklabels(cats, fontsize=11.4)
    ax.set_ylim(0, 142)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_ylabel("双臂全流程接力成功率 (%) · Wilson 95% CI")
    ax.set_title("双臂接力搬运：零特权视觉学习与横截面触觉伺服演进 vs 特权控制栈", color=INK, pad=12)
    fig.tight_layout()
    fig.savefig(OUT_FIGS / "fig8_twoarm_breakthrough.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def fig9_training_dynamics_and_pareto():
    d_v3 = json.loads((EV / "ext_lift_color_v3_coord_3seed.json").read_text(encoding="utf-8"))["details"]
    dp = json.loads((EV / "ext_lift_representation_probe_7models.json").read_text(encoding="utf-8"))["models"]

    seeds = ("s1111", "s2222", "s3333")
    steps = [r["step"] for r in d_v3["s1111"]["train_log"]]
    l1_mat = np.array([[r["l1"] for r in d_v3[s]["train_log"]] for s in seeds])
    kl_mat = np.array([[r["kl"] for r in d_v3[s]["train_log"]] for s in seeds])
    l1_m, l1_s = l1_mat.mean(axis=0), l1_mat.std(axis=0)
    kl_m, kl_s = kl_mat.mean(axis=0), kl_mat.std(axis=0)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 5.3), gridspec_kw={"width_ratios": [1.0, 1.15]})

    # Panel A: 3-Seed training L1 & KL convergence (exclude step=1 spike or plot log scale cleanly from step=1..12000)
    ax1.fill_between(steps, np.maximum(1e-3, l1_m - l1_s), l1_m + l1_s, color=TEAL_SOFT, alpha=0.35, zorder=2)
    l1_line, = ax1.plot(steps, l1_m, marker="o", ms=4.5, color=TEAL, linewidth=2.2, label="动作块 L1 损失（3 种子均值 ± std）", zorder=4)
    ax1.set_yscale("log")
    ax1.set_ylim(0.015, 5.5)
    style_ax(ax1, grid_axis="both")
    ax1.set_xlabel("训练步数（Step · Batch = 32 · N = 50 示范）")
    ax1.set_ylabel("CVAE 动作块 L1 损失（对数坐标 ↓）", color=TEAL)
    ax1.tick_params(axis="y", labelcolor=TEAL)

    ax1b = ax1.twinx()
    ax1b.spines["top"].set_visible(False)
    ax1b.spines["left"].set_visible(False)
    ax1b.spines["right"].set_color(STEEL)
    kl_line, = ax1b.plot(steps, kl_m, marker="s", ms=4.0, linestyle="--", color=STEEL, linewidth=1.6, label="CVAE KL 散度（β = 0.01）", zorder=3)
    ax1b.set_yscale("log")
    ax1b.set_ylim(1e-5, 10.0)
    ax1b.set_ylabel("潜变量 KL 散度（对数坐标）", color=STEEL)
    ax1b.tick_params(axis="y", labelcolor=STEEL)

    ax1.annotate(f"12K 步 EMA 收敛\nL1 = {l1_m[-1]:.4f}\n四色盲测 92.0%",
                 xy=(12000, l1_m[-1]), xytext=(7400, 0.22),
                 fontsize=11.8, fontweight="bold", color=INK,
                 bbox=dict(boxstyle="round,pad=0.32", facecolor="#FFFFFF", edgecolor=TEAL, lw=1.0),
                 arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.2), zorder=6)
    ax1.legend([l1_line, kl_line], [l1_line.get_label(), kl_line.get_label()], loc="upper right", frameon=True, facecolor="#FFFFFF", edgecolor="#EAE6DE", fontsize=11.4)
    ax1.set_title("A. CoordConv-ACT 3 种子训练收敛曲线（step 1–12K）", color=INK, pad=11)

    # Panel B: 7-Arch Pareto Frontier (Control Hz vs 4-Color Success Rate, size=Params, color=Jerk)
    order = [
        ("coordconv_act_v3", "CoordConv-ACT (本文)", (132, 100.5)),
        ("resnet18_act", "ResNet18-ACT", (266, 88.0)),
        ("flow_matching", "Flow Matching", (112, 74.5)),
        ("diffusion_unet", "Diffusion Policy", (128, 57.5)),
        ("bc_spatial_mlp", "BC-SpatialMLP", (335, 75.0)),
        ("vit_act", "ViT-ACT", (130, 48.0)),
        ("bc_lstm_gmm", "BC-LSTM-GMM", (278, 37.5)),
    ]
    hzs = np.array([dp[k]["efficiency"]["control_hz"] for k, _, _ in order])
    succs = np.array([dp[k]["closed_loop"]["all_4color_mean_50"] * 100.0 for k, _, _ in order])
    pms = np.array([dp[k]["efficiency"]["params_m"] for k, _, _ in order])
    jerks = np.array([dp[k]["closed_loop"]["mean_jerk"] for k, _, _ in order])

    # Pareto frontier line (Flow 82.6Hz/84.5 -> CoordConv 124.5Hz/90.5 -> ResNet 149.7Hz/86.5 -> MLP 348.4Hz/49.5)
    p_idx = [2, 0, 1, 4]
    ax2.plot(hzs[p_idx], succs[p_idx], linestyle="--", color=TEAL, linewidth=1.4, alpha=0.85, zorder=2, label="精度-带宽帕累托前沿")

    sc = ax2.scatter(hzs, succs, s=pms * 26 + 55, c=jerks, cmap="RdYlBu_r", vmin=0.10, vmax=0.23,
                     edgecolors=INK, linewidth=1.2, alpha=0.92, zorder=4)
    # Highlight CoordConv-ACT with bright teal outer ring
    ax2.scatter([hzs[0]], [succs[0]], s=pms[0] * 26 + 150, facecolors="none", edgecolors=TEAL, linewidth=2.4, zorder=5)

    for (k, lbl, (tx, ty)), hx, sy, pm, jk in zip(order, hzs, succs, pms, jerks):
        ax2.annotate(f"{lbl}\n({pm:.1f}M · Jerk {jk:.3f})", (hx, sy), xytext=(tx, ty), textcoords="data",
                     ha="center", va="center", fontsize=11.4,
                     fontweight="bold" if k == "coordconv_act_v3" else "normal",
                     color=TEAL if k == "coordconv_act_v3" else INK,
                     arrowprops=dict(arrowstyle="-", color="#A39E93", lw=0.8), zorder=6)

    cbar = fig.colorbar(sc, ax=ax2, fraction=0.038, pad=0.025)
    cbar.set_label("动作抖动度 Jerk ↓", fontsize=12.2, color=INK)
    cbar.ax.tick_params(labelsize=9.8)
    style_ax(ax2, grid_axis="both", y_bounds=(20, 100))
    ax2.set_xlim(18, 420)
    ax2.set_ylim(16, 110)
    ax2.set_xlabel("闭环控制带宽 (Hz ↑ · 气泡面积正比于参数量 M)")
    ax2.set_ylabel("四色盲测总均成功率 (% ↑)")
    ax2.legend(loc="lower left", frameon=True, facecolor="#FFFFFF", edgecolor="#EAE6DE", fontsize=11.6)
    ax2.set_title("B. 七大架构精度–带宽–平滑度帕累托前沿", color=INK, pad=11)

    fig.tight_layout(w_pad=2.0)
    fig.savefig(OUT_FIGS / "fig9_training_dynamics_and_pareto.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def fig10_calibration_and_lambertian():
    cal = json.loads((EV / "cal_meta.json").read_text(encoding="utf-8"))
    fit = json.loads((EV / "v449_cal_fit.json").read_text(encoding="utf-8"))

    fig = plt.figure(figsize=(11.8, 5.5))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.02, 1.42], wspace=0.22)

    # Panel A: VGE Calibration error drop + axis-wise MAE & Pearson r comparison
    gs_l = gs[0].subgridspec(2, 1, height_ratios=[1.0, 1.24], hspace=0.66)
    ax_a1 = fig.add_subplot(gs_l[0])
    stages = ["未标定 VGE-3D\n(raw_mean)", "训练集拟合残差\n(200 帧二次型)", "5 折交叉验证\n(cv_mean)"]
    errs_cm = [fit["raw_mean"] * 100.0, fit["corr_mean"] * 100.0, fit["cv_mean"] * 100.0]
    bars = ax_a1.barh(np.arange(3), errs_cm, height=0.56, color=[BRICK, STEEL_SOFT, TEAL], edgecolor="#FFFFFF", zorder=3)
    ax_a1.invert_yaxis()
    for b, ev in zip(bars, errs_cm):
        ax_a1.text(ev + 0.08, b.get_y() + b.get_height() / 2, f"{ev:.2f} cm", va="center", ha="left", fontsize=12.6, fontweight="bold", color=INK)
    style_ax(ax_a1, grid_axis="x")
    ax_a1.set_yticks(np.arange(3))
    ax_a1.set_yticklabels(stages, fontsize=12.2, fontweight="bold")
    ax_a1.set_xlim(0, 4.70)
    ax_a1.set_xlabel("3D 空间定位误差 (cm ↓)")
    ax_a1.set_title("A1. VGE-Cal3 标定误差下降 (−80.7%)", color=INK, fontsize=14.6, pad=7)

    ax_a2 = fig.add_subplot(gs_l[1])
    axes_lbl = ["X 轴", "Y 轴", "Z 轴 (深度)"]
    mae_v2 = [x * 1000.0 for x in cal["mae_v2_vs_privileged"]]
    mae_cal = [x * 1000.0 for x in cal["mae_cal_vs_privileged"]]
    r_v2 = cal["same_dim_corr_v2"]
    r_cal = cal["same_dim_corr_cal"]
    x0 = np.arange(3) * 1.85
    w = 0.44
    b_raw = ax_a2.bar(x0 - w / 2 - 0.14, mae_v2, width=w, color=SAND, edgecolor="#FFFFFF", label="标定前 MAE", zorder=3)
    b_fix = ax_a2.bar(x0 + w / 2 + 0.14, mae_cal, width=w, color=STEEL, edgecolor="#FFFFFF", label="标定后 MAE", zorder=3)
    for b, m, rval in zip(b_raw, mae_v2, r_v2):
        ax_a2.text(b.get_x() + b.get_width() / 2 - 0.04, m + 2.0, f"{m:.1f}\nr={rval:.2f}", ha="center", va="bottom", fontsize=10.8, color="#3E3C38")
    for b, m, rval in zip(b_fix, mae_cal, r_cal):
        ax_a2.text(b.get_x() + b.get_width() / 2 + 0.04, m + 2.0, f"{m:.1f}\nr={rval:.2f}", ha="center", va="bottom", fontsize=10.8, fontweight="bold", color=INK)
    style_ax(ax_a2, y_bounds=(0, 100))
    ax_a2.set_xticks(x0)
    ax_a2.set_xticklabels(axes_lbl, fontsize=12.6, fontweight="bold")
    ax_a2.set_ylim(0, 138)
    ax_a2.set_ylabel("分轴 MAE (mm ↓)")
    ax_a2.legend(loc="upper left", ncol=2, fontsize=11.8)
    ax_a2.set_title("A2. 3,435 帧分轴误差与相关系数 (cal_meta)", color=INK, fontsize=14.6, pad=7)

    # Panel B: High-res 600x480 MuJoCo Lambertian Recolor & 8ch CoordConv Tensor Strip
    gs_r = gs[1].subgridspec(2, 3, wspace=0.22, hspace=0.34)
    raw = np.asarray(Image.open(OUT_SCENES / "lift_s1.png").convert("RGB").resize((600, 480), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    R, G, B = raw[:, :, 0], raw[:, :, 1], raw[:, :, 2]
    alpha = np.clip((R - np.maximum(G, B) - 0.06) / 0.13, 0.0, 1.0)
    alpha[alpha < 0.15] = 0.0
    p92 = float(np.percentile(R[alpha > 0.25], 92)) if (alpha > 0.25).any() else 0.65
    shading = np.clip(R / max(p92, 0.08), 0.15, 1.25)

    def _recol(rgb_tgt):
        obj = np.clip(np.asarray(rgb_tgt, np.float32)[None, None, :] * shading[:, :, None] + 0.02, 0.0, 1.0)
        return np.clip((1.0 - alpha[:, :, None]) * raw + alpha[:, :, None] * obj, 0.0, 1.0)

    mask_vis = np.stack([alpha * 0.95, shading * alpha * 0.72, alpha * 0.35 + (1 - alpha) * 0.18], axis=-1)
    gray_val = 0.299 * raw[:, :, 0] + 0.587 * raw[:, :, 1] + 0.114 * raw[:, :, 2]
    gray_rgb = np.stack([gray_val, gray_val, gray_val], axis=-1)
    gy, gx = np.meshgrid(np.linspace(0, 1, 480), np.linspace(0, 1, 600), indexing="ij")
    coord_rgb = np.stack([gx * 0.85 + 0.08, gy * 0.72 + 0.14, (1.0 - gx) * 0.85 + 0.12], axis=-1)

    panels_b = [
        (raw, "① 原生红 (28%)"),
        (np.clip(mask_vis, 0, 1), "② 掩码×亮度比"),
        (_recol([0.14, 0.38, 0.85]), "③ 换色:蓝 (56%)"),
        (_recol([0.88, 0.66, 0.10]), "④ 换色:黄 (56%)"),
        (gray_rgb, "⑤ 灰度图 (16%)"),
        (coord_rgb, "⑥ CoordGrid 2ch"),
    ]
    for idx_b, (img_arr, ptitle) in enumerate(panels_b):
        rr, cc = divmod(idx_b, 3)
        ax_sub = fig.add_subplot(gs_r[rr, cc])
        ax_sub.imshow(img_arr)
        ax_sub.set_title(ptitle, fontsize=11.8, fontweight="bold", color=INK, pad=6)
        ax_sub.set_xticks([])
        ax_sub.set_yticks([])
        for sp in ax_sub.spines.values():
            sp.set_edgecolor("#A39E93")
            sp.set_linewidth(0.9)

    fig.suptitle("B. CoordConv-ACT 式 (2-3) 朗伯光照对齐换色与 8 通道空间坐标输入可视化", x=0.69, y=0.985, fontsize=15.0, fontweight="bold", color=INK)
    fig.savefig(OUT_FIGS / "fig10_calibration_and_lambertian.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def fig11_rollout_distributions_and_margins():
    d_v456 = json.loads((EV / "v456_blind_test.json").read_text(encoding="utf-8"))
    d_rand = json.loads((EV / "ext_lift_randinit_200.json").read_text(encoding="utf-8"))
    d_demo = json.loads((EV / "demos_meta.json").read_text(encoding="utf-8"))
    d_pt20 = json.loads((EV / "eval_pusht_single_v448.json").read_text(encoding="utf-8"))["results"]["act_pusht_v448_temp2_48k_h2"]
    d_pt200 = json.loads((EV / "ext_pusht_zero_reset_vis_recovery_200.json").read_text(encoding="utf-8"))["rows_71300_71499"]["v448_vis_brake"]

    s_v456 = [r["steps"] for r in d_v456["rollouts"] if r["success"]]
    s_rand = [r["steps"] for r in d_rand["rollouts"] if r["success"]]
    s_demo = [r["length"] for r in d_demo["success"]]
    s_pt20 = [r["steps"] for r in d_pt20["rows"] if r["success"]]
    s_pt200 = [r["steps"] for r in d_pt200 if r["success"]]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 5.3), gridspec_kw={"width_ratios": [1.05, 1.15]})

    # Panel A: Horizontal box + jittered strip plot of completion steps
    groups = [
        ("Lift 双目 v456\n固定集 (20/20)", s_v456, TEAL),
        ("Lift 随机初态\n冻结部署 (198/200)", s_rand, STEEL),
        ("Lift 脚本教师\n离线示范 (60/60)", s_demo, SLATE),
        ("PushT H=2 v448\n固定集 (19/20)", s_pt20, NAVY_BAR),
        ("PushT 视觉刹车\n零重置 (178/200)", s_pt200, OCHRE),
    ]
    y_pos = np.arange(len(groups))
    bp = ax1.boxplot(
        [g[1] for g in groups],
        positions=y_pos,
        vert=False,
        widths=0.46,
        patch_artist=True,
        showfliers=False,
        medianprops=dict(color=INK, linewidth=2.0),
        whiskerprops=dict(color=SLATE, linewidth=1.1),
        capprops=dict(color=SLATE, linewidth=1.1),
    )
    rng = np.random.default_rng(42)
    for idx_g, (box_p, (_, vals, col)) in enumerate(zip(bp["boxes"], groups)):
        box_p.set_facecolor(col)
        box_p.set_alpha(0.32)
        box_p.set_edgecolor(col)
        box_p.set_linewidth(1.3)
        yy = idx_g + rng.uniform(-0.14, 0.14, size=len(vals))
        ax1.scatter(vals, yy, s=16, color=col, alpha=0.65, edgecolors="none", zorder=4)
        ax1.text(170.0, idx_g, f"均 {np.mean(vals):.1f} 步", va="center", ha="left", fontsize=11.8, fontweight="bold", color=INK,
                 bbox=dict(boxstyle="round,pad=0.22", facecolor="#FFFFFF", edgecolor="#D8D2C7", lw=0.7))

    ax1.invert_yaxis()
    style_ax(ax1, grid_axis="x", x_bounds=(30, 165))
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels([g[0] for g in groups], fontsize=12.0, fontweight="bold")
    ax1.set_xlim(32, 214)
    ax1.set_xticks([40, 60, 80, 100, 120, 140, 160])
    ax1.set_xlabel("闭环成功所需物理步数 (Step ↓ · 20 Hz)")
    ax1.set_title("A. 各任务闭环完成步数分布", color=INK, pad=11)

    # Panel B: PushT 200-Episode Phase-Space (max_cov vs final_cov) + seed 10005 + Trap Zone
    ax2.axvspan(0.85, 1.015, ymin=0.0, ymax=(0.85 - 0.55) / (1.015 - 0.55), color="#F9F1EF", alpha=0.85, zorder=0)
    ax2.plot([0.55, 1.015], [0.55, 1.015], linestyle=":", color="#A39E93", linewidth=1.1, zorder=1)
    ax2.axvline(0.85, linestyle="--", color=TEAL, linewidth=1.2, zorder=2)
    ax2.axhline(0.85, linestyle="--", color=TEAL, linewidth=1.2, zorder=2)

    succ_pts = [(r["max_cov"], r["final_cov"]) for r in d_pt200 if r["success"]]
    over_pts = [(r["max_cov"], r["final_cov"]) for r in d_pt200 if (not r["success"]) and r["max_cov"] >= 0.85]
    miss_pts = [(r["max_cov"], r["final_cov"]) for r in d_pt200 if (not r["success"]) and r["max_cov"] < 0.85]

    if succ_pts:
        ax2.scatter(*zip(*succ_pts), s=28, color=TEAL, alpha=0.72, edgecolors="#FFFFFF", linewidth=0.5, label=f"成功锁定 ({len(succ_pts)} 局)", zorder=4)
    if over_pts:
        ax2.scatter(*zip(*over_pts), s=44, color=BRICK, marker="X", edgecolors="#FFFFFF", linewidth=0.5, label=f"过冲滑出 ({len(over_pts)} 局)", zorder=5)
    if miss_pts:
        ax2.scatter(*zip(*miss_pts), s=36, color=SLATE, marker="^", edgecolors="#FFFFFF", linewidth=0.5, label=f"未触达 0.85 ({len(miss_pts)} 局)", zorder=4)

    # Fixed TEST seed 10005 + Rescued example seed 71325
    ax2.scatter([0.9001], [0.8335], s=90, color=OCHRE, marker="D", edgecolors=INK, linewidth=1.1, zorder=6)
    ax2.annotate("固定集 seed 10005\n(0.900 → 0.834 回落)", xy=(0.9001, 0.8335), xytext=(0.66, 0.76),
                 fontsize=11.6, fontweight="bold", color=INK,
                 bbox=dict(boxstyle="round,pad=0.25", facecolor="#FFFFFF", edgecolor=OCHRE, lw=0.9),
                 arrowprops=dict(arrowstyle="->", color=OCHRE, lw=1.1), zorder=7)
    ax2.text(0.933, 0.59, "到位过冲陷阱区\n(max ≥ 0.85 却滑出)", ha="center", va="center", fontsize=11.6, fontweight="bold", color=BRICK)

    style_ax(ax2, grid_axis="both")
    ax2.set_xlim(0.55, 1.015)
    ax2.set_ylim(0.55, 1.015)
    ax2.set_xlabel("回合内最高覆盖率 max_cov")
    ax2.set_ylabel("回合终局覆盖率 final_cov")
    ax2.legend(loc="upper left", frameon=True, facecolor="#FFFFFF", edgecolor="#EAE6DE", fontsize=11.6)
    ax2.set_title("B. PushT 200 局相空间 (max vs final)", color=INK, pad=11)

    fig.tight_layout(w_pad=2.8)
    fig.savefig(OUT_FIGS / "fig11_rollout_distributions_and_margins.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def fig12_per_color_probe_and_twoarm_funnel():
    dp = json.loads((EV / "ext_lift_representation_probe_7models.json").read_text(encoding="utf-8"))["models"]
    dz = json.loads((EV / "ext_twoarm_zero_oracle_vis_ml.json").read_text(encoding="utf-8"))

    order = [
        ("flow_matching", "Flow\nMatching"),
        ("coordconv_act_v3", "CoordConv\nACT (本文)"),
        ("resnet18_act", "ResNet18\nACT"),
        ("bc_spatial_mlp", "BC-Spatial\nMLP"),
        ("vit_act", "ViT\nACT"),
        ("diffusion_unet", "Diffusion\nPolicy"),
        ("bc_lstm_gmm", "BC-LSTM\nGMM"),
    ]
    ckeys = [("red_val_mm", "原生红", BRICK), ("blue_mm", "未见蓝", STEEL), ("green_mm", "未见绿", TEAL), ("yellow_mm", "未见黄", OCHRE)]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.6, 8.0), gridspec_kw={"height_ratios": [1.0, 1.05]})

    x = np.arange(len(order))
    w = 0.19
    for ci, (ck, clbl, ccol) in enumerate(ckeys):
        vals = [dp[m[0]]["linear_probe_3d_cube"][ck] for m in order]
        offset = (ci - 1.5) * w
        bars = ax1.bar(x + offset, vals, width=w, color=ccol, edgecolor="#FFFFFF", linewidth=0.7, label=clbl, zorder=3)
        if ck == "yellow_mm":
            for bi, (b, v) in enumerate(zip(bars, vals)):
                if bi == 1:
                    ax1.text(b.get_x() + b.get_width() / 2, v + 0.55, f"{v:.1f}", ha="center", va="bottom", fontsize=11.4, fontweight="bold", color=INK)
                elif bi == 6:
                    ax1.text(b.get_x() + 0.03, v + 0.55, f"{v:.1f}", ha="left", va="bottom", fontsize=11.4, fontweight="bold", color=INK)

    ax1.annotate("Diffusion 黄块退化至 15.1 mm (成功率跌至 38%)", xy=(5 + 1.5 * w, 15.4), xytext=(2.45, 20.5),
                 fontsize=11.6, fontweight="bold", color=BRICK,
                 bbox=dict(boxstyle="round,pad=0.30", facecolor="#FFFFFF", edgecolor=BRICK, lw=1.0),
                 arrowprops=dict(arrowstyle="->", color=BRICK, lw=1.2), zorder=6)
    style_ax(ax1, y_bounds=(0, 27))
    ax1.set_xlim(-0.55, 6.78)
    ax1.set_xticks(x)
    ax1.set_xticklabels([m[1] for m in order], fontsize=12.0, fontweight="bold")
    ax1.set_ylim(0, 29.0)
    ax1.set_ylabel("3D 定位探针误差 (mm ↓)")
    ax1.legend(loc="upper left", ncol=4, frameon=True, facecolor="#FFFFFF", edgecolor="#EAE6DE", fontsize=11.4)
    ax1.set_title("A. 七大架构分颜色 3D 定位误差拆解（按 OOD 均误差升序）", color=INK, pad=10)

    # Panel B: TwoArmHandover Stage Survival Funnel (Unseen band 60100-60129, n=30) + E8b
    ev60 = dz["eval_60100_60129_unseen30"]
    e8b = json.loads((EV / "ext_e8b_twoarm_zero_oracle_servo.json").read_text(encoding="utf-8"))
    k_cf = e8b["viskin_cross_dual"]["fresh_30"]["n_ok"]
    k_c60 = e8b["viskin_cross_dual"]["combined_60"]["n_ok"]
    cats_b = ["纯像素 14-DoF\n端到端策略", "零特权纯神经\nVisPoseChunk", "零特权双配置\nVisKin-Dual", "E8b 横截面伺服\nCrossServo", "特权控制栈\n双策略 (新带)"]
    arm0_vals = [10 / 30 * 100, 26 / 30 * 100, np.nan, np.nan, np.nan]
    full_vals = [0.0, 6 / 30 * 100, 11 / 30 * 100, k_cf / 30 * 100, 28 / 30 * 100]
    xb = np.arange(len(cats_b))
    wb = 0.34
    ax2.bar(xb[:2] - wb / 2, arm0_vals[:2], width=wb, color=STEEL_SOFT, edgecolor="#FFFFFF", label="臂 0 抓起锤柄 (Arm0 Grasp)", zorder=3)
    ax2.bar(xb[:2] + wb / 2, full_vals[:2], width=wb, color=STEEL, edgecolor="#FFFFFF", label="全流程接力举升 (Full Success)", zorder=3)
    ax2.bar(xb[2:], full_vals[2:], width=0.48, color=[STEEL, TEAL, NAVY_BAR], edgecolor="#FFFFFF", zorder=3)

    ax2.text(xb[0] - wb / 2, arm0_vals[0] + 2.4, "33.3%\n(10/30)", ha="center", va="bottom", fontsize=11.4, color=INK, fontweight="bold")
    ax2.text(xb[0] + wb / 2, 2.4, "0.0%\n(0/30)", ha="center", va="bottom", fontsize=11.4, color=BRICK, fontweight="bold")
    ax2.text(xb[1] - wb / 2, arm0_vals[1] + 2.4, "86.7%\n(26/30)", ha="center", va="bottom", fontsize=11.4, color=INK, fontweight="bold")
    ax2.text(xb[1] + wb / 2 + 0.04, full_vals[1] + 2.4, "20.0%\n(6/30)", ha="center", va="bottom", fontsize=11.4, color=STEEL, fontweight="bold")
    ax2.text(xb[2], full_vals[2] + 2.4, "36.7% (11/30)\n两批 23/60", ha="center", va="bottom", fontsize=11.4, color=STEEL, fontweight="bold")
    ax2.text(xb[3], full_vals[3] + 2.4, f"{k_cf/30*100:.1f}% ({k_cf}/30)\n两批 {k_c60}/60", ha="center", va="bottom", fontsize=11.4, color=TEAL, fontweight="bold")
    ax2.text(xb[4], full_vals[4] + 2.4, "93.3% (28/30)\n两批 58/60", ha="center", va="bottom", fontsize=11.4, color=NAVY_BAR, fontweight="bold")

    ax2.annotate("CrossServo 单试新带翻倍 (5→10/30)，两批 25/60 遇虚握瓶颈",
                 xy=(xb[3], full_vals[3] + 18.0), xytext=(2.45, 92.0),
                 ha="center", fontsize=11.4, color=INK, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.30", facecolor="#FFFFFF", edgecolor=TEAL, lw=1.0),
                 arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.1), zorder=6)

    style_ax(ax2, y_bounds=(0, 100))
    ax2.set_xticks(xb)
    ax2.set_xticklabels(cats_b, fontsize=12.0, fontweight="bold")
    ax2.set_ylim(0, 132)
    ax2.set_yticks([0, 20, 40, 60, 80, 100])
    ax2.set_ylabel("未见新带成功率 (%, n=30)")
    ax2.legend(loc="upper left", ncol=2, frameon=True, facecolor="#FFFFFF", edgecolor="#EAE6DE", fontsize=11.4)
    ax2.set_title("B. 双臂接力搬运阶段留存拆解（物理零特权 vs 特权）", color=INK, pad=10)

    fig.tight_layout(h_pad=1.8)
    fig.savefig(OUT_FIGS / "fig12_per_color_probe_and_twoarm_funnel.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def fig16_adaptive_te_and_perturbation():
    e9 = json.loads((EV / "ext_e9_robustness_and_ensemble.json").read_text(encoding="utf-8"))
    e9p = json.loads((EV / "ext_e9_plus_soft_te_and_medoid.json").read_text(encoding="utf-8"))
    ab = e9["e9a_horizon_ablation_50"]
    pt = e9["e9a_perturbation_curve_30"]
    pt_s = e9p["e9a_plus_soft_te"]["perturbation_30"]
    cl_s = e9p["e9a_plus_soft_te"]["clean_50"]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.6, 8.2), gridspec_kw={"height_ratios": [1.0, 1.05]})

    # Panel A: Horizon & TE Ablation (N=50) + Soft-Adaptive-TE + Jerk overlay
    order_a = [
        ("open_R32", "开环\nR=32", SAND, ab["open_R32"]),
        ("chunk_R16", "分段\nR=16", STEEL_SOFT, ab["chunk_R16"]),
        ("chunk_R8", "分段\nR=8", STEEL_SOFT, ab["chunk_R8"]),
        ("chunk_R4", "分段\nR=4", STEEL_SOFT, ab["chunk_R4"]),
        ("closed_R1", "无TE\nR=1", BRICK, ab["closed_R1"]),
        ("fixed_TE12", "固定\nTE(12)", STEEL, ab["fixed_TE12"]),
        ("adaptive_TE", "硬清零\nAdp-TE", TEAL, ab["adaptive_TE"]),
        ("soft_TE", "软衰减\nSoft-TE", NAVY_BAR, cl_s),
    ]
    x = np.arange(len(order_a))
    rates = [d["rate"] * 100.0 for _, _, _, d in order_a]
    los = [(d["rate"] - d["ci_lo"]) * 100.0 for _, _, _, d in order_a]
    his = [(d["ci_hi"] - d["rate"]) * 100.0 for _, _, _, d in order_a]
    jerks = [d["mean_jerk"] for _, _, _, d in order_a]
    cols = [c for _, _, c, _ in order_a]

    bars = ax1.bar(x, rates, width=0.56, color=cols, edgecolor="#FFFFFF", linewidth=1.0, zorder=3)
    halo_errorbar(ax1, x, rates, yerr=[los, his], capsize=3.2)
    for b, r, hi in zip(bars, rates, his):
        ax1.text(b.get_x() + b.get_width() / 2, r + hi + 2.2, f"{r:.0f}%", ha="center", va="bottom",
                 fontsize=12.0, fontweight="bold", color=BRICK if r < 60 else (TEAL if r == 88 else INK))
    style_ax(ax1, y_bounds=(0, 100))
    ax1.set_xticks(x)
    ax1.set_xticklabels([l for _, l, _, _ in order_a], fontsize=12.0, fontweight="bold")
    ax1.set_ylim(0, 122)
    ax1.set_yticks([0, 20, 40, 60, 80, 100])
    ax1.set_ylabel("无扰动成功率 (%, n=50)")

    ax1r = ax1.twinx()
    ax1r.spines["top"].set_visible(False)
    ax1r.spines["left"].set_visible(False)
    ax1r.plot(x, jerks, color=OCHRE, marker="D", ms=6.2, linewidth=2.3, linestyle="--", label="动作平滑 Jerk ↓", zorder=5)
    ax1r.set_ylim(0.045, 0.145)
    ax1r.set_yticks([0.06, 0.08, 0.10, 0.12, 0.14])
    ax1r.set_ylabel("动作抖动 Jerk (↓)", color=OCHRE)
    ax1r.tick_params(axis="y", labelcolor=OCHRE)
    ax1.annotate("R=1 无TE骤降至 52%\nSoft-TE 保留低抖动 0.093", xy=(3.72, 46.0), xytext=(1.65, 16.0),
                 ha="center", fontsize=11.4, fontweight="bold", color=BRICK,
                 bbox=dict(boxstyle="round,pad=0.30", facecolor="#FFFFFF", edgecolor=BRICK, lw=1.0),
                 arrowprops=dict(arrowstyle="->", color=BRICK, lw=1.3), zorder=6)
    ax1.set_title("A. 重规划步长与时序集成消融（n = 50 未见蓝块）", color=INK, pad=10)

    # Panel B: Multi-amplitude Perturbation Curve (N=30 x 5 amps) + Soft-Adaptive-TE
    amps = [0.0, 1.5, 2.5, 3.5, 4.2]
    akeys = [f"{a:.1f}cm" for a in amps]
    curves = [
        ("open_R32", "开环整块 (R=32)", BRICK, "--", "^", pt),
        ("fixed_TE12", "固定时序集成 TE(12)", STEEL, "-.", "s", pt),
        ("closed_R1", "无平滑单步 R=1", OCHRE, ":", "v", pt),
        ("adaptive_TE", "硬清零 Adaptive-TE", TEAL_SOFT, "--", "d", pt),
        ("soft_TE", "软衰减 Soft-Adaptive-TE (升级)", TEAL, "-", "o", None),
    ]
    for pol, lbl, col, ls, mk, src in curves:
        if src is None:
            ys = [pt_s[ak]["rate"] * 100.0 for ak in akeys]
            y_lo = [pt_s[ak]["ci_lo"] * 100.0 for ak in akeys]
            y_hi = [pt_s[ak]["ci_hi"] * 100.0 for ak in akeys]
            ax2.plot(amps, ys, color=col, linestyle=ls, marker=mk, ms=8.0, linewidth=3.0, label=lbl, zorder=6)
            ax2.fill_between(amps, y_lo, y_hi, color=TEAL, alpha=0.14, zorder=2)
        else:
            ys = [src[ak][pol]["rate"] * 100.0 for ak in akeys]
            ax2.plot(amps, ys, color=col, linestyle=ls, marker=mk, ms=6.6, linewidth=2.1, label=lbl, zorder=4 if pol == "adaptive_TE" else 3)

    ax2.annotate("1.5 cm：96.7% (硬清零 86.7% → 软衰减 96.7%)",
                 xy=(1.5, 96.7), xytext=(1.22, 121.0), ha="center", fontsize=11.0, fontweight="bold", color=INK,
                 bbox=dict(boxstyle="round,pad=0.25", facecolor="#FFFFFF", edgecolor=INK, lw=1.0),
                 arrowprops=dict(arrowstyle="->", color=INK, lw=1.2), zorder=7)
    ax2.annotate("3.5 cm：76.7% vs 36.7% (+40 pp)",
                 xy=(3.48, 77.5), xytext=(2.42, 98.5), ha="center", fontsize=11.0, fontweight="bold", color=TEAL,
                 bbox=dict(boxstyle="round,pad=0.25", facecolor="#FFFFFF", edgecolor=TEAL, lw=1.0),
                 arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.2), zorder=7)
    ax2.annotate("4.2 cm：Soft-TE 60.0% vs TE(12) 13.3%\n(+46.7 pp, p=1.2e-4)",
                 xy=(4.19, 61.0), xytext=(3.62, 114.5), ha="center", fontsize=10.8, fontweight="bold", color=TEAL,
                 bbox=dict(boxstyle="round,pad=0.25", facecolor="#FFFFFF", edgecolor=TEAL, lw=1.0),
                 arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.2), zorder=7)

    style_ax(ax2, grid_axis="both", y_bounds=(0, 100))
    ax2.set_xticks(amps)
    ax2.set_xticklabels([f"{a:.1f}" for a in amps], fontsize=12.4, fontweight="bold")
    ax2.set_xlim(-0.2, 4.52)
    ax2.set_ylim(0, 136)
    ax2.set_xlabel("第 8 步突发外力横向推离幅度 (cm · 未见 30 局)")
    ax2.set_ylabel("闭环成功抬升率 (% · 95% CI)")
    ax2.legend(loc="lower left", frameon=True, facecolor="#FFFFFF", edgecolor="#EAE6DE", fontsize=11.0)
    ax2.set_title("B. 0–4.2 cm 定量抗突发推离曲线（硬清零 vs Soft-TE 升级）", color=INK, pad=10)

    fig.tight_layout(h_pad=1.8)
    fig.savefig(OUT_FIGS / "fig16_adaptive_te_and_perturbation.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def fig17_sim2real_degradation_and_ensemble():
    e9 = json.loads((EV / "ext_e9_robustness_and_ensemble.json").read_text(encoding="utf-8"))
    e9p = json.loads((EV / "ext_e9_plus_soft_te_and_medoid.json").read_text(encoding="utf-8"))
    sm = e9["e9b_sensor_degradation_30"]["models"]
    e9c = e9["e9c_ensemble_and_uncertainty_200"]
    e9cm = e9p["e9c_plus_medoid_200"]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.6, 8.2), gridspec_kw={"height_ratios": [0.92, 1.08]})

    # Panel A: Sim-to-Real 8-Regime Sensor & Lighting Stress Matrix (N=30)
    regimes = [
        ("clean", "洁净\n原图"),
        ("dim_055", "暗光\n0.55×"),
        ("bright_145", "强光\n1.45×"),
        ("noise_15", "噪声\nσ=15"),
        ("noise_30", "强噪\nσ=30"),
        ("wb_shift", "色温\n偏移"),
        ("occ_agent20", "主摄\n局部遮挡"),
        ("occ_wrist20", "腕摄\n局部遮挡"),
    ]
    mat = np.array([
        [sm["v456_red"][r]["rate"] * 100.0 for r, _ in regimes],
        [sm["coordconv_red"][r]["rate"] * 100.0 for r, _ in regimes],
        [sm["coordconv_blue"][r]["rate"] * 100.0 for r, _ in regimes],
    ])
    im = ax1.imshow(mat, cmap="YlGnBu", vmin=0, vmax=100, aspect="auto")
    ax1.set_xticks(np.arange(len(regimes)))
    ax1.set_xticklabels([lbl for _, lbl in regimes], fontsize=12.0, fontweight="bold")
    ax1.set_yticks([0, 1, 2])
    ax1.set_yticklabels(["红分割 v456\n(原生红)", "CoordConv-ACT\n(原生红)", "CoordConv-ACT\n(未见蓝)"], fontsize=12.0, fontweight="bold")
    ax1.set_xticks(np.arange(-0.5, len(regimes), 1), minor=True)
    ax1.set_yticks(np.arange(-0.5, 3, 1), minor=True)
    ax1.grid(which="minor", color="#FFFFFF", linestyle="-", linewidth=2.6)
    ax1.tick_params(which="minor", bottom=False, left=False)
    for i in range(3):
        for j in range(len(regimes)):
            v = mat[i, j]
            col_txt = "#FFFFFF" if v >= 62 else (BRICK if v < 10 else INK)
            ax1.text(j, i, f"{v:.0f}%", ha="center", va="center", fontsize=13.2, fontweight="bold", color=col_txt)
    for sp in ax1.spines.values():
        sp.set_visible(False)
    cbar = fig.colorbar(im, ax=ax1, fraction=0.032, pad=0.02)
    cbar.ax.tick_params(labelsize=11.6)
    cbar.outline.set_visible(False)
    ax1.set_title("A. Sim-to-Real 8 类传感器与光照退化压力矩阵 (n = 30)", color=INK, pad=10)

    # Panel B: 3-Seed Consensus Evolution: Linear Mean vs Frame-Medoid vs Hyst-Medoid E9c++ (n = 200)
    e9c2 = json.loads((EV / "ext_e9c_locked_consensus.json").read_text(encoding="utf-8"))["test_200"]
    sel_lin = e9c["selective_execution"]
    sel_med = e9cm["selective_execution"]
    sel_hyst = e9c2["selective_execution"]
    covs = [100, 95, 90, 85, 80]
    accs_lin = [sel_lin[f"{c}%"]["acc"] * 100.0 for c in covs]
    accs_med = [sel_med[f"{c}%"]["acc"] * 100.0 for c in covs]
    accs_hyst = [sel_hyst[f"{c}%"]["acc"] * 100.0 for c in covs]
    ns_hyst = [sel_hyst[f"{c}%"]["n"] for c in covs]
    x2 = np.arange(len(covs))

    ax2.axhline(92.0, color=OCHRE, linestyle="--", linewidth=1.8, label="E4 三种子单模型均值 92.0% (基准)", zorder=2)
    ax2.plot(x2, accs_med, marker="^", markersize=8.0, linewidth=2.3, linestyle=":", color=BRICK,
             label="帧级 Medoid E9c+ (全集 88.5%, AUROC=0.670)", zorder=3)
    ax2.plot(x2, accs_lin, marker="s", markersize=7.8, linewidth=2.4, linestyle="--", color=STEEL,
             label="线性均值集成 E9c (全集 89.5%, AUROC=0.547)", zorder=4)
    ax2.plot(x2, accs_hyst, marker="o", markersize=9.2, linewidth=3.0, linestyle="-", color=TEAL,
             label="滞回锁定共识 E9c++ (全集 93.0%, AUROC=0.709)", zorder=5)

    for xi, yh in zip(x2, accs_hyst):
        lbl = f"{yh:.2f}%" if xi == len(x2) - 1 else f"{yh:.1f}%"
        ax2.text(xi, yh + 0.45, lbl, ha="center", va="bottom", fontsize=11.6, fontweight="bold", color=TEAL, zorder=6)
    ax2.text(-0.08, accs_lin[0] + 0.25, f"{accs_lin[0]:.1f}%", ha="right", va="center", fontsize=11.2, fontweight="bold", color=STEEL)
    ax2.text(-0.08, accs_med[0] - 0.30, f"{accs_med[0]:.1f}%", ha="right", va="center", fontsize=11.2, fontweight="bold", color=BRICK)
    ax2.text(4.0, accs_lin[-1] - 0.55, f"{accs_lin[-1]:.1f}%", ha="center", va="top", fontsize=11.2, fontweight="bold", color=STEEL)

    ax2.text(-0.46, 99.3,
             "滞回锁定切模仅 0.42 次/局 · 均值 89.5%→93.0% · Top80% 达 96.25% · AUROC=0.709",
             ha="left", va="top", fontsize=11.2, fontweight="bold", color=TEAL,
             bbox=dict(boxstyle="round,pad=0.30", facecolor="#FFFFFF", edgecolor=TEAL, lw=1.0), zorder=6)

    style_ax(ax2, grid_axis="both", y_bounds=(84, 98))
    ax2.set_xticks(x2)
    ax2.set_xticklabels([f"执行 {c}% (n={nn})" for c, nn in zip(covs, ns_hyst)], fontsize=12.0, fontweight="bold")
    ax2.set_xlim(-0.56, 4.42)
    ax2.set_ylim(83.8, 100.2)
    ax2.set_ylabel("四色 200 局成功率 (% ↑)")
    ax2.legend(loc="lower right", frameon=True, facecolor="#FFFFFF", edgecolor="#EAE6DE", fontsize=10.8)
    ax2.set_title("B. 三种子共识演进：线性均值 vs 帧级 Medoid vs 滞回锁定 E9c++", color=INK, pad=10)

    fig.tight_layout(h_pad=1.8)
    fig.savefig(OUT_FIGS / "fig17_sim2real_degradation_and_ensemble.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def fig18_pusht_sota_and_e10_dr_rgbd():
    e5c = json.loads((EV / "ext_pusht_arch_compare_100.json").read_text(encoding="utf-8"))["paradigms"]
    e3p = json.loads((EV / "ext_e3_plus_pusht_sota.json").read_text(encoding="utf-8"))
    e10 = json.loads((EV / "ext_e10_sim2real_dr_rgbd.json").read_text(encoding="utf-8"))

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.6, 8.1), gridspec_kw={"height_ratios": [1.0, 1.05]})

    # ---------------- Panel A: PushT 120d/24K -> 240d/48K Scaling Crossover (71300-71399, n=100) ----------------
    groups_a = ["Diffusion (DDIM)", "Temporal / Coord ACT (+VisBrake)", "Flow Matching (OT-CFM)"]
    k_small = [
        e5c["diffusion_unet"]["standalone_71300_100"]["n_ok"],
        e5c["temporal_act_v448"]["vis_brake_71300_100"]["n_ok"],
        e5c["flow_matching"]["standalone_71300_100"]["n_ok"],
    ]
    k_large = [
        e3p["e5c_plus_full_strength_100"]["diff_r1_te_visbrake"]["n_ok"],
        e3p["e3_plus_act_v2"]["unseen_100_visbrake"]["n_ok"],
        e3p["e5c_plus_full_strength_100"]["flow_exec4"]["n_ok"],
    ]
    x_a = np.arange(len(groups_a))
    w_a = 0.30
    p_s, lo_s, hi_s = zip(*(wilson_err(k, 100) for k in k_small))
    p_l, lo_l, hi_l = zip(*(wilson_err(k, 100) for k in k_large))

    ax1.bar(x_a - w_a / 2, p_s, width=w_a, color=STEEL_SOFT, edgecolor=STEEL, linewidth=1.2,
            label="120 示范 · 24K/v448 (E3/E5c)", zorder=3)
    ax1.bar(x_a + w_a / 2, p_l, width=w_a, color=[SLATE, STEEL, TEAL], edgecolor=INK, linewidth=1.1,
            label="240 示范 · 48K 全量 (E3+/E5c+)", zorder=3)
    halo_errorbar(ax1, x_a - w_a / 2, p_s, yerr=[lo_s, hi_s], capsize=3.8)
    halo_errorbar(ax1, x_a + w_a / 2, p_l, yerr=[lo_l, hi_l], capsize=3.8)

    for xi, ps, his, pl, hil in zip(x_a, p_s, hi_s, p_l, hi_l):
        ax1.text(xi - w_a / 2, ps + his + 1.8, f"{ps:.0f}%", ha="center", va="bottom", fontsize=12.6, fontweight="bold", color=STEEL)
        col_l = TEAL if pl >= 92 else INK
        ax1.text(xi + w_a / 2, pl + hil + 1.8, f"{pl:.0f}%", ha="center", va="bottom", fontsize=12.8, fontweight="bold", color=col_l)

    ax1.annotate(
        "+32.0 pp 跨范式反超 · 64.1 Hz · 0 远距失败",
        xy=(2 + w_a / 2, 92.0 + hi_l[2] + 13.0),
        xytext=(1.55, 130.0),
        ha="center", va="center", fontsize=11.8, fontweight="bold", color=TEAL,
        bbox=dict(boxstyle="round,pad=0.30", facecolor="#FFFFFF", edgecolor=TEAL, lw=1.1),
        arrowprops=dict(arrowstyle="-|>", color=TEAL, lw=1.5, shrinkA=2, shrinkB=2),
        zorder=6,
    )
    style_ax(ax1, grid_axis="y", y_bounds=(0, 100))
    ax1.set_xticks(x_a)
    ax1.set_xticklabels(groups_a, fontsize=12.6, fontweight="bold")
    ax1.set_xlim(-0.55, 2.58)
    ax1.set_ylim(0, 145)
    ax1.set_yticks([0, 20, 40, 60, 80, 100])
    ax1.set_ylabel("未见带成功率 (% ↑, n=100)")
    ax1.legend(loc="upper left", frameon=True, facecolor="#FFFFFF", edgecolor="#EAE6DE", fontsize=11.6)
    ax1.set_title("A. PushT 零重置跨范式缩放交叉（120 → 240 示范）", color=INK, pad=10)

    # ---------------- Panel B: E10 Full-Spectrum DR & 3D RGB-D Stress Test (n=50 x 5 + 250) ----------------
    suites_b = [
        ("s1_unseen_color_light", "s1 跨色\n+光照", 50),
        ("s2_cam_extrinsic", "s2 外参\n±3cm/4°", 50),
        ("s3_table_albedo", "s3 未见\n桌面色", 50),
        ("s4_physics_shift", "s4 质量\n+摩擦", 50),
        ("s5_combined_extreme", "s5 五重\n极端", 50),
        ("overall_250", "全套总分\n(n=250)", 250),
    ]
    sum_d = e10["summary"]
    mc_d = e10["mcnemar"]
    x_b = np.arange(len(suites_b))
    w_b = 0.255

    e4_stats = [wilson_err(sum_d["frozen_e4"][k]["n_ok"], nn) for k, _, nn in suites_b]
    d8_stats = [wilson_err(sum_d["dr_rgb_8ch"][k]["n_ok"], nn) for k, _, nn in suites_b]
    d10_stats = [wilson_err(sum_d["dr_rgbd_10ch"][k]["n_ok"], nn) for k, _, nn in suites_b]

    pe4, lo_e4, hi_e4 = zip(*e4_stats)
    pd8, lo_d8, hi_d8 = zip(*d8_stats)
    pd10, lo_d10, hi_d10 = zip(*d10_stats)

    ax2.bar(x_b - w_b, pe4, width=w_b, color=SLATE, edgecolor=INK, linewidth=0.9,
            label="冻结 E4 (8ch 无DR)", zorder=3)
    ax2.bar(x_b, pd8, width=w_b, color=STEEL, edgecolor=INK, linewidth=0.9,
            label="DR-8ch (z=0 视觉DR)", zorder=3)
    ax2.bar(x_b + w_b, pd10, width=w_b, color=TEAL, edgecolor=INK, linewidth=1.0,
            label="DR-RGBD-10ch (z=0+深度)", zorder=3)

    halo_errorbar(ax2, x_b - w_b, pe4, yerr=[lo_e4, hi_e4], capsize=2.8)
    halo_errorbar(ax2, x_b, pd8, yerr=[lo_d8, hi_d8], capsize=2.8)
    halo_errorbar(ax2, x_b + w_b, pd10, yerr=[lo_d10, hi_d10], capsize=2.8)

    for i, ((sk, _, _), v4, h4, v8, h8, v10, h10) in enumerate(zip(suites_b, pe4, hi_e4, pd8, hi_d8, pd10, hi_d10)):
        lbl4 = f"{v4:.1f}" if sk == "overall_250" else f"{v4:.0f}"
        lbl8 = f"{v8:.1f}" if sk == "overall_250" else f"{v8:.0f}"
        ax2.text(i - w_b, v4 + h4 + 1.5, lbl4, ha="center", va="bottom", fontsize=11.4, fontweight="bold", color=SLATE)
        ax2.text(i, v8 + h8 + 1.5, lbl8, ha="center", va="bottom", fontsize=11.4, fontweight="bold", color=STEEL)
        p_e4 = mc_d[sk]["p_rgbd10_vs_e4"]
        star = "***" if p_e4 < 0.001 else ("**" if p_e4 < 0.01 else "")
        lbl10 = f"{v10:.1f}%" if sk == "overall_250" else f"{v10:.0f}{star}"
        ax2.text(i + w_b, v10 + h10 + 1.5, lbl10, ha="center", va="bottom", fontsize=11.6, fontweight="bold", color=TEAL)

    ax2.text(
        2.50, 123.0,
        "破除 CVAE 捷径 (KL=0.541→z=0)：总分 122→147→183/250 (p<1e-6) · 未见桌面 10%→50% (5×)",
        ha="center", va="top", fontsize=11.4, fontweight="bold", color=TEAL,
        bbox=dict(boxstyle="round,pad=0.28", facecolor="#FFFFFF", edgecolor=TEAL, lw=1.0), zorder=6,
    )
    style_ax(ax2, grid_axis="y", y_bounds=(0, 100))
    ax2.set_xticks(x_b)
    ax2.set_xticklabels([lbl for _, lbl, _ in suites_b], fontsize=12.4, fontweight="bold")
    ax2.set_xlim(-0.55, 5.55)
    ax2.set_ylim(0, 144)
    ax2.set_yticks([0, 20, 40, 60, 80, 100])
    ax2.set_ylabel("Sim-to-Real 成功率 (% ↑)")
    ax2.legend(loc="upper center", bbox_to_anchor=(0.50, 0.995), ncol=3, frameon=True,
               facecolor="#FFFFFF", edgecolor="#EAE6DE", fontsize=11.4, columnspacing=1.2, handletextpad=0.5)
    ax2.set_title("B. E10 全谱 DR 与 3D 深度几何跨五维 Sim-to-Real 压测 (n=250)", color=INK, pad=10)

    fig.tight_layout(h_pad=1.8)
    fig.savefig(OUT_FIGS / "fig18_pusht_sota_and_e10_dr_rgbd.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def fig19_edge_deployment_compression():
    e11_path = EV / "ext_e11_edge_deployment.json"
    if not e11_path.is_file():
        print("[SKIP] fig19: ext_e11_edge_deployment.json not found yet")
        return
    d = json.loads(e11_path.read_text(encoding="utf-8"))
    sm = d["summary"]
    order = [
        ("fp32_full", "Full\nFP32"),
        ("strip_fp32", "CVAE\nStrip"),
        ("strip_fp16", "Strip+\nFP16"),
        ("strip_int8", "Strip+\nINT8"),
        ("prune_20", "L1剪枝\n20%"),
        ("prune_35", "L1剪枝\n35%"),
        ("prune_50", "L1剪枝\n50%"),
    ]
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.6, 8.2), gridspec_kw={"height_ratios": [1.05, 1.0]})

    # Panel A: Real MuJoCo Closed-Loop Success across 3 Tasks + Overall 60-ep Curve
    x = np.arange(len(order))
    w = 0.25
    lift_p = [sm[k]["lift_20"]["rate"] * 100.0 for k, _ in order]
    c4_p = [sm[k]["coord4c_20"]["rate"] * 100.0 for k, _ in order]
    pt_p = [sm[k]["pusht_20"]["rate"] * 100.0 for k, _ in order]
    tot_p = [sm[k]["overall"]["rate"] * 100.0 for k, _ in order]
    tot_lo = [(sm[k]["overall"]["rate"] - sm[k]["overall"]["ci_lo"]) * 100.0 for k, _ in order]
    tot_hi = [(sm[k]["overall"]["ci_hi"] - sm[k]["overall"]["rate"]) * 100.0 for k, _ in order]

    ax1.bar(x - w, lift_p, width=w, color=STEEL, edgecolor="#FFFFFF", label="Lift v456 (n=20)", zorder=3)
    ax1.bar(x, c4_p, width=w, color=TEAL, edgecolor="#FFFFFF", label="四色 CoordConv (n=20)", zorder=3)
    ax1.bar(x + w, pt_p, width=w, color=OCHRE, edgecolor="#FFFFFF", label="PushT v448 (n=20)", zorder=3)
    ax1.plot(x, tot_p, color=INK, marker="o", ms=7.0, linewidth=2.4, label="60 局配对总均 (±95% CI)", zorder=5)
    halo_errorbar(ax1, x, tot_p, yerr=[tot_lo, tot_hi], capsize=3.2)
    for i, (k, _) in enumerate(order):
        o = sm[k]["overall"]
        p_val = o["p_mcnemar_vs_fp32"]
        star = "***" if p_val < 0.001 else ("**" if p_val < 0.01 else ("*" if p_val < 0.05 else ""))
        top_y = max(lift_p[i], c4_p[i], pt_p[i], tot_p[i] + tot_hi[i])
        y_txt = top_y + (3.2 if i < 6 else 5.0)
        ax1.text(i, y_txt, f"{tot_p[i]:.1f}%{star}", ha="center", va="bottom",
                 fontsize=11.8, fontweight="bold", color=BRICK if star else INK,
                 bbox=dict(boxstyle="round,pad=0.18", facecolor="#FFFFFF", edgecolor="none", alpha=0.88), zorder=7)

    style_ax(ax1, grid_axis="y", y_bounds=(0, 100))
    ax1.set_xlim(-0.55, 6.65)
    ax1.set_xticks(x)
    ax1.set_xticklabels([lbl for _, lbl in order], fontsize=12.4, fontweight="bold")
    ax1.set_ylim(0, 136)
    ax1.set_yticks([0, 20, 40, 60, 80, 100])
    ax1.set_ylabel("MuJoCo 闭环成功率 (% ↑)")
    ax1.legend(loc="upper center", ncol=4, frameon=True, facecolor="#FFFFFF", edgecolor="#EAE6DE", fontsize=11.0, columnspacing=1.0)
    ax1.set_title("A. E11 零重训压缩/量化/剪枝闭环保真率（60 局配对 × 7 档）", color=INK, pad=10)

    # Panel B: Disk Footprint (MB) & Pure-CPU Control Bandwidth (Hz vs 20 Hz real-time line)
    disks = [sm[k]["disk_mb"] for k, _ in order]
    hzs = [sm[k]["control_hz"] for k, _ in order]
    l1s = [sm[k]["chunk_l1_drift"] for k, _ in order]
    bar_cols = [SLATE, STEEL_SOFT, TEAL, OCHRE, SAND, SAND, BRICK]
    bars = ax2.bar(x, disks, width=0.50, color=bar_cols, edgecolor=INK, linewidth=0.85, alpha=0.88, label="权重体积 (MB ↓)", zorder=3)
    for b, mb, cx in zip(bars, disks, [sm[k]["compression_x"] for k, _ in order]):
        lbl = f"{mb:.1f}MB\n({cx:.2f}×)" if cx > 1.05 else f"{mb:.1f}MB"
        ax2.text(b.get_x() + b.get_width() / 2, mb + 0.8, lbl, ha="center", va="bottom", fontsize=11.2, fontweight="bold", color=INK)

    ax2.set_ylim(0, 56)
    ax2.set_yticks([0, 10, 20, 30, 40])
    ax2.set_ylabel("权重磁盘体积 (MB ↓)", color=INK)
    ax2.set_xticks(x)
    ax2.set_xticklabels([lbl for _, lbl in order], fontsize=12.4, fontweight="bold")
    style_ax(ax2, grid_axis="y")

    ax2r = ax2.twinx()
    ax2r.spines["top"].set_visible(False)
    ax2r.spines["left"].set_visible(False)
    ax2r.plot(x, hzs, color=NAVY_BAR, marker="D", ms=6.8, linewidth=2.4, linestyle="--", label="纯 CPU 控制频率 (Hz ↑)", zorder=5)
    ax2r.axhline(20.0, color=BRICK, linestyle=":", linewidth=1.8, zorder=4)
    ax2r.text(len(order) - 0.55, 24.0, "20 Hz 真机实时线 (50 ms)", ha="right", va="bottom",
              fontsize=11.6, fontweight="bold", color=BRICK,
              bbox=dict(boxstyle="round,pad=0.20", facecolor="#FFFFFF", edgecolor="none", alpha=0.85))
    for i, (hz, l1) in enumerate(zip(hzs, l1s)):
        ax2r.text(i, hz + 6.0, f"{hz:.0f} Hz", ha="center", va="bottom", fontsize=11.5, fontweight="bold", color=NAVY_BAR)
    ax2r.set_ylim(0, max(max(hzs) * 1.38, 76))
    ax2r.set_ylabel("纯 CPU 带宽 (Hz ↑ · 4 线程)", color=NAVY_BAR)
    ax2r.tick_params(axis="y", labelcolor=NAVY_BAR)

    h1, l1_ = ax2.get_legend_handles_labels()
    h2, l2_ = ax2r.get_legend_handles_labels()
    ax2.legend(h1 + h2, l1_ + l2_, loc="upper center", ncol=2, frameon=True, facecolor="#FFFFFF", edgecolor="#EAE6DE", fontsize=11.4)
    ax2.set_title("B. 边缘存储压缩、纯 CPU 实时控制频率与量化权衡", color=INK, pad=10)

    fig.tight_layout(h_pad=1.8)
    fig.savefig(OUT_FIGS / "fig19_edge_deployment_compression.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def fig20_causal_rgbd_decoupling():
    e12_path = EV / "ext_e12_causal_rgbd.json"
    if not e12_path.is_file():
        print("[SKIP] fig20: ext_e12_causal_rgbd.json not found yet")
        return
    d = json.loads(e12_path.read_text(encoding="utf-8"))
    sm = d["summary"]
    mc = d["mcnemar"]

    suites = [
        ("s1_unseen_color_light", "s1\n跨色+光照"),
        ("s2_cam_extrinsic", "s2\n外参偏移"),
        ("s3_table_albedo", "s3\n未见桌面"),
        ("s4_physics_shift", "s4\n物理偏移"),
        ("s5_combined_extreme", "s5\n五重极寒"),
        ("s6_rgb_blackout", "s6\n0.0×断RGB"),
        ("s7_depth_dropout", "s7\nD=0断深度"),
    ]
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.6, 8.4), gridspec_kw={"height_ratios": [1.08, 1.0]})

    # Panel A: 7-Suite Grouped Bar Comparison (4 core variants)
    x = np.arange(len(suites))
    w = 0.195
    series = [
        ("e10_dr_rgbd_10ch", "E10 早期融合 10ch (7.58M)", SLATE, "#FFFFFF", 0.7),
        ("e12a_depth_only", "E12a 纯几何 Geo-8ch (7.57M)", STEEL_SOFT, "#FFFFFF", 0.7),
        ("e12b_early_moddrop", "E12b 早期融合+ModDrop (7.58M)", OCHRE, "#FFFFFF", 0.7),
        ("e12c_cmd_rgbd", "E12c CMD-RGBD-ACT 本文双流 (6.92M)", TEAL, INK, 1.0),
    ]
    ax1.axvspan(4.5, 6.58, color="#F9F1EF", alpha=0.55, zorder=0)
    ax1.axvline(4.5, color=BRICK, linestyle="--", linewidth=1.4, alpha=0.75, zorder=2)
    ax1.text(2.0, 117.0, "Sim-to-Real 五大扰动套件 (n=250)", ha="center", va="center",
             fontsize=12.0, fontweight="bold", color=NAVY_BAR,
             bbox=dict(boxstyle="round,pad=0.28", facecolor="#F1F4F6", edgecolor="#C9D6E0", linewidth=0.9))
    ax1.text(5.52, 117.0, "单传感器全失效 (n=100)", ha="center", va="center",
             fontsize=12.0, fontweight="bold", color=BRICK,
             bbox=dict(boxstyle="round,pad=0.28", facecolor="#F9F1EF", edgecolor="#DFB8B2", linewidth=0.9))

    offsets = [-1.5 * w, -0.5 * w, 0.5 * w, 1.5 * w]
    for off, (mk, lbl, col, ec, lw) in zip(offsets, series):
        vals = [sm[mk][sk]["rate"] * 100.0 for sk, _ in suites]
        ax1.bar(x + off, vals, width=w, color=col, edgecolor=ec, linewidth=lw, label=lbl, zorder=3)
        if mk == "e12c_cmd_rgbd":
            for i, (v, (sk, _)) in enumerate(zip(vals, suites)):
                p_val = mc[sk]["p_e12c_vs_e10"]
                star = "***" if (p_val < 0.001 and v > sm["e10_dr_rgbd_10ch"][sk]["rate"] * 100.0) else ""
                x_shift = -0.14 if i == 4 else (0.08 if i == 6 else 0.0)
                ax1.text(i + off + x_shift, v + 2.4, f"{v:.0f}%{star}", ha="center", va="bottom",
                         fontsize=11.4, fontweight="bold", color=TEAL if i != 6 else INK, zorder=6)
        elif mk == "e10_dr_rgbd_10ch":
            for i in (2, 4, 5):
                v = vals[i]
                ax1.text(i + off, v + 2.2, f"{v:.0f}%", ha="center", va="bottom",
                         fontsize=11.2, fontweight="bold", color=BRICK, zorder=6)
        elif mk == "e12a_depth_only":
            ax1.text(6 + off, 2.5, "0%", ha="center", va="bottom", fontsize=11.4, fontweight="bold", color=BRICK, zorder=6)

    style_ax(ax1, grid_axis="y", y_bounds=(0, 100))
    ax1.set_xlim(-0.55, 6.68)
    ax1.set_ylim(0, 152)
    ax1.set_yticks([0, 20, 40, 60, 80, 100])
    ax1.set_xticks(x)
    ax1.set_xticklabels([lbl for _, lbl in suites], fontsize=12.4, fontweight="bold")
    ax1.set_ylabel("MuJoCo 闭环成功率 (% ↑)")
    ax1.legend(loc="upper center", ncol=2, frameon=True, facecolor="#FFFFFF", edgecolor="#EAE6DE", fontsize=11.2)
    ax1.set_title("A. E12 正交双流 RGB-D 受控消融：7 套件压测（50 局/套件）", color=INK, pad=10)

    # Panel B: Complete 6-Policy 250-Suite vs 350-Overall Summary (including E12d/E12e honest negative ablations)
    pols = [
        ("e10_dr_rgbd_10ch", "E10 早期融合\n(7.58M)"),
        ("e12b_early_moddrop", "E12b 早期+Mod\n(7.58M)"),
        ("e12a_depth_only", "E12a 纯几何\n(7.57M)"),
        ("e12c_cmd_rgbd", "E12c 本文双流\n(6.92M · #1)"),
        ("e12d_cmd_rgbd_v2", "E12d 硬掩码\n(阴性消融)"),
        ("e12e_cmd_rgbd_softgate", "E12e 饱和门\n(阴性消融)"),
    ]
    xp = np.arange(len(pols))
    wb = 0.34
    v250 = [sm[k]["e10_5suites_250"]["rate"] * 100.0 for k, _ in pols]
    lo250 = [(sm[k]["e10_5suites_250"]["rate"] - sm[k]["e10_5suites_250"]["ci95"][0]) * 100.0 for k, _ in pols]
    hi250 = [(sm[k]["e10_5suites_250"]["ci95"][1] - sm[k]["e10_5suites_250"]["rate"]) * 100.0 for k, _ in pols]
    v350 = [sm[k]["overall_350"]["rate"] * 100.0 for k, _ in pols]
    lo350 = [(sm[k]["overall_350"]["rate"] - sm[k]["overall_350"]["ci95"][0]) * 100.0 for k, _ in pols]
    hi350 = [(sm[k]["overall_350"]["ci95"][1] - sm[k]["overall_350"]["rate"]) * 100.0 for k, _ in pols]

    c250 = [SLATE, OCHRE, STEEL_SOFT, TEAL, "#E2A59B", "#E2A59B"]
    c350 = ["#57534C", "#9A6E2A", STEEL, NAVY_BAR, BRICK, BRICK]
    ax2.bar(xp - wb / 2, v250, width=wb, color=c250, edgecolor="#FFFFFF", linewidth=0.9, label="Sim-to-Real 五套件 (250 局)", zorder=3)
    ax2.bar(xp + wb / 2, v350, width=wb, color=c350, edgecolor=INK, linewidth=0.9, label="七套件总均 (350 局 · 含断传感)", zorder=3)
    halo_errorbar(ax2, xp - wb / 2, v250, yerr=[lo250, hi250], capsize=3.0)
    halo_errorbar(ax2, xp + wb / 2, v350, yerr=[lo350, hi350], capsize=3.0)

    for i in range(len(pols)):
        ax2.text(xp[i] - wb / 2, v250[i] + hi250[i] + 2.2, f"{v250[i]:.1f}", ha="center", va="bottom",
                 fontsize=11.4, fontweight="bold", color=TEAL if i == 3 else INK, zorder=6)
        ax2.text(xp[i] + wb / 2, v350[i] + hi350[i] + 2.2, f"{v350[i]:.1f}", ha="center", va="bottom",
                 fontsize=11.4, fontweight="bold", color=NAVY_BAR if i == 3 else (BRICK if i >= 4 else INK), zorder=6)

    ax2.axvline(3.5, color=BRICK, linestyle=":", linewidth=1.4, alpha=0.8, zorder=2)
    ax2.text(4.52, 72.0, "诚实阴性消融边界\nBCE 辅助门控损毁小样本空间泛化\n(虽实现 0%/99% 门控切换)",
             ha="center", va="center", fontsize=11.2, color=BRICK, fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#F9F1EF", edgecolor="#DFB8B2", linewidth=1.0))

    style_ax(ax2, grid_axis="y", y_bounds=(0, 100))
    ax2.set_xlim(-0.58, 5.58)
    ax2.set_ylim(0, 134)
    ax2.set_yticks([0, 20, 40, 60, 80, 100])
    ax2.set_xticks(xp)
    ax2.set_xticklabels([lbl for _, lbl in pols], fontsize=12.0, fontweight="bold")
    ax2.set_ylabel("总成功率 (% ↑ · ±95% CI)")
    ax2.legend(loc="upper center", ncol=2, frameon=True, facecolor="#FFFFFF", edgecolor="#EAE6DE", fontsize=11.4)
    ax2.set_title("B. 6 策略 2,100 局汇总与门控阴性边界（E12c p < 1e-16）", color=INK, pad=10)

    fig.tight_layout(h_pad=1.8)
    fig.savefig(OUT_FIGS / "fig20_causal_rgbd_decoupling.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def fig21_e13_sym_cmd_rgbd():
    import matplotlib.patheffects as mpe

    e13_path = EV / "ext_e13_sym_cmd_rgbd.json"
    e12_path = EV / "ext_e12_causal_rgbd.json"
    if not e13_path.is_file() or not e12_path.is_file():
        print("[SKIP] fig21: ext_e13_sym_cmd_rgbd.json or ext_e12_causal_rgbd.json missing")
        return
    d13 = json.loads(e13_path.read_text(encoding="utf-8"))
    if "e13c_pr_dual_expert" not in d13.get("summary", {}):
        print("[SKIP] fig21: e13c_pr_dual_expert not yet in ext_e13_sym_cmd_rgbd.json")
        return
    d12 = json.loads(e12_path.read_text(encoding="utf-8"))
    s13, s12 = d13["summary"], d12["summary"]
    mc13 = d13.get("mcnemar", {})
    halo = [mpe.withStroke(linewidth=2.6, foreground="#FFFFFF")]

    suites = [
        ("s1_unseen_color_light", "s1\n跨色+光照"),
        ("s2_cam_extrinsic", "s2\n外参偏移"),
        ("s3_table_albedo", "s3\n未见桌面"),
        ("s4_physics_shift", "s4\n物理偏移"),
        ("s5_combined_extreme", "s5\n五重极寒"),
        ("s6_rgb_blackout", "s6\n0.0×断RGB"),
        ("s7_depth_dropout", "s7\nD=0断深度"),
    ]
    fig = plt.figure(figsize=(11.6, 8.9))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.10, 1.0], width_ratios=[1.10, 1.0], hspace=0.40, wspace=0.30)
    ax1 = fig.add_subplot(gs[0, :])
    ax2 = fig.add_subplot(gs[1, 0])
    ax3 = fig.add_subplot(gs[1, 1])

    # Panel A: 7-Suite Comparison (E10 Early, E12c CMD, E13b Shared-Dec Neg, E13c PR-Dual-Expert)
    x = np.arange(len(suites))
    w = 0.18
    series = [
        (s12, "e10_dr_rgbd_10ch", "E10 早期融合 10ch (7.58M)", SLATE, "#FFFFFF", 0.7),
        (s12, "e12c_cmd_rgbd", "E12c CMD-RGBD (6.92M · 单向)", STEEL_SOFT, "#FFFFFF", 0.7),
        (s13, "e13b_sym_cmd_full", "E13b 共享解码双流 (6.94M · 阴性)", OCHRE, "#FFFFFF", 0.7),
        (s13, "e13c_pr_dual_expert", "E13c 物理路由双专家 (5.76M · 双向)", TEAL, INK, 1.05),
    ]
    ax1.axvspan(4.5, 6.58, ymin=0.0, ymax=128.0 / 158.0, color="#F9F1EF", alpha=0.55, zorder=0)
    ax1.plot([4.5, 4.5], [0, 128.0], color=BRICK, linestyle="--", linewidth=1.4, alpha=0.75, zorder=2)
    ax1.text(2.0, 120.0, "Sim-to-Real 五大扰动套件 (n=250)", ha="center", va="center",
             fontsize=11.6, fontweight="bold", color=NAVY_BAR,
             bbox=dict(boxstyle="round,pad=0.25", facecolor="#F1F4F6", edgecolor="#C9D6E0", linewidth=0.9))
    ax1.text(5.52, 120.0, "双向单传感器全失效 (n=100)", ha="center", va="center",
             fontsize=11.6, fontweight="bold", color=BRICK,
             bbox=dict(boxstyle="round,pad=0.25", facecolor="#F9F1EF", edgecolor="#DFB8B2", linewidth=0.9))

    offsets = [-1.5 * w, -0.5 * w, 0.5 * w, 1.5 * w]
    for off, (src, mk, lbl, col, ec, lw) in zip(offsets, series):
        vals = [src[mk][sk]["rate"] * 100.0 for sk, _ in suites]
        ax1.bar(x + off, vals, width=w, color=col, edgecolor=ec, linewidth=lw, label=lbl, zorder=3)
        if mk == "e13c_pr_dual_expert":
            for i, (v, (sk, _)) in enumerate(zip(vals, suites)):
                pv = mc13.get(sk, {}).get("p_e13c_vs_e12c_cmd_rgbd", 1.0)
                star = "***" if (pv < 0.001 and v > s12["e12c_cmd_rgbd"][sk]["rate"] * 100.0) else (
                    "**" if (pv < 0.01 and v > s12["e12c_cmd_rgbd"][sk]["rate"] * 100.0) else ""
                )
                ax1.text(i + off, v + 2.2, f"{v:.0f}%{star}", ha="center", va="bottom",
                         fontsize=10.6, fontweight="bold", color=TEAL, path_effects=halo, zorder=6)
        elif mk == "e13b_sym_cmd_full":
            ax1.text(6 + off, vals[6] + 2.2, f"{vals[6]:.0f}%", ha="center", va="bottom",
                     fontsize=9.2, fontweight="bold", color=BRICK, path_effects=halo, zorder=6)
        elif mk == "e12c_cmd_rgbd":
            ax1.text(6 + off, vals[6] + 2.2, f"{vals[6]:.0f}%", ha="center", va="bottom",
                     fontsize=9.2, fontweight="bold", color=STEEL, path_effects=halo, zorder=6)

    style_ax(ax1, grid_axis="y", y_bounds=(0, 100))
    ax1.set_xlim(-0.55, 6.65)
    ax1.set_ylim(0, 158)
    ax1.set_yticks([0, 20, 40, 60, 80, 100])
    ax1.set_xticks(x)
    ax1.set_xticklabels([lbl for _, lbl in suites], fontsize=12.0, fontweight="bold")
    ax1.set_ylabel("闭环成功率 (% ↑)")
    leg1 = ax1.legend(loc="upper center", ncol=2, frameon=True, facecolor="#FFFFFF", framealpha=1.0, edgecolor="#D8D2C7", fontsize=10.8)
    leg1.set_zorder(10)
    ax1.set_title("A. E13 双向单传感器容错 7 套件压测（E13c 参数量 -24.1%，无 BCE 门控）", color=INK, pad=10)

    # Panel B1: 5-Suite vs 7-Suite Overall + s7(D=0) Comparison
    pols = [
        (s12, "e10_dr_rgbd_10ch", "E10\n早期10ch"),
        (s12, "e12c_cmd_rgbd", "E12c\nCMD单向"),
        (s13, "e13a_sym_zerofill", "E13a\n共享零填"),
        (s13, "e13b_sym_cmd_full", "E13b\n共享MASK"),
        (s13, "e13c_pr_dual_expert", "E13c\n双专家#1"),
    ]
    xp = np.arange(len(pols))
    wb = 0.22
    step_x = 0.245
    v5 = [src[k]["e10_5suites_250"]["rate"] * 100.0 for src, k, _ in pols]
    v7 = [src[k]["overall_350"]["rate"] * 100.0 for src, k, _ in pols]
    lo7 = [(src[k]["overall_350"]["rate"] - src[k]["overall_350"]["ci95"][0]) * 100.0 for src, k, _ in pols]
    hi7 = [(src[k]["overall_350"]["ci95"][1] - src[k]["overall_350"]["rate"]) * 100.0 for src, k, _ in pols]
    vd0 = [src[k]["s7_depth_dropout"]["rate"] * 100.0 for src, k, _ in pols]

    ax2.bar(xp - step_x, v5, width=wb, color=STEEL_SOFT, edgecolor="#FFFFFF", linewidth=0.8, label="5套件 Sim2Real", zorder=3)
    ax2.bar(xp, v7, width=wb, color=NAVY_BAR, edgecolor=INK, linewidth=0.85, label="7套件总均 (±CI)", zorder=3)
    ax2.bar(xp + step_x, vd0, width=wb, color=TEAL, edgecolor=INK, linewidth=0.85, label="s7 断深度 (D=0)", zorder=3)
    halo_errorbar(ax2, xp, v7, yerr=[lo7, hi7], capsize=2.5)
    for i in range(len(pols)):
        y7_lbl = max(v7[i] + hi7[i] + 2.2, v5[i] + 2.2 if v5[i] > v7[i] + hi7[i] else 0.0)
        ax2.text(xp[i], y7_lbl, f"{v7[i]:.1f}", ha="center", va="bottom",
                 fontsize=8.8, fontweight="bold", color=NAVY_BAR, path_effects=halo, zorder=7)
        x_d0 = xp[i] + step_x + (0.04 if i in (0, 4) else 0.0)
        ax2.text(x_d0, vd0[i] + 2.2, f"{vd0[i]:.0f}", ha="center", va="bottom",
                 fontsize=8.8, fontweight="bold", color=TEAL if i == 4 else BRICK, path_effects=halo, zorder=7)

    style_ax(ax2, grid_axis="y", y_bounds=(0, 100))
    ax2.set_xlim(-0.56, len(pols) - 0.42)
    ax2.set_ylim(0, 146)
    ax2.set_yticks([0, 20, 40, 60, 80, 100])
    ax2.set_xticks(xp)
    ax2.set_xticklabels([lbl for _, _, lbl in pols], fontsize=10.4, fontweight="bold")
    ax2.set_ylabel("成功率 (% ↑)")
    leg2 = ax2.legend(loc="upper center", ncol=2, frameon=True, facecolor="#FFFFFF", framealpha=1.0, edgecolor="#D8D2C7", fontsize=9.2)
    leg2.set_zorder(10)
    ax2.set_title("B1. 七套件总均与断深度对比", color=INK, pad=10)

    # Panel B2: Mechanistic Attention Allocation Telemetry on s6 (RGB=0) & s7 (D=0)
    cats = ["E13b 共享\ns6 断RGB", "E13b 共享\ns7 断深度", "E13c 硬路由\ns6 断RGB", "E13c 硬路由\ns7 断深度"]
    a_geo = [
        s13["e13b_sym_cmd_full"]["s6_rgb_blackout"]["mean_attn_geo"] * 100.0,
        s13["e13b_sym_cmd_full"]["s7_depth_dropout"]["mean_attn_geo"] * 100.0,
        s13["e13c_pr_dual_expert"]["s6_rgb_blackout"]["mean_attn_geo"] * 100.0,
        s13["e13c_pr_dual_expert"]["s7_depth_dropout"]["mean_attn_geo"] * 100.0,
    ]
    a_rgb = [
        s13["e13b_sym_cmd_full"]["s6_rgb_blackout"]["mean_attn_rgb"] * 100.0,
        s13["e13b_sym_cmd_full"]["s7_depth_dropout"]["mean_attn_rgb"] * 100.0,
        s13["e13c_pr_dual_expert"]["s6_rgb_blackout"]["mean_attn_rgb"] * 100.0,
        s13["e13c_pr_dual_expert"]["s7_depth_dropout"]["mean_attn_rgb"] * 100.0,
    ]
    xm = np.arange(len(cats))
    ax3.bar(xm, a_geo, width=0.64, color=STEEL, edgecolor="#FFFFFF", linewidth=0.9, label="几何流权重 (Geo)", zorder=3)
    ax3.bar(xm, a_rgb, width=0.64, bottom=a_geo, color=TEAL, edgecolor="#FFFFFF", linewidth=0.9, label="视觉流权重 (RGB)", zorder=3)
    for i in range(len(cats)):
        if a_geo[i] >= 25.0:
            lbl_g = "Geo\n100%" if a_geo[i] > 99.5 else f"Geo\n{a_geo[i]:.1f}%"
            ax3.text(xm[i], a_geo[i] * 0.5, lbl_g, ha="center", va="center",
                     fontsize=9.6, fontweight="bold", color="#FFFFFF", zorder=6)
        if a_rgb[i] >= 25.0:
            lbl_r = "RGB\n100%" if a_rgb[i] > 99.5 else f"RGB\n{a_rgb[i]:.1f}%"
            ax3.text(xm[i], a_geo[i] + a_rgb[i] * 0.5, lbl_r, ha="center", va="center",
                     fontsize=9.6, fontweight="bold", color="#FFFFFF", zorder=6)
        elif a_rgb[i] > 1.0:
            ax3.text(xm[i], a_geo[i] + a_rgb[i] + 2.0, f"RGB {a_rgb[i]:.1f}%", ha="center", va="bottom",
                     fontsize=8.6, fontweight="bold", color=TEAL, path_effects=halo, zorder=6)
    ax3.annotate(
        "共享解码器劫持死Geo (s7仅22%!)",
        xy=(1.32, 62.0), xytext=(1.55, 121.0),
        ha="center", va="center", fontsize=9.4, fontweight="bold", color=BRICK,
        bbox=dict(boxstyle="round,pad=0.25", facecolor="#F9F1EF", edgecolor="#DFB8B2", linewidth=0.9),
        arrowprops=dict(arrowstyle="->", color=BRICK, lw=1.35, connectionstyle="arc3,rad=-0.20"),
        zorder=8,
    )
    style_ax(ax3, grid_axis="y", y_bounds=(0, 100))
    ax3.set_xlim(-0.55, 3.55)
    ax3.set_ylim(0, 148)
    ax3.set_yticks([0, 25, 50, 75, 100])
    ax3.set_xticks(xm)
    ax3.set_xticklabels(cats, fontsize=9.4, fontweight="bold")
    ax3.set_ylabel("模态路由 / 注意力占比 (%)")
    leg3 = ax3.legend(loc="upper center", ncol=2, frameon=True, facecolor="#FFFFFF", framealpha=1.0, edgecolor="#D8D2C7", fontsize=9.2)
    leg3.set_zorder(10)
    ax3.set_title("B2. 机理解剖：共享劫持 vs 物理零参路由", color=INK, pad=10)

    fig.savefig(OUT_FIGS / "fig21_e13_sym_cmd_rgbd.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def fig22_e14_pusht_dualstream():
    import matplotlib.patheffects as mpe

    e14_path = EV / "ext_e14_pusht_dualstream.json"
    if not e14_path.is_file():
        print("[SKIP] fig22: ext_e14_pusht_dualstream.json not found yet")
        return
    d = json.loads(e14_path.read_text(encoding="utf-8"))
    sm = d["summary"]
    mc = d.get("mcnemar", {})
    halo = [mpe.withStroke(linewidth=2.6, foreground="#FFFFFF")]

    suites = [
        ("p1_clean", "p1\n标准零重置"),
        ("p2_sim2real_dark_table", "p2\n暗桌面 Sim2Real"),
        ("p3_rgb_blackout", "p3\n断 RGB (0.0×)"),
        ("p4_depth_dropout", "p4\n断深度 (D=0)"),
    ]
    fig = plt.figure(figsize=(11.6, 8.9))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.10, 1.0], width_ratios=[1.12, 1.0], hspace=0.40, wspace=0.30)
    ax1 = fig.add_subplot(gs[0, :])
    ax2 = fig.add_subplot(gs[1, 0])
    ax3 = fig.add_subplot(gs[1, 1])

    # Panel A: 4-Suite Grouped Bar (ACT Early vs Dual, Flow Early vs Dual)
    x = np.arange(len(suites))
    w = 0.185
    series = [
        ("e14a_pusht_early_act", "E14a Early-ACT (5.23M)", SLATE, "#FFFFFF", 0.7),
        ("e14b_pusht_sym_act", "E14b PR-Dual-ACT (4.38M · -16%)", TEAL, INK, 1.0),
        ("e14c_pusht_early_flow", "E14c Early-Flow (12.96M)", OCHRE, "#FFFFFF", 0.7),
        ("e14d_pusht_sym_flow", "E14d PR-Dual-Flow (10.92M · -16%)", NAVY_BAR, INK, 1.0),
    ]
    ax1.axvspan(1.5, 3.58, ymin=0.0, ymax=128.0 / 158.0, color="#F9F1EF", alpha=0.52, zorder=0)
    ax1.plot([1.5, 1.5], [0, 128.0], color=BRICK, linestyle="--", linewidth=1.35, alpha=0.75, zorder=2)
    ax1.text(0.5, 120.0, "常态与暗桌面域偏移 (n=100/策略)", ha="center", va="center",
             fontsize=11.4, fontweight="bold", color=NAVY_BAR,
             bbox=dict(boxstyle="round,pad=0.25", facecolor="#F1F4F6", edgecolor="#C9D6E0", linewidth=0.9))
    ax1.text(2.5, 120.0, "单传感器全失效容错 (n=100/策略)", ha="center", va="center",
             fontsize=11.4, fontweight="bold", color=BRICK,
             bbox=dict(boxstyle="round,pad=0.25", facecolor="#F9F1EF", edgecolor="#DFB8B2", linewidth=0.9))

    offsets = [-1.5 * w, -0.5 * w, 0.5 * w, 1.5 * w]
    for off, (mk, lbl, col, ec, lw) in zip(offsets, series):
        vals = [sm[mk][sk]["rate"] * 100.0 for sk, _ in suites]
        ax1.bar(x + off, vals, width=w, color=col, edgecolor=ec, linewidth=lw, label=lbl, zorder=3)
        for i, (v, (sk, _)) in enumerate(zip(vals, suites)):
            star = ""
            if mk == "e14b_pusht_sym_act":
                pv = mc.get(sk, {}).get("p_sym_act_vs_early_act", 1.0)
                if pv < 0.001 and v > sm["e14a_pusht_early_act"][sk]["rate"] * 100.0:
                    star = "***"
                elif pv < 0.01 and v > sm["e14a_pusht_early_act"][sk]["rate"] * 100.0:
                    star = "**"
                elif pv < 0.05 and v > sm["e14a_pusht_early_act"][sk]["rate"] * 100.0:
                    star = "*"
            elif mk == "e14d_pusht_sym_flow":
                pv = mc.get(sk, {}).get("p_sym_flow_vs_early_flow", 1.0)
                if pv < 0.001 and v > sm["e14c_pusht_early_flow"][sk]["rate"] * 100.0:
                    star = "***"
                elif pv < 0.01 and v > sm["e14c_pusht_early_flow"][sk]["rate"] * 100.0:
                    star = "**"
                elif pv < 0.05 and v > sm["e14c_pusht_early_flow"][sk]["rate"] * 100.0:
                    star = "*"
            ax1.text(i + off, v + 2.0, f"{v:.0f}%{star}", ha="center", va="bottom",
                     fontsize=9.8, fontweight="bold", color=col if col != SLATE else INK, path_effects=halo, zorder=6)

    style_ax(ax1, grid_axis="y", y_bounds=(0, 100))
    ax1.set_xlim(-0.55, 3.58)
    ax1.set_ylim(0, 158)
    ax1.set_yticks([0, 20, 40, 60, 80, 100])
    ax1.set_xticks(x)
    ax1.set_xticklabels([lbl for _, lbl in suites], fontsize=12.0, fontweight="bold")
    ax1.set_ylabel("单局零重置成功率 (% ↑)")
    leg1 = ax1.legend(loc="upper center", ncol=2, frameon=True, facecolor="#FFFFFF", framealpha=1.0, edgecolor="#D8D2C7", fontsize=10.6)
    leg1.set_zorder(10)
    ax1.set_title("A. E14 PushT 跨任务 & 跨范式（ACT × Flow Matching）四套件 800 局实测", color=INK, pad=10)

    # Panel B1: 200-Rollout Overall Rate ± 95% Wilson CI
    pols = [
        ("e14a_pusht_early_act", "Early-ACT\n(5.23M)", SLATE),
        ("e14b_pusht_sym_act", "PR-Dual-ACT\n(4.38M)", TEAL),
        ("e14c_pusht_early_flow", "Early-Flow\n(12.96M)", OCHRE),
        ("e14d_pusht_sym_flow", "PR-Dual-Flow\n(10.92M)", NAVY_BAR),
    ]
    xp = np.arange(len(pols))
    ov_r = [sm[k]["overall_200"]["rate"] * 100.0 for k, _, _ in pols]
    ov_lo = [(sm[k]["overall_200"]["rate"] - sm[k]["overall_200"]["ci95"][0]) * 100.0 for k, _, _ in pols]
    ov_hi = [(sm[k]["overall_200"]["ci95"][1] - sm[k]["overall_200"]["rate"]) * 100.0 for k, _, _ in pols]
    ax2.bar(xp, ov_r, width=0.52, color=[c for _, _, c in pols], edgecolor=INK, linewidth=0.95, zorder=3)
    halo_errorbar(ax2, xp, ov_r, yerr=[ov_lo, ov_hi], capsize=3.2)
    for i in range(len(pols)):
        ax2.text(xp[i], ov_r[i] + ov_hi[i] + 2.4, f"{ov_r[i]:.1f}%", ha="center", va="bottom",
                 fontsize=10.8, fontweight="bold", color=pols[i][2] if i in (1, 3) else INK, path_effects=halo, zorder=6)
    p_act = mc.get("overall_200", {}).get("p_sym_act_vs_early_act", 1.0)
    p_flw = mc.get("overall_200", {}).get("p_sym_flow_vs_early_flow", 1.0)
    ax2.text(0.5, 124.0, f"ACT Δ={ov_r[1]-ov_r[0]:+.1f} pp\np={p_act:.2e} ***", ha="center", va="center",
             fontsize=9.6, fontweight="bold", color=TEAL,
             bbox=dict(boxstyle="round,pad=0.24", facecolor="#F1F6F4", edgecolor="#B4D1C8", linewidth=0.9))
    ax2.text(2.5, 124.0, f"Flow Δ={ov_r[3]-ov_r[2]:+.1f} pp\np={p_flw:.3f} (n.s.)", ha="center", va="center",
             fontsize=9.6, fontweight="bold", color=NAVY_BAR,
             bbox=dict(boxstyle="round,pad=0.24", facecolor="#F1F4F6", edgecolor="#C9D6E0", linewidth=0.9))
    style_ax(ax2, grid_axis="y", y_bounds=(0, 100))
    ax2.set_xlim(-0.55, 3.55)
    ax2.set_ylim(0, 144)
    ax2.set_yticks([0, 20, 40, 60, 80, 100])
    ax2.set_xticks(xp)
    ax2.set_xticklabels([lbl for _, lbl, _ in pols], fontsize=10.2, fontweight="bold")
    ax2.set_ylabel("四套件总均 (% ↑ · ±95% CI)")
    ax2.set_title("B1. 双范式 200 局汇总（减参 16%：ACT 跃升 / Flow 持平）", color=INK, pad=10)

    # Panel B2: Mean Best T-Coverage Across Suites
    xc = np.arange(len(suites))
    for mk, lbl, col, mkr, ls in [
        ("e14a_pusht_early_act", "Early-ACT", SLATE, "o", "--"),
        ("e14b_pusht_sym_act", "PR-Dual-ACT", TEAL, "s", "-"),
        ("e14c_pusht_early_flow", "Early-Flow", OCHRE, "^", "--"),
        ("e14d_pusht_sym_flow", "PR-Dual-Flow", NAVY_BAR, "D", "-"),
    ]:
        covs = [sm[mk][sk]["mean_cov"] * 100.0 for sk, _ in suites]
        ax3.plot(xc, covs, color=col, marker=mkr, linestyle=ls, linewidth=2.2, markersize=6.8, label=lbl, zorder=4)
    ax3.axhline(85.0, color=BRICK, linestyle=":", linewidth=1.35, alpha=0.85, zorder=2)
    ax3.text(1.10, 87.2, "85% 达标覆盖线", fontsize=9.2, fontweight="bold", color=BRICK, va="bottom", ha="center", path_effects=halo, zorder=6)
    style_ax(ax3, grid_axis="y", y_bounds=(0, 100))
    ax3.set_xlim(-0.28, 3.30)
    ax3.set_ylim(0, 134)
    ax3.set_yticks([0, 20, 40, 60, 80, 100])
    ax3.set_xticks(xc)
    ax3.set_xticklabels(["p1 标准", "p2 暗桌", "p3 断RGB", "p4 断深度"], fontsize=10.2, fontweight="bold")
    ax3.set_ylabel("平均峰值 T-覆盖率 (% ↑)")
    leg3 = ax3.legend(loc="upper center", ncol=2, frameon=True, facecolor="#FFFFFF", framealpha=1.0, edgecolor="#D8D2C7", fontsize=9.2)
    leg3.set_zorder(10)
    ax3.set_title("B2. 几何对齐精度（平均峰值覆盖率）", color=INK, pad=10)

    fig.savefig(OUT_FIGS / "fig22_e14_pusht_dualstream.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def fig23_e8d_twoarm_depth_servo():
    import matplotlib.patheffects as mpe

    e8d_path = EV / "ext_e8d_twoarm_depth_servo.json"
    e8b_path = EV / "ext_e8b_twoarm_zero_oracle_servo.json"
    e8c_path = EV / "ext_e8c_twoarm_eyeinhand_servo.json"
    e8_path = EV / "ext_twoarm_zero_oracle_vis_ml.json"
    if not e8d_path.is_file():
        print("[SKIP] fig23: ext_e8d_twoarm_depth_servo.json not found yet")
        return
    d8d = json.loads(e8d_path.read_text(encoding="utf-8"))
    d8b = json.loads(e8b_path.read_text(encoding="utf-8"))
    d8c = json.loads(e8c_path.read_text(encoding="utf-8"))
    d8 = json.loads(e8_path.read_text(encoding="utf-8"))
    mc = d8d.get("mcnemar", {})
    halo = [mpe.withStroke(linewidth=2.6, foreground="#FFFFFF")]

    fig = plt.figure(figsize=(11.6, 8.9))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.10, 1.0], width_ratios=[1.12, 1.0], hspace=0.42, wspace=0.30)
    ax1 = fig.add_subplot(gs[0, :])
    ax2 = fig.add_subplot(gs[1, 0])
    ax3 = fig.add_subplot(gs[1, 1])

    # Panel A: Full Zero-Oracle TwoArmHandover Progression (Fresh-30 & Combined-60)
    def _wci_pct(k: int, n: int) -> tuple[float, float]:
        z = 1.96
        p = k / n
        den = 1.0 + z * z / n
        cen = (p + z * z / (2.0 * n)) / den
        half = z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n) / den
        return max(0.0, cen - half) * 100.0, min(1.0, cen + half) * 100.0

    e8_lo, e8_hi = _wci_pct(
        d8["combined_60_summary"]["viskin_dual_2att_60"]["n_ok"],
        d8["combined_60_summary"]["viskin_dual_2att_60"]["n_total"],
    )
    stages = [
        ("E8 神经\nVisPose BC", d8["eval_60100_60129_unseen30"]["vispose_chunk_bc"]["success_rate"] * 100.0, None,
         None, None, SLATE),
        ("E8c 腕部\n阴性(Dual)", d8c["viskin_eih_dual"]["fresh_30"]["rate"] * 100.0,
         d8c["viskin_eih_dual"]["combined_60"]["rate"] * 100.0,
         d8c["viskin_eih_dual"]["combined_60"]["ci_lo"] * 100.0,
         d8c["viskin_eih_dual"]["combined_60"]["ci_hi"] * 100.0, BRICK),
        ("E8 2D视觉\nDual基线", d8["eval_60100_60129_unseen30"]["viskin_dual_2att"]["success_rate"] * 100.0,
         d8["combined_60_summary"]["viskin_dual_2att_60"]["rate"] * 100.0,
         e8_lo, e8_hi, STEEL_SOFT),
        ("E8b 2D\n截面积伺服", d8b["viskin_cross_dual"]["fresh_30"]["rate"] * 100.0,
         d8b["viskin_cross_dual"]["combined_60"]["rate"] * 100.0,
         d8b["viskin_cross_dual"]["combined_60"]["ci_lo"] * 100.0,
         d8b["viskin_cross_dual"]["combined_60"]["ci_hi"] * 100.0, OCHRE),
        ("E8d 3D RGB-D\n零重试 1-Att", d8d["e8d_rgbd_1att"]["fresh_30"]["rate"] * 100.0,
         d8d["e8d_rgbd_1att"]["combined_60"]["rate"] * 100.0,
         d8d["e8d_rgbd_1att"]["combined_60"]["ci_lo"] * 100.0,
         d8d["e8d_rgbd_1att"]["combined_60"]["ci_hi"] * 100.0, TEAL),
        ("E8d 3D RGB-D\n空中闭环 Dual", d8d["e8d_rgbd_dual"]["fresh_30"]["rate"] * 100.0,
         d8d["e8d_rgbd_dual"]["combined_60"]["rate"] * 100.0,
         d8d["e8d_rgbd_dual"]["combined_60"]["ci_lo"] * 100.0,
         d8d["e8d_rgbd_dual"]["combined_60"]["ci_hi"] * 100.0, NAVY_BAR),
    ]
    x = np.arange(len(stages))
    w = 0.34
    for i, (_, f30, c60, clo, chi, col) in enumerate(stages):
        ax1.bar(i - w / 2, f30, width=w, color=col, alpha=0.58, edgecolor=INK, linewidth=0.8,
                label="未见新带 30 局 (60100–60129)" if i == 5 else None, zorder=3)
        ax1.text(i - w / 2 - 0.035, f30 + 2.2, f"{f30:.1f}%", ha="center", va="bottom",
                 fontsize=9.2, fontweight="bold", color=INK, path_effects=halo, zorder=6)
        if c60 is not None:
            ax1.bar(i + w / 2, c60, width=w, color=col, edgecolor=INK, linewidth=1.0,
                    label="双带合并 60 局 (±95% Wilson CI)" if i == 5 else None, zorder=3)
            halo_errorbar(ax1, [i + w / 2], [c60], yerr=[[c60 - clo], [chi - c60]], capsize=3.0)
            ax1.text(i + w / 2, chi + 2.4, f"{c60:.1f}%", ha="center", va="bottom",
                     fontsize=10.2, fontweight="bold", color=col, path_effects=halo, zorder=6)
        else:
            ax1.text(i + w / 2 + 0.02, 4.0, "仅30\n新带", ha="center", va="bottom", fontsize=9.0, color=SLATE)

    ax1.axhline(96.7, color=SLATE, linestyle="--", linewidth=1.3, alpha=0.8, zorder=2)
    ax1.text(0.0, 99.0, "特权状态控制栈上界: 58/60 (96.7%)", fontsize=10.2, fontweight="bold", color=SLATE, va="bottom")
    p_vs_e8 = mc.get("p_dual_60_vs_e8_dual", 1.0)
    p_vs_e8b = mc.get("p_dual_60_vs_e8b_dual", 1.0)
    ax1.text(4.35, 126.0, f"E8d vs E8: p={p_vs_e8:.2e} | vs E8b: p={p_vs_e8b:.2e}",
             ha="center", va="center", fontsize=10.0, fontweight="bold", color=NAVY_BAR,
             bbox=dict(boxstyle="round,pad=0.25", facecolor="#F1F4F6", edgecolor="#C9D6E0", linewidth=0.9))

    style_ax(ax1, grid_axis="y", y_bounds=(0, 100))
    ax1.set_xlim(-0.6, 5.6)
    ax1.set_ylim(0, 144)
    ax1.set_yticks([0, 20, 40, 60, 80, 100])
    ax1.set_xticks(x)
    ax1.set_xticklabels([s[0] for s in stages], fontsize=10.6, fontweight="bold")
    ax1.set_ylabel("零特权闭环成功率 (% ↑)")
    leg1 = ax1.legend(loc="upper left", ncol=2, frameon=True, facecolor="#FFFFFF", framealpha=1.0, edgecolor="#D8D2C7", fontsize=9.8)
    leg1.set_zorder(10)
    ax1.set_title("A. E8d 14-DoF 双臂零特权接力跃迁：纯 3D RGB-D 点云与空中木柄闭环追踪 (n=60)", color=INK, pad=10)

    # Panel B1: Exact 60-Seed Failure Mode Breakdown (E8b 2D vs E8d 3D RGB-D Dual)
    def _bucket_aborts(rows):
        b = {"成功交接": 0, "臂1空中抓空\n(grasp1_fail)": 0, "空中失跟/脱手\n(lost/drop)": 0, "伪抓超时\n(done)": 0}
        for r in rows:
            if r["success"]:
                b["成功交接"] += 1
            else:
                ab = str(r.get("abort", ""))
                if ab == "grasp1_fail":
                    b["臂1空中抓空\n(grasp1_fail)"] += 1
                elif ab == "done":
                    b["伪抓超时\n(done)"] += 1
                else:
                    b["空中失跟/脱手\n(lost/drop)"] += 1
        return b

    b_e8b = _bucket_aborts(d8b["rows_dual"])
    b_e8d = _bucket_aborts(d8d["rows_dual"])
    cats = ["成功交接", "臂1空中抓空\n(grasp1_fail)", "空中失跟/脱手\n(lost/drop)", "伪抓超时\n(done)"]
    yb = np.arange(len(cats))
    h = 0.34
    v_8b = [b_e8b[c] for c in cats]
    v_8d = [b_e8d[c] for c in cats]
    ax2.barh(yb - h / 2, v_8d, height=h, color=NAVY_BAR, edgecolor=INK, linewidth=0.9, label="E8d 3D RGB-D 闭环 (60局)", zorder=3)
    ax2.barh(yb + h / 2, v_8b, height=h, color=OCHRE, edgecolor="#FFFFFF", linewidth=0.8, label="E8b 2D 截面积伺服 (60局)", zorder=3)
    for i in range(len(cats)):
        ax2.text(v_8b[i] + 0.9, yb[i] + h / 2, f"{v_8b[i]}", va="center", ha="left", fontsize=10.2, fontweight="bold", color=OCHRE)
        ax2.text(v_8d[i] + 0.9, yb[i] - h / 2, f"{v_8d[i]}", va="center", ha="left", fontsize=10.2, fontweight="bold", color=NAVY_BAR)
    style_ax(ax2, grid_axis="x")
    ax2.set_xlim(0, max(max(v_8b), max(v_8d)) + 14)
    ax2.set_yticks(yb)
    ax2.set_yticklabels(cats, fontsize=10.4, fontweight="bold")
    ax2.invert_yaxis()
    ax2.set_xlabel("60 局分布计数 (局)")
    leg2 = ax2.legend(loc="lower right", frameon=True, facecolor="#FFFFFF", framealpha=1.0, edgecolor="#D8D2C7", fontsize=9.4)
    leg2.set_zorder(10)
    ax2.set_title("B1. 60 局失败阶段坍缩对比", color=INK, pad=10)

    # Panel B2: Fresh-30 vs Base-30 & 1-Att vs Dual Stability + 3D Aerial Activation
    grp_labels = ["新带 30\n1-Att", "旧带 30\n1-Att", "新带 30\nDual", "旧带 30\nDual"]
    g_dicts = [
        d8d["e8d_rgbd_1att"]["fresh_30"],
        d8d["e8d_rgbd_1att"]["base_30"],
        d8d["e8d_rgbd_dual"]["fresh_30"],
        d8d["e8d_rgbd_dual"]["base_30"],
    ]
    xg = np.arange(len(grp_labels))
    vr = [g["rate"] * 100.0 for g in g_dicts]
    vlo = [(g["rate"] - g["ci_lo"]) * 100.0 for g in g_dicts]
    vhi = [(g["ci_hi"] - g["rate"]) * 100.0 for g in g_dicts]
    cols = [TEAL, "#3D8070", NAVY_BAR, STEEL]
    ax3.bar(xg, vr, width=0.52, color=cols, edgecolor=INK, linewidth=0.95, zorder=3)
    halo_errorbar(ax3, xg, vr, yerr=[vlo, vhi], capsize=3.2)
    for i, g in enumerate(g_dicts):
        ax3.text(xg[i], vr[i] + vhi[i] + 2.5, f"{g['n_ok']}/30\n({vr[i]:.1f}%)", ha="center", va="bottom",
                 fontsize=9.6, fontweight="bold", color=cols[i], path_effects=halo, zorder=6)
    u3d = d8d["e8d_rgbd_dual"]["combined_60"].get("used_3d_aerial_count", 0)
    mp_ok = d8d["e8d_rgbd_dual"]["combined_60"].get("mean_probes_on_success") or 1.0
    ax3.text(1.5, 130.0, f"空中 3D 木柄追踪激活: {u3d}/60 ({u3d/60*100:.0f}%)\n成功局均微探次数: {mp_ok:.2f}",
             ha="center", va="center", fontsize=9.6, fontweight="bold", color=TEAL,
             bbox=dict(boxstyle="round,pad=0.25", facecolor="#F1F6F4", edgecolor="#B4D1C8", linewidth=0.9))
    style_ax(ax3, grid_axis="y", y_bounds=(0, 100))
    ax3.set_xlim(-0.55, 3.55)
    ax3.set_ylim(0, 146)
    ax3.set_yticks([0, 20, 40, 60, 80, 100])
    ax3.set_xticks(xg)
    ax3.set_xticklabels(grp_labels, fontsize=10.2, fontweight="bold")
    ax3.set_ylabel("成功率 (% ↑ · ±95% CI)")
    ax3.set_title("B2. 双种子带稳健性与 3D 空中激活", color=INK, pad=10)

    fig.savefig(OUT_FIGS / "fig23_e8d_twoarm_depth_servo.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def fig24_e15_silent_fault_conformal():
    import matplotlib.patheffects as mpe

    p15 = EV / "ext_e15_self_certifying_routing.json"
    if not p15.is_file():
        print("[SKIP] fig24: ext_e15_self_certifying_routing.json not found yet")
        return
    d = json.loads(p15.read_text(encoding="utf-8"))
    sl = d["lift"]["summary"]
    ml = d["lift"]["mcnemar"]
    sp = d["pusht"]["summary"]
    mp = d["pusht"]["mcnemar"]
    halo = [mpe.withStroke(linewidth=2.8, foreground="#FFFFFF")]

    fig = plt.figure(figsize=(12.6, 9.8))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.14, 1.0], width_ratios=[1.0, 1.12], hspace=0.46, wspace=0.44)
    ax1 = fig.add_subplot(gs[0, :])
    ax2 = fig.add_subplot(gs[1, 0])
    ax3 = fig.add_subplot(gs[1, 1])

    # Panel A: Lift 6-Task Silent Sensor Fault Suites + Overall 300
    s_keys = [
        ("f1_clean_s5", "f1 极寒干净\n(无故障 s5)"),
        ("f2_mid_depth_drop", "f2 局中t=12\n深度突断"),
        ("f3_silent_depth_noise", "f3 静默深度\n强光散射"),
        ("f4_silent_depth_frozen", "f4 静默深度\n冻帧卡死"),
        ("f5_silent_rgb_corrupt", "f5 静默RGB\n过曝强噪"),
        ("f6_silent_rgb_frozen", "f6 静默RGB\n冻帧卡死"),
        ("task_6suites_300", "6 套件总均\n(n=300)"),
    ]
    x = np.arange(len(s_keys))
    w = 0.255
    pols = [
        ("baseline_e13c_std", "E13c 基线 (仅查 std>1e-4)", BRICK, 0.85),
        ("ablation_maha_only", "消融: 仅 Conformal (无时序一致性)", OCHRE, 0.88),
        ("ours_e15_sc_pr_act", "本文 E15 SC-PR-ACT (零标签 · 零重训)", TEAL, 1.0),
    ]
    for pi, (pk, lbl, col, alp) in enumerate(pols):
        vals = [sl[pk][k]["rate"] * 100.0 for k, _ in s_keys]
        lo = [(sl[pk][k]["rate"] - sl[pk][k]["ci95"][0]) * 100.0 for k, _ in s_keys]
        hi = [(sl[pk][k]["ci95"][1] - sl[pk][k]["rate"]) * 100.0 for k, _ in s_keys]
        pos = x + (pi - 1) * w
        ec = INK if pi == 2 else "#FFFFFF"
        lw = 1.15 if pi == 2 else 0.7
        ax1.bar(pos, vals, width=w, color=col, alpha=alp, edgecolor=ec, linewidth=lw, label=lbl, zorder=3)
        halo_errorbar(ax1, pos, vals, yerr=[lo, hi], capsize=2.4)
        for idx_k, (xi, v, h_err) in enumerate(zip(pos, vals, hi)):
            is_sum = idx_k == len(s_keys) - 1
            if pi == 2 or (pi == 0 and v < 40) or (pi == 1 and v < 15) or is_sum:
                txt = f"{v:.1f}%" if is_sum else f"{v:.0f}%"
                dx = -0.05 if (is_sum and pi == 1) else (0.03 if (is_sum and pi == 2) else 0.0)
                ax1.text(xi + dx, v + h_err + 2.2, txt, ha="center", va="bottom",
                         fontsize=8.8 if is_sum else (9.2 if pi == 2 else 8.4), fontweight="bold", color=col, path_effects=halo, zorder=6)

    ax1.axvline(5.5, color=SLATE, linestyle=":", linewidth=1.2, alpha=0.8)
    p_vs_b = ml["task_6suites_300"]["p_ours_vs_e13c"]
    p_vs_m = ml["task_6suites_300"]["p_ours_vs_maha_only"]
    ax1.text(
        3.0, 121.0,
        f"6套件300局: 68.7% → 92.0% (+23.3 pp, p={p_vs_b:.2e})  |  vs无时序消融: p={p_vs_m:.2e}  |  干净f1零掉点 (98%)",
        ha="center", va="center", fontsize=9.8, fontweight="bold", color=INK,
        bbox=dict(boxstyle="round,pad=0.28", facecolor="#F1F6F4", edgecolor="#B4D1C8", linewidth=1.0),
    )
    style_ax(ax1, grid_axis="y", y_bounds=(0, 100))
    ax1.set_xlim(-0.58, len(s_keys) - 0.42)
    ax1.set_ylim(0, 152)
    ax1.set_yticks([0, 20, 40, 60, 80, 100])
    ax1.set_xticks(x)
    ax1.set_xticklabels([lb for _, lb in s_keys], fontsize=10.6, fontweight="bold")
    ax1.set_ylabel("闭环成功率 (% ↑ · ±95% CI)")
    leg1 = ax1.legend(loc="upper center", bbox_to_anchor=(0.5, 0.99), ncol=3, frameon=True, facecolor="#FFFFFF", framealpha=1.0, edgecolor="#D8D2C7", fontsize=9.8)
    leg1.set_zorder(10)
    ax1.set_title("A. E15 Lift 静默非零传感器故障自认证路由压测（n=50/套件 · 零故障标签 · 冻结 E13c 5.76M 权重）", color=INK, pad=10)

    # Panel B1: f7 Simultaneous Dual-Fault Certified Safe-Hold & Blind Displacement Reduction
    p_labels = ["E13c 基线\n(std>1e-4)", "无时序消融\n(Conformal)", "本文 E15\nSC-PR-ACT"]
    p_keys_b1 = ["baseline_e13c_std", "ablation_maha_only", "ours_e15_sc_pr_act"]
    sh_vals = [sl[pk]["f7_dual_fault_safehold"]["safehold_rate"] * 100.0 for pk in p_keys_b1]
    disp_vals = [sl[pk]["f7_dual_fault_safehold"]["mean_post_fault_disp_cm"] for pk in p_keys_b1]
    xb = np.arange(3)
    wb = 0.32
    ax2_r = ax2.twinx()
    ax2.bar(xb - wb / 2, sh_vals, width=wb, color=TEAL, edgecolor=INK, linewidth=0.95, label="Safe-Hold 触发率 (% ↑)", zorder=3)
    ax2_r.bar(xb + wb / 2, disp_vals, width=wb, color=BRICK, alpha=0.84, edgecolor=INK, linewidth=0.85, label="双盲后位移 (cm ↓)", zorder=3)
    for i, (sv, dv) in enumerate(zip(sh_vals, disp_vals)):
        ax2.text(xb[i] - wb / 2, sv + 3.0, f"{sv:.0f}%", ha="center", va="bottom", fontsize=10.0, fontweight="bold", color=TEAL, path_effects=halo, zorder=6)
        ax2_r.text(xb[i] + wb / 2 + (0.04 if i >= 1 else 0.0), dv + 2.2, f"{dv:.1f}cm", ha="center", va="bottom", fontsize=9.4, fontweight="bold", color=BRICK, path_effects=halo, zorder=6)
    style_ax(ax2, grid_axis="y", y_bounds=(0, 100))
    ax2.set_ylim(0, 154)
    ax2.set_yticks([0, 25, 50, 75, 100])
    ax2.set_ylabel("安全悬停触发率 (% ↑)", color=TEAL)
    ax2_r.set_ylim(0, max(disp_vals) * 1.54)
    ax2_r.set_yticks([0, 15, 30, 45, 60])
    ax2_r.set_ylabel("故障后盲动位移 (cm ↓)", color=BRICK)
    ax2_r.spines["top"].set_visible(False)
    ax2_r.spines["right"].set_color(BRICK)
    ax2.set_xticks(xb)
    ax2.set_xticklabels(p_labels, fontsize=10.2, fontweight="bold")
    p_sh = ml["f7_safehold_trigger"]["p_ours_vs_e13c"]
    red_pct = (1.0 - disp_vals[2] / max(disp_vals[0], 1e-6)) * 100.0
    ax2.text(1.0, 121.0, f"双盲 Safe-Hold: 0%→100% (p={p_sh:.1e}) · 盲动 −{red_pct:.1f}%",
             ha="center", va="center", fontsize=9.2, fontweight="bold", color=INK,
             bbox=dict(boxstyle="round,pad=0.24", facecolor="#F9F1EF", edgecolor="#DFB8B2", linewidth=0.9))
    h1, l1 = ax2.get_legend_handles_labels()
    h2, l2 = ax2_r.get_legend_handles_labels()
    leg2 = ax2.legend(h1 + h2, l1 + l2, loc="upper center", bbox_to_anchor=(0.5, 0.99), ncol=2, frameon=True, facecolor="#FFFFFF", framealpha=1.0, edgecolor="#D8D2C7", fontsize=8.6)
    leg2.set_zorder(10)
    ax2.set_title("B1. 双传感器同时静默故障 f7 安全拒答 (n=50)", color=INK, pad=10)

    # Panel B2: PushT Cross-Task Strict Zero-Reset (400 Rollouts)
    pt_keys = [
        ("pf1_clean", "pf1 干净\n零重置"),
        ("pf2_silent_depth_noise", "pf2 静默\n深度强噪"),
        ("pf3_silent_depth_frozen", "pf3 静默\n深度冻帧"),
        ("pf4_silent_rgb_corrupt", "pf4 静默\nRGB过曝"),
        ("overall_200", "4 套件总均\n(n=200)"),
    ]
    xp = np.arange(len(pt_keys))
    wp = 0.34
    v_pb = [sp["baseline_e14b_std"][k]["rate"] * 100.0 for k, _ in pt_keys]
    lo_pb = [(sp["baseline_e14b_std"][k]["rate"] - sp["baseline_e14b_std"][k]["ci95"][0]) * 100.0 for k, _ in pt_keys]
    hi_pb = [(sp["baseline_e14b_std"][k]["ci95"][1] - sp["baseline_e14b_std"][k]["rate"]) * 100.0 for k, _ in pt_keys]
    v_po = [sp["ours_e15_sc_pr_act"][k]["rate"] * 100.0 for k, _ in pt_keys]
    lo_po = [(sp["ours_e15_sc_pr_act"][k]["rate"] - sp["ours_e15_sc_pr_act"][k]["ci95"][0]) * 100.0 for k, _ in pt_keys]
    hi_po = [(sp["ours_e15_sc_pr_act"][k]["ci95"][1] - sp["ours_e15_sc_pr_act"][k]["rate"]) * 100.0 for k, _ in pt_keys]

    ax3.bar(xp - wp / 2, v_pb, width=wp, color=SLATE, alpha=0.80, edgecolor="#FFFFFF", linewidth=0.8, label="E14b 基线 (77.5%)", zorder=3)
    ax3.bar(xp + wp / 2, v_po, width=wp, color=NAVY_BAR, edgecolor=INK, linewidth=1.05, label="本文 SC-PR-ACT (84.5%)", zorder=3)
    halo_errorbar(ax3, xp - wp / 2, v_pb, yerr=[lo_pb, hi_pb], capsize=2.4)
    halo_errorbar(ax3, xp + wp / 2, v_po, yerr=[lo_po, hi_po], capsize=2.4)
    for i in range(len(pt_keys)):
        is_sum = i == len(pt_keys) - 1
        tb_txt = f"{v_pb[i]:.1f}%" if is_sum else f"{v_pb[i]:.0f}%"
        to_txt = f"{v_po[i]:.1f}%" if is_sum else f"{v_po[i]:.0f}%"
        ax3.text(xp[i] - wp / 2 - 0.04, v_pb[i] + hi_pb[i] + 2.2, tb_txt, ha="center", va="bottom", fontsize=8.4, fontweight="bold", color=SLATE, path_effects=halo, zorder=6)
        ax3.text(xp[i] + wp / 2 + 0.04, v_po[i] + hi_po[i] + 2.2, to_txt, ha="center", va="bottom", fontsize=9.0, fontweight="bold", color=NAVY_BAR, path_effects=halo, zorder=6)
    ax3.axvline(3.5, color=SLATE, linestyle=":", linewidth=1.2, alpha=0.8)
    p_pf2 = mp["pf2_silent_depth_noise"]["p_ours_vs_e14b"]
    p_all = mp["overall_200"]["p_ours_vs_e14b"]
    ax3.text(2.0, 121.0, f"pf2 暴涨 +36pp (p={p_pf2:.1e}) | 总均 +7.0pp (p={p_all:.3f})",
             ha="center", va="center", fontsize=9.3, fontweight="bold", color=NAVY_BAR,
             bbox=dict(boxstyle="round,pad=0.24", facecolor="#F1F4F6", edgecolor="#C9D6E0", linewidth=0.9))
    style_ax(ax3, grid_axis="y", y_bounds=(0, 100))
    ax3.set_xlim(-0.58, len(pt_keys) - 0.42)
    ax3.set_ylim(0, 154)
    ax3.set_yticks([0, 20, 40, 60, 80, 100])
    ax3.set_xticks(xp)
    ax3.set_xticklabels([lb for _, lb in pt_keys], fontsize=9.8, fontweight="bold")
    ax3.set_ylabel("单局零重置成功率 (% ↑)")
    leg3 = ax3.legend(loc="upper center", bbox_to_anchor=(0.5, 0.99), ncol=2, frameon=True, facecolor="#FFFFFF", framealpha=1.0, edgecolor="#D8D2C7", fontsize=8.8)
    leg3.set_zorder(10)
    ax3.set_title("B2. PushT 跨任务静默故障泛化 (n=400 · 零重训)", color=INK, pad=10)

    fig.savefig(OUT_FIGS / "fig24_e15_silent_fault_conformal.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def fig25_e16_world_action_model():
    import matplotlib.patheffects as mpe

    p16 = EV / "ext_e16_world_action_model.json"
    p14 = EV / "ext_e14_pusht_dualstream.json"
    if not p16.is_file():
        print("[SKIP] fig25: ext_e16_world_action_model.json not found yet")
        return
    d = json.loads(p16.read_text(encoding="utf-8"))
    ta = d["track_a_lift_20demos"]
    tb = d["track_b_pusht_sim2real"]
    sa, ma, pr = ta["summary"], ta["mcnemar"], ta["probe_3d_unseen_4colors"]
    sb = tb["summary"]
    d14_ref = json.loads(p14.read_text(encoding="utf-8"))["summary"]["e14b_pusht_sym_act"] if p14.is_file() else None
    halo = [mpe.withStroke(linewidth=2.8, foreground="#FFFFFF")]

    fig = plt.figure(figsize=(12.8, 9.8))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.14, 1.0], width_ratios=[0.96, 1.18], hspace=0.46, wspace=0.36)
    ax1 = fig.add_subplot(gs[0, :])
    ax2 = fig.add_subplot(gs[1, 0])
    ax3 = fig.add_subplot(gs[1, 1])

    # Panel A: Track A 9-Suite Low-Data Lift (20 Demos, 1,350 Rollouts)
    suites9 = [
        ("color4", "red", "红块"),
        ("color4", "blue", "蓝块"),
        ("color4", "green", "绿块"),
        ("color4", "yellow", "黄块"),
        ("s5", "s1_color_light", "s1 跨色\n强光照"),
        ("s5", "s2_cam_extrinsic", "s2 相机\n外参偏"),
        ("s5", "s3_table_albedo", "s3 未见\n暗桌面"),
        ("s5", "s4_phys_mass_fric", "s4 质量\n摩擦变"),
        ("s5", "s5_all_compound", "s5 五重\n极寒"),
    ]
    x = np.arange(len(suites9))
    w = 0.25
    pols = [
        ("e16a_act_20d", "纯 BC 基线 CoordConv-ACT (6.04M)", SLATE, 0.82),
        ("e16b_wam_act_20d", "本文 WAM-ACT (JEPA-EMA + 接触本体 + IDM)", TEAL, 0.96),
        ("e16c_wam_act_rerank", "本文 WAM-ACT + 测试期环一致重排 (M=5)", NAVY_BAR, 1.0),
    ]
    for pi, (pk, lbl, col, alp) in enumerate(pols):
        vals = [sa[pk][sec][k]["rate"] * 100.0 for sec, k, _ in suites9]
        lo = [(sa[pk][sec][k]["rate"] - sa[pk][sec][k]["ci95"][0]) * 100.0 for sec, k, _ in suites9]
        hi = [(sa[pk][sec][k]["ci95"][1] - sa[pk][sec][k]["rate"]) * 100.0 for sec, k, _ in suites9]
        pos = x + (pi - 1) * w
        ax1.bar(pos, vals, width=w, color=col, alpha=alp, edgecolor=INK if pi >= 1 else "#FFFFFF", linewidth=1.0 if pi >= 1 else 0.7, label=lbl, zorder=3)
        halo_errorbar(ax1, pos, vals, yerr=[lo, hi], capsize=2.2)
        if pi in (0, 2):
            dx = -0.055 if pi == 0 else 0.035
            for xi, v, h_err in zip(pos, vals, hi):
                ax1.text(xi + dx, v + h_err + 1.8, f"{v:.0f}%", ha="center", va="bottom",
                         fontsize=8.2 if pi == 0 else 8.8, fontweight="bold", color=col, path_effects=halo, zorder=6)

    ax1.axvline(3.5, color=SLATE, linestyle=":", linewidth=1.3, alpha=0.85)
    p_c4 = ma["color4_200"]["p_rerank_vs_act"]
    p_s5 = ma["s5_250"]["p_rerank_vs_act"]
    r_a4 = sa["e16a_act_20d"]["color4"]["overall_200"]["rate"] * 100.0
    r_c4 = sa["e16c_wam_act_rerank"]["color4"]["overall_200"]["rate"] * 100.0
    r_as = sa["e16a_act_20d"]["s5"]["overall_250"]["rate"] * 100.0
    r_cs = sa["e16c_wam_act_rerank"]["s5"]["overall_250"]["rate"] * 100.0
    ax1.text(
        4.0, 92.0,
        f"9/9 套件全线提升 · 四色 {r_a4:.1f}%→{r_c4:.1f}% (+{r_c4-r_a4:.1f}pp, p={p_c4:.1e}) | Sim2Real {r_as:.1f}%→{r_cs:.1f}% (p={p_s5:.1e}) | s4 物理质量摩擦 +18pp",
        ha="center", va="center", fontsize=9.6, fontweight="bold", color=INK,
        bbox=dict(boxstyle="round,pad=0.28", facecolor="#F1F6F4", edgecolor="#B4D1C8", linewidth=1.0),
    )
    style_ax(ax1, grid_axis="y", y_bounds=(0, 80))
    ax1.set_xlim(-0.55, len(suites9) - 0.45)
    ax1.set_ylim(0, 118)
    ax1.set_yticks([0, 20, 40, 60, 80])
    ax1.set_xticks(x)
    ax1.set_xticklabels([lb for _, _, lb in suites9], fontsize=10.4, fontweight="bold")
    ax1.set_ylabel("20 示范闭环成功率 (% ↑)")
    leg1 = ax1.legend(loc="upper center", bbox_to_anchor=(0.5, 0.99), ncol=3, frameon=True, facecolor="#FFFFFF", framealpha=1.0, edgecolor="#D8D2C7", fontsize=9.4)
    leg1.set_zorder(10)
    ax1.set_title("A. E16 Track A：20 条极小示范 WAM-ACT 世界动作模型全 9 套件受控对比（n=1,350 · 零外部预训练）", color=INK, pad=10)

    # Panel B1: Mechanistic Finding — Closed-Loop Gain vs Static Frame-0 3D Linear Probe
    grps = ["四色未见\n(n=200)", "Sim2Real\n(n=250)", "全部 9 套件\n(n=450)"]
    v_bc = [
        r_a4, r_as,
        (sa["e16a_act_20d"]["color4"]["overall_200"]["n_ok"] + sa["e16a_act_20d"]["s5"]["overall_250"]["n_ok"]) / 4.5,
    ]
    v_wm = [
        sa["e16b_wam_act_20d"]["color4"]["overall_200"]["rate"] * 100.0,
        sa["e16b_wam_act_20d"]["s5"]["overall_250"]["rate"] * 100.0,
        (sa["e16b_wam_act_20d"]["color4"]["overall_200"]["n_ok"] + sa["e16b_wam_act_20d"]["s5"]["overall_250"]["n_ok"]) / 4.5,
    ]
    v_rr = [
        r_c4, r_cs,
        (sa["e16c_wam_act_rerank"]["color4"]["overall_200"]["n_ok"] + sa["e16c_wam_act_rerank"]["s5"]["overall_250"]["n_ok"]) / 4.5,
    ]
    xb = np.arange(3)
    wb = 0.25
    ax2.bar(xb - wb, v_bc, width=wb, color=SLATE, alpha=0.82, edgecolor="#FFFFFF", label="纯 BC (e16a)", zorder=3)
    ax2.bar(xb, v_wm, width=wb, color=TEAL, edgecolor=INK, linewidth=0.95, label="WAM-ACT (e16b)", zorder=3)
    ax2.bar(xb + wb, v_rr, width=wb, color=NAVY_BAR, edgecolor=INK, linewidth=1.0, label="WAM+重排 (e16c)", zorder=3)
    for i in range(3):
        ax2.text(xb[i] - wb - 0.06, v_bc[i] + 1.8, f"{v_bc[i]:.1f}%", ha="center", va="bottom", fontsize=8.4, fontweight="bold", color=SLATE, path_effects=halo, zorder=6)
        ax2.text(xb[i] + 0.025, v_wm[i] - 3.2, f"{v_wm[i]:.1f}%", ha="center", va="top", fontsize=7.0, fontweight="bold", color="#FFFFFF", zorder=6)
        ax2.text(xb[i] + wb + 0.04, v_rr[i] + 1.8, f"{v_rr[i]:.1f}%", ha="center", va="bottom", fontsize=9.0, fontweight="bold", color=NAVY_BAR, path_effects=halo, zorder=6)
    e_a = pr["e16a_act_20d"]["mean_3d_err_mm"]
    e_b = pr["e16b_wam_act_20d"]["mean_3d_err_mm"]
    ax2.text(1.0, 82.0, f"机理发现 · 静态首帧3D探针: BC {e_a:.2f}mm vs WAM {e_b:.2f}mm\n闭环暴涨来自「动力学/接触演化表征」而非静态定位！",
             ha="center", va="center", fontsize=8.9, fontweight="bold", color=INK,
             bbox=dict(boxstyle="round,pad=0.24", facecolor="#F8F2E4", edgecolor="#DEC99B", linewidth=0.9))
    style_ax(ax2, grid_axis="y", y_bounds=(0, 70))
    ax2.set_xlim(-0.62, 2.62)
    ax2.set_ylim(0, 108)
    ax2.set_yticks([0, 20, 40, 60, 80])
    ax2.set_xticks(xb)
    ax2.set_xticklabels(grps, fontsize=10.2, fontweight="bold")
    ax2.set_ylabel("汇总闭环成功率 (% ↑)")
    leg2 = ax2.legend(loc="upper center", bbox_to_anchor=(0.5, 0.99), ncol=3, frameon=True, facecolor="#FFFFFF", framealpha=1.0, edgecolor="#D8D2C7", fontsize=8.3)
    leg2.set_zorder(10)
    ax2.set_title("B1. 小样本汇总增益与 3D 探针机理解耦", color=INK, pad=10)

    # Panel B2: Track B Honest Boundary on PushT Extreme 65% Affine DR
    b_keys = [("p1_clean", "p1 标准"), ("p2_sim2real_dark_table", "p2 暗桌外参"), ("p3_rgb_blackout", "p3 断RGB"), ("p4_depth_dropout", "p4 断深度"), ("overall_200", "总均(200)")]
    xp = np.array([0.0, 1.05, 2.10, 3.15, 4.45], dtype=np.float64)
    wp = 0.23
    if d14_ref is not None:
        v14 = [d14_ref[k]["rate"] * 100.0 for k, _ in b_keys]
        ax3.bar(xp - wp, v14, width=wp, color=STEEL_SOFT, edgecolor="#FFFFFF", label="E14b 适度30%DR (69.5%)", zorder=3)
    vd = [sb["e16d_pusht_pr_act_dr"][k]["rate"] * 100.0 for k, _ in b_keys]
    vw = [sb["e16e_pusht_wam_pr"][k]["rate"] * 100.0 for k, _ in b_keys]
    ax3.bar(xp, vd, width=wp, color=OCHRE, edgecolor=INK, linewidth=0.85, label=f"E16d 65%强DR ({sb['e16d_pusht_pr_act_dr']['overall_200']['rate']*100:.1f}%)", zorder=3)
    ax3.bar(xp + wp, vw, width=wp, color=BRICK, edgecolor=INK, linewidth=0.95, label=f"E16e 强DR+WAM ({sb['e16e_pusht_wam_pr']['overall_200']['rate']*100:.1f}%)", zorder=3)
    for i in range(len(b_keys)):
        is_sum = i == len(b_keys) - 1
        if d14_ref is not None:
            dx14 = -0.05 if i == 1 else (0.0 if is_sum else -0.02)
            ax3.text(xp[i] - wp + dx14, v14[i] + 2.0, f"{v14[i]:.1f}%" if is_sum else f"{v14[i]:.0f}%", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=STEEL, path_effects=halo, zorder=6)
        dy_d = 6.2 if i in (1, 3, 4) else 2.0
        ax3.text(xp[i] + (0.02 if is_sum else 0.0), vd[i] + dy_d, f"{vd[i]:.1f}%" if is_sum else f"{vd[i]:.0f}%", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=OCHRE, path_effects=halo, zorder=6)
        dx_w = 0.07 if i in (0, 1, 3, 4) else 0.03
        ax3.text(xp[i] + wp + dx_w, vw[i] + 2.0, f"{vw[i]:.1f}%" if is_sum else f"{vw[i]:.0f}%", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=BRICK, path_effects=halo, zorder=6)
    ax3.axvline(3.75, color=SLATE, linestyle=":", linewidth=1.2, alpha=0.8)
    ax3.text(2.2, 114.0, "诚实边界 · 单目平面 2.5cm 精密任务不可滥用 65%/±6.2% 无标定2D平移DR",
             ha="center", va="center", fontsize=8.6, fontweight="bold", color=BRICK,
             bbox=dict(boxstyle="round,pad=0.22", facecolor="#F9F1EF", edgecolor="#DFB8B2", linewidth=0.9))
    style_ax(ax3, grid_axis="y", y_bounds=(0, 100))
    ax3.set_xlim(-0.58, 5.08)
    ax3.set_ylim(0, 148)
    ax3.set_yticks([0, 20, 40, 60, 80, 100])
    ax3.set_xticks(xp)
    ax3.set_xticklabels([lb for _, lb in b_keys], fontsize=9.6, fontweight="bold")
    ax3.set_ylabel("PushT 零重置成功率 (% ↑)")
    leg3 = ax3.legend(loc="upper center", bbox_to_anchor=(0.5, 0.99), ncol=2, frameon=True, facecolor="#FFFFFF", framealpha=1.0, edgecolor="#D8D2C7", fontsize=8.1)
    leg3.set_zorder(10)
    ax3.set_title("B2. Track B PushT 强外参 DR 诚实阴性边界 (n=400)", color=INK, pad=10)

    fig.savefig(OUT_FIGS / "fig25_e16_world_action_model.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def fig26_e17_transfer_and_depth_anything():
    import matplotlib.patheffects as mpe

    p17 = EV / "ext_e17_transfer_and_depth_anything.json"
    p13 = EV / "ext_e13_sym_cmd_rgbd.json"
    if not p17.is_file():
        print("[SKIP] fig26: ext_e17_transfer_and_depth_anything.json not found yet")
        return
    d = json.loads(p17.read_text(encoding="utf-8"))
    pa = d["part_a_transfer_bn_audit"]
    pb = d["part_b_depth_anything_v2"]
    sa, ta, ma = pa["summary"], pa["train"], pa["mcnemar"]
    sb, mb = pb["summary"], pb["mcnemar"]
    d13_s = json.loads(p13.read_text(encoding="utf-8"))["summary"]["e13c_pr_dual_expert"] if p13.is_file() else None
    halo = [mpe.withStroke(linewidth=2.8, foreground="#FFFFFF")]

    fig = plt.figure(figsize=(12.6, 9.8))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.14, 1.0], width_ratios=[1.0, 1.16], hspace=0.46, wspace=0.40)
    ax1 = fig.add_subplot(gs[0, :])
    ax2 = fig.add_subplot(gs[1, 0])
    ax3 = fig.add_subplot(gs[1, 1])

    # Panel A: 5-Way ImageNet-1K ResNet18-ACT Transfer Learning Audit (1,500 Rollouts)
    vars_a = [
        ("e17a_scratch_rn18", "随机初始化\nScratch"),
        ("e17b_frozen_evalbn", "冻结骨干\neval() 锁BN"),
        ("e17c_frozen_trainbn", "冻结骨干\ntrain() 漂移陷阱"),
        ("e17d_partial_difflr", "解冻高层\n+ 差异化LR"),
        ("e17e_full_ft_difflr", "全网微调\n+ 差异化LR"),
    ]
    x = np.arange(len(vars_a))
    w = 0.255
    c4_r = [sa[k]["color4"]["overall_200"]["rate"] * 100.0 for k, _ in vars_a]
    c4_lo = [(sa[k]["color4"]["overall_200"]["rate"] - sa[k]["color4"]["overall_200"]["ci95"][0]) * 100.0 for k, _ in vars_a]
    c4_hi = [(sa[k]["color4"]["overall_200"]["ci95"][1] - sa[k]["color4"]["overall_200"]["rate"]) * 100.0 for k, _ in vars_a]
    hd_r = [sa[k]["hard"]["overall_100"]["rate"] * 100.0 for k, _ in vars_a]
    hd_lo = [(sa[k]["hard"]["overall_100"]["rate"] - sa[k]["hard"]["overall_100"]["ci95"][0]) * 100.0 for k, _ in vars_a]
    hd_hi = [(sa[k]["hard"]["overall_100"]["ci95"][1] - sa[k]["hard"]["overall_100"]["rate"]) * 100.0 for k, _ in vars_a]
    ov_r = [sa[k]["overall_300"]["rate"] * 100.0 for k, _ in vars_a]
    ov_lo = [(sa[k]["overall_300"]["rate"] - sa[k]["overall_300"]["ci95"][0]) * 100.0 for k, _ in vars_a]
    ov_hi = [(sa[k]["overall_300"]["ci95"][1] - sa[k]["overall_300"]["rate"]) * 100.0 for k, _ in vars_a]

    ax1.bar(x - w, c4_r, width=w, color=STEEL, alpha=0.86, edgecolor="#FFFFFF", label="四色未见 (n=200)", zorder=3)
    ax1.bar(x, hd_r, width=w, color=OCHRE, alpha=0.88, edgecolor="#FFFFFF", label="困难 Sim2Real s3+s5 (n=100)", zorder=3)
    ov_cols = [SLATE, TEAL, BRICK, NAVY_BAR, "#22594C"]
    ax1.bar(x + w, ov_r, width=w, color=ov_cols, edgecolor=INK, linewidth=1.05, label="300 局汇总 (±95% Wilson CI)", zorder=3)
    halo_errorbar(ax1, x - w, c4_r, yerr=[c4_lo, c4_hi], capsize=2.3)
    halo_errorbar(ax1, x, hd_r, yerr=[hd_lo, hd_hi], capsize=2.3)
    halo_errorbar(ax1, x + w, ov_r, yerr=[ov_lo, ov_hi], capsize=2.5)
    for i in range(len(vars_a)):
        ax1.text(x[i] - w - 0.02, c4_r[i] + c4_hi[i] + 2.0, f"{c4_r[i]:.1f}%", ha="center", va="bottom", fontsize=8.4, fontweight="bold", color=STEEL, path_effects=halo, zorder=6)
        ax1.text(x[i], hd_r[i] + hd_hi[i] + 2.0, f"{hd_r[i]:.0f}%", ha="center", va="bottom", fontsize=8.6, fontweight="bold", color=OCHRE, path_effects=halo, zorder=6)
        ax1.text(x[i] + w + 0.02, ov_r[i] + ov_hi[i] + 2.2, f"{ov_r[i]:.1f}%", ha="center", va="bottom", fontsize=9.4, fontweight="bold", color=ov_cols[i], path_effects=halo, zorder=6)

    p_bn = ma["evalbn_vs_trainbn_300"]
    p_pt = ma["partial_vs_scratch_300"]
    p_ft = ma["fullft_vs_scratch_300"]
    ax1.text(
        2.0, 121.0,
        f"显式声明预训练源: ImageNet-1K ResNet18  |  evalBN vs trainBN: p={p_bn:.2e}  |  Partial vs Scratch: p={p_pt:.2e}  |  FullFT vs Scratch: p={p_ft:.2e}",
        ha="center", va="center", fontsize=9.5, fontweight="bold", color=INK,
        bbox=dict(boxstyle="round,pad=0.26", facecolor="#F1F4F6", edgecolor="#C9D6E0", linewidth=1.0),
    )
    style_ax(ax1, grid_axis="y", y_bounds=(0, 100))
    ax1.set_xlim(-0.55, len(vars_a) - 0.45)
    ax1.set_ylim(0, 152)
    ax1.set_yticks([0, 20, 40, 60, 80, 100])
    ax1.set_xticks(x)
    ax1.set_xticklabels([lb for _, lb in vars_a], fontsize=10.6, fontweight="bold")
    ax1.set_ylabel("闭环成功率 (% ↑)")
    leg1 = ax1.legend(loc="upper center", bbox_to_anchor=(0.5, 0.99), ncol=3, frameon=True, facecolor="#FFFFFF", framealpha=1.0, edgecolor="#D8D2C7", fontsize=9.4)
    leg1.set_zorder(10)
    ax1.set_title("A. E17 Part A：ImageNet-1K 迁移策略五路受控闭环审计（1,500 局 · 复现课堂 12-09 BN 漂移陷阱）", color=INK, pad=10)

    # Panel B1: BatchNorm Running-Stats Drift Quantification (Log Scale)
    bn_keys = ["e17b_frozen_evalbn", "e17c_frozen_trainbn", "e17d_partial_difflr", "e17e_full_ft_difflr", "e17a_scratch_rn18"]
    bn_lbls = ["冻结+evalBN\n(32.7%可训)", "冻结+trainBN\n(BN漂移陷阱!)", "解冻L3-4\n(95.9%可训)", "全网微调\n(100%可训)", "随机从头\n(100%可训)"]
    bm = [max(ta[k]["bn_mean_l2_drift"], 0.0) for k in bn_keys]
    bv = [max(ta[k]["bn_var_l2_drift"], 0.0) for k in bn_keys]
    yb = np.arange(len(bn_keys))
    hb = 0.34
    ax2.barh(yb - hb / 2, [math.log10(v + 1.0) for v in bm], height=hb, color=STEEL, edgecolor="#FFFFFF", label="BN running_mean L2 漂移", zorder=3)
    ax2.barh(yb + hb / 2, [math.log10(v + 1.0) for v in bv], height=hb, color=BRICK, alpha=0.86, edgecolor="#FFFFFF", label="BN running_var L2 漂移", zorder=3)
    for i, (m_v, v_v) in enumerate(zip(bm, bv)):
        ax2.text(math.log10(m_v + 1.0) + 0.06, yb[i] - hb / 2, f"{m_v:.2f}", va="center", ha="left", fontsize=9.0, fontweight="bold", color=STEEL)
        ax2.text(math.log10(v_v + 1.0) + 0.06, yb[i] + hb / 2, f"{v_v:.2f}", va="center", ha="left", fontsize=9.0, fontweight="bold", color=BRICK)
    style_ax(ax2, grid_axis="x")
    ax2.set_xlim(0, math.log10(max(bv) + 1.0) + 0.95)
    ax2.set_xticks([0, 1, 2, 3])
    ax2.set_xticklabels(["0", "10", "10²", "10³"], fontsize=10.0)
    ax2.set_yticks(yb)
    ax2.set_yticklabels(bn_lbls, fontsize=9.5, fontweight="bold")
    ax2.invert_yaxis()
    ax2.set_xlabel("BN 统计量漂移 L2 范数 (log10(1+x))")
    leg2 = ax2.legend(loc="upper right", frameon=True, facecolor="#FFFFFF", framealpha=1.0, edgecolor="#D8D2C7", fontsize=8.5)
    leg2.set_zorder(10)
    ax2.set_title("B1. BatchNorm 统计量漂移定量实测", color=INK, pad=10)

    # Panel B2: Depth-Anything-V2-Small Zero-Hardware-Depth Benchmark (800 Rollouts + Hardware Ref)
    b_suites = [("s1_color_light", "s1 跨色光照"), ("s3_table_albedo", "s3 暗桌面"), ("s5_all_compound", "s5 五重极寒"), ("s6_rgb_blackout", "s6 全黑RGB=0\n(物理上界)")]
    xp = np.arange(len(b_suites))
    wp = 0.19
    pols_b = [
        ("e17_rgb_only_ref", "纯 RGB 参考", SLATE),
        ("e17f_dav2_zeroshot_e13c", "DAv2 零样本→E13c", OCHRE),
        ("e17g_dav2_pseudogeo", "DAv2 伪深度 (2.88M)", STEEL),
        ("e17h_dav2_dual_rgbonly", "DAv2 单目双流", TEAL),
    ]
    for pi, (pk, lbl, col) in enumerate(pols_b):
        vals = [sb[pk][s]["rate"] * 100.0 for s, _ in b_suites]
        pos = xp + (pi - 1.5) * wp
        ax3.bar(pos, vals, width=wp, color=col, edgecolor=INK if pi == 3 else "#FFFFFF", linewidth=1.0 if pi == 3 else 0.65, label=lbl, zorder=3)
        for bi, (xi, v) in enumerate(zip(pos, vals)):
            if pi == 0 and v >= 80:
                ax3.text(xi, v - 4.5, f"{v:.0f}%", ha="center", va="top", fontsize=7.6, fontweight="bold", color="#FFFFFF", zorder=6)
            else:
                dy = 6.2 if (pi == 2 and bi in (2, 3)) else 2.2
                dx = -0.02 if pi == 1 else (0.02 if pi == 3 else 0.0)
                ax3.text(xi + dx, v + dy, f"{v:.0f}%", ha="center", va="bottom", fontsize=7.0 if pi in (1, 2) else 7.8, fontweight="bold", color=col, path_effects=halo, zorder=6)
    if d13_s is not None:
        hw_vals = [d13_s["s1_unseen_color_light"]["rate"] * 100.0, d13_s["s3_table_albedo"]["rate"] * 100.0,
                   d13_s["s5_combined_extreme"]["rate"] * 100.0, d13_s["s6_rgb_blackout"]["rate"] * 100.0]
        ax3.plot(xp, hw_vals, "D--", color=NAVY_BAR, markersize=5.5, linewidth=1.4, label="硬件 RGB-D E13c 上界", zorder=7)
        for xi, hv in zip(xp, hw_vals):
            ax3.text(xi, hv + 3.6, f"{hv:.0f}%", ha="center", va="bottom", fontsize=7.8, fontweight="bold", color=NAVY_BAR, path_effects=halo, zorder=8)
    hz = pb.get("dav2_2cam_hz", 74.5)
    ms = pb.get("dav2_2cam_latency_ms", 13.4)
    r_av = pb.get("dav2_gt_depth_corr_agentview", 0.0083)
    r_wr = pb.get("dav2_gt_depth_corr_wrist", 0.6842)
    ax3.text(1.5, 126.0, f"DAv2 ({ms:.1f}ms/{hz:.0f}Hz) 腕r={r_wr:.2f} 主r={r_av:.2f} · 诚实边界: 难替物理RGB-D",
             ha="center", va="center", fontsize=8.4, fontweight="bold", color=BRICK,
             bbox=dict(boxstyle="round,pad=0.22", facecolor="#F9F1EF", edgecolor="#DFB8B2", linewidth=0.9))
    style_ax(ax3, grid_axis="y", y_bounds=(0, 100))
    ax3.set_xlim(-0.55, len(b_suites) - 0.45)
    ax3.set_ylim(0, 168)
    ax3.set_yticks([0, 20, 40, 60, 80, 100])
    ax3.set_xticks(xp)
    ax3.set_xticklabels([lb for _, lb in b_suites], fontsize=9.8, fontweight="bold")
    ax3.set_ylabel("闭环成功率 (% ↑)")
    leg3 = ax3.legend(loc="upper center", bbox_to_anchor=(0.5, 0.99), ncol=3, frameon=True, facecolor="#FFFFFF", framealpha=1.0, edgecolor="#D8D2C7", fontsize=7.8)
    leg3.set_zorder(10)
    ax3.set_title("B2. Part B: Depth-Anything-V2 零硬件深度压测 (n=800)", color=INK, pad=10)

    fig.savefig(OUT_FIGS / "fig26_e17_transfer_depth_anything.png", dpi=SAVE_DPI, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    import sys

    only = set(sys.argv[1:])
    all_fns = [
        ("fig0", fig0_system_architecture),
        ("fig1", fig1_lift_progression_and_democount),
        ("fig2", fig2_pusht_progression_and_zero_reset),
        ("fig3", fig3_color_invariance_v3),
        ("fig4", fig4_arch_benchmark_7models),
        ("fig5", fig5_mechanistic_probe_and_failures),
        ("fig6", fig6_pusht_cross_paradigm),
        ("fig7", fig7_all),
        ("fig8", fig8_twoarm_breakthrough),
        ("fig9", fig9_training_dynamics_and_pareto),
        ("fig10", fig10_calibration_and_lambertian),
        ("fig11", fig11_rollout_distributions_and_margins),
        ("fig12", fig12_per_color_probe_and_twoarm_funnel),
        ("fig16", fig16_adaptive_te_and_perturbation),
        ("fig17", fig17_sim2real_degradation_and_ensemble),
        ("fig18", fig18_pusht_sota_and_e10_dr_rgbd),
        ("fig19", fig19_edge_deployment_compression),
        ("fig20", fig20_causal_rgbd_decoupling),
        ("fig21", fig21_e13_sym_cmd_rgbd),
        ("fig22", fig22_e14_pusht_dualstream),
        ("fig23", fig23_e8d_twoarm_depth_servo),
        ("fig24", fig24_e15_silent_fault_conformal),
        ("fig25", fig25_e16_world_action_model),
        ("fig26", fig26_e17_transfer_and_depth_anything),
    ]
    ran = 0
    for tag, fn in all_fns:
        if not only or tag in only:
            fn()
            ran += 1
    print(f"[SUCCESS] Generated {ran} upgraded journal-grade figure group(s) ->", OUT_FIGS)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
