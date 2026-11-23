# -*- coding: utf-8 -*-
"""第六十九轮干扰强化实验配图：成功率边界曲线 + 同色诱饵双失败模式。"""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

for cand in ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "Source Han Sans SC"]:
    if any(f.name == cand for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.sans-serif"] = [cand]
        break
plt.rcParams["axes.unicode_minus"] = False

HERE = os.path.dirname(__file__)
OUT = os.path.join(HERE, "figs")
os.makedirs(OUT, exist_ok=True)
d = json.load(open(os.path.join(HERE, "ext_v483_multi_hard.json"), encoding="utf8"))
G = {g["tag"]: g for g in d["groups"]}

INK = "#1F2328"; MUTED = "#6E7781"; GRID = "#E6EAEF"
RED = "#C62828"; GREEN = "#2E7D32"; BLUE = "#1565C0"; ORANGE = "#EF6C00"

# ---------- 图 1：五组成功率 ----------
labels = ["远距 2 绿\n(基线)", "远距 3 绿\n(只加数量)", "贴近 3 绿", "贴近 5 绿", "远距 2 绿\n+1 同色红块"]
tags = ["row_n2", "row_n3", "near_n3", "near_n5", "row_n2_red1"]
vals = [100 * G[t]["success_rate"] for t in tags]
cols = [GREEN, GREEN, ORANGE, ORANGE, RED]

fig, ax = plt.subplots(figsize=(10.2, 5.6), dpi=200)
fig.patch.set_facecolor("white")
bars = ax.bar(range(5), vals, color=cols, width=0.6, zorder=3,
              edgecolor="white", linewidth=1.4)
for b, v, t in zip(bars, vals, tags):
    g = G[t]
    cx = b.get_x() + b.get_width() / 2
    if v > 12:  # 柱内白色 n/N + 柱顶黑色百分比
        ax.text(cx, v - 5, "%d/%d" % (g["n_success"], g["n_episodes"]),
                ha="center", va="top", fontsize=11, color="white", fontweight="bold", zorder=5)
        ax.text(cx, v + 2.2, "%.1f%%" % v,
                ha="center", va="bottom", fontsize=15.5, fontweight="bold", color=INK)
    else:
        ax.text(cx, v + 2.2, "0/60　0.0%",
                ha="center", va="bottom", fontsize=14, fontweight="bold", color=RED)

ax.set_xticks(range(5)); ax.set_xticklabels(labels, fontsize=11, color=INK)
ax.set_ylim(0, 158); ax.set_yticks([0, 20, 40, 60, 80, 100])
ax.set_ylabel("Lift 成功率（%）", fontsize=12, color=INK)
ax.grid(axis="y", color=GRID, zorder=0)
for s in ("top", "right"): ax.spines[s].set_visible(False)
for s in ("left", "bottom"): ax.spines[s].set_color("#C9D1D9")
ax.tick_params(colors=MUTED, labelsize=10)

# 三行注解统一放顶部左上，避免与柱顶文字抢空间
notes = [
    (GREEN, "① 只加数量（2→3 绿块，同为远距）：60 局零变化 → 数量不是原因"),
    (ORANGE, "② 改为贴近目标（3 绿块）：60→48 局，−20.0 pt，12 局全丢（McNemar p=4.9e-4）"),
    (RED, "③ 换成同色红块（2 绿 + 1 红）：60→0 局，−76.7 pt（McNemar p=1.7e-18）"),
]
for i, (col, txt) in enumerate(notes):
    y = 150 - i * 11
    ax.add_patch(plt.Rectangle((-0.44, y - 1.1), 0.055, 4.4, color=col,
                               clip_on=False, zorder=6))
    ax.text(-0.35, y, txt, fontsize=10.2, color=col, va="center",
            fontweight="bold", zorder=6)

ax.set_title("Lift 多物体干扰：失败由「距离」与「同色语义」决定，不由「数量」决定",
             fontsize=13.5, color=INK, pad=16, fontweight="bold")
ax.text(0, -0.19, "种子带 74100-74159（与历史 73000-73999 不相交）· 单一冻结权重 v456 · 每组 60 局 · 无补丁无干预 · 逐 seed 对齐",
        transform=ax.transAxes, fontsize=9, color=MUTED)
fig.tight_layout()
p1 = os.path.join(OUT, "fig_multi_hard_5groups.png")
fig.savefig(p1, facecolor="white", bbox_inches="tight")
plt.close(fig)
print("wrote", p1)

# ---------- 图 2：同色诱饵双失败模式 ----------
m = d["mechanism_red1"]
A, B = m["mode_A_visual_hijack"], m["mode_B_semantic_hesitation"]
fig, axes = plt.subplots(1, 2, figsize=(11.4, 4.6), dpi=200,
                         gridspec_kw={"width_ratios": [1.05, 1]})
fig.patch.set_facecolor("white")

ax = axes[0]
parts = [A["n"], B["n"]]
bars = ax.barh([0], [A["n"]], color=RED, height=0.42, zorder=3)
bars = ax.barh([0], [B["n"]], left=[A["n"]], color=BLUE, height=0.42, zorder=3)
ax.text(A["n"] / 2, 0, "A 视觉劫持\n%d 局（%.0f%%）" % (A["n"], 100 * A["n"] / 60),
        ha="center", va="center", color="white", fontsize=12.5, fontweight="bold")
ax.text(A["n"] + B["n"] / 2, 0, "B 语义犹豫\n%d 局（%.0f%%）" % (B["n"], 100 * B["n"] / 60),
        ha="center", va="center", color="white", fontsize=12.5, fontweight="bold")
ax.set_xlim(0, 60); ax.set_ylim(-0.6, 0.6)
ax.set_yticks([]); ax.set_xlabel("局数（共 60）", fontsize=11, color=INK)
ax.grid(axis="x", color=GRID, zorder=0)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color("#C9D1D9")
ax.tick_params(colors=MUTED)
ax.set_title("同色红块诱饵：0/60，失败二分", fontsize=12.5, color=INK, fontweight="bold")
ax.text(0, 0.86, "A 型：末端跑到 0.70–0.93 m 外并\n在第 21–36 步就闭合夹爪（33/33）",
        transform=ax.transAxes, fontsize=9.6, color=RED, va="top")
ax.text(0.5, 0.86, "B 型：末端已到 0.02–0.34 m 内，\n却 250 步一次都不闭合（25/27）",
        transform=ax.transAxes, fontsize=9.6, color=BLUE, va="top")

ax = axes[1]
gd = np.array([r["grasp_dist"] for r in m["raw"]])
closed = np.array([bool(r["grip_closed_at"]) for r in m["raw"]])
bins = np.linspace(0, 1.0, 21)
ax.hist([gd[closed], gd[~closed]], bins=bins, stacked=True,
        color=[RED, BLUE], label=["A 型：途中就闭合夹爪", "B 型：整局不闭合"],
        edgecolor="white", linewidth=0.8, zorder=3)
ax.axvline(0.5, color=MUTED, ls=":", lw=1.3, zorder=4)
ax.text(0.52, ax.get_ylim()[1] * 0.50, "0.5 m 分界", fontsize=9.5, color=MUTED)
ax.set_xlabel("抓取结束时末端–目标距离（m）", fontsize=11, color=INK)
ax.set_ylabel("局数", fontsize=11, color=INK)
ax.set_xlim(0, 1.0)
ax.grid(axis="y", color=GRID, zorder=0)
for s in ("top", "right"): ax.spines[s].set_visible(False)
for s in ("left", "bottom"): ax.spines[s].set_color("#C9D1D9")
ax.tick_params(colors=MUTED)
ax.legend(fontsize=9.4, frameon=False, loc="upper center")
ax.set_title("距离分布呈完全双峰：两类失败零重叠", fontsize=12.5, color=INK, fontweight="bold")

fig.tight_layout()
p2 = os.path.join(OUT, "fig_multi_red1_modes.png")
fig.savefig(p2, facecolor="white", bbox_inches="tight")
plt.close(fig)
print("wrote", p2)
