# -*- coding: utf-8 -*-
"""v485 形状增量重训的配对代价图。"""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

for cand in ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC"]:
    if any(f.name == cand for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.sans-serif"] = [cand]
        break
plt.rcParams["axes.unicode_minus"] = False

HERE = os.path.dirname(__file__)
d = json.load(open(os.path.join(HERE, "ext_v485_shape_incremental.json"), encoding="utf8"))
R = d["results"]
INK, MUTED, GRID = "#1F2328", "#6E7781", "#E6EAEF"
C482, C485 = "#1565C0", "#C62828"

fig, axes = plt.subplots(1, 2, figsize=(11.6, 4.8), dpi=200,
                         gridspec_kw={"width_ratios": [1.55, 1]})
fig.patch.set_facecolor("white")

ax = axes[0]
shapes = ["cube", "cylinder", "rect"]
labels = ["cube\n(立方体)", "cylinder\n(圆柱)", "rect\n(长方体)"]
x = np.arange(3)
w = 0.34
a = [100 * R["v482"][s]["rate"] for s in shapes]
b = [100 * R["v485"][s]["rate"] for s in shapes]
ax.bar(x - w / 2, a, w, color=C482, label="v482（cube50 + cyl30）", zorder=3)
ax.bar(x + w / 2, b, w, color=C485, label="v485（cube80 + cyl30）", zorder=3)
for i in range(3):
    ax.text(x[i] - w / 2, a[i] + 2.5, "%d/30" % R["v482"][shapes[i]]["n_success"],
            ha="center", fontsize=10.5, color=C482, fontweight="bold")
    ax.text(x[i] + w / 2, b[i] + 2.5, "%d/30" % R["v485"][shapes[i]]["n_success"],
            ha="center", fontsize=10.5, color=C485, fontweight="bold")
ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=11, color=INK)
ax.set_ylim(0, 118); ax.set_yticks([0, 20, 40, 60, 80, 100])
ax.set_ylabel("成功率（%）", fontsize=11.5, color=INK)
ax.grid(axis="y", color=GRID, zorder=0)
for s in ("top", "right"): ax.spines[s].set_visible(False)
for s in ("left", "bottom"): ax.spines[s].set_color("#C9D1D9")
ax.tick_params(colors=MUTED)
ax.legend(fontsize=9.6, frameon=False, loc="lower left", ncol=2)
ax.set_title("同一全新带（72600–72629）上的配对复验", fontsize=12.5,
             color=INK, fontweight="bold")
ax.text(0.015, 0.965, "cube +1 局（救回 72624）　·　rect −8 局（9 局均未抬升，8 局 max_lift=0）",
        transform=ax.transAxes, fontsize=9.6, color=MUTED, va="top")

ax = axes[1]
tot = [100 * R["v482"]["total"]["rate"], 100 * R["v485"]["total"]["rate"]]
bars = ax.bar([0, 1], tot, color=[C482, C485], width=0.55, zorder=3)
for i, v in enumerate(tot):
    ax.text(i, v + 2, "%.1f%%" % v, ha="center", fontsize=14,
            fontweight="bold", color=[C482, C485][i])
    ax.text(i, v - 7, "%d/90" % [R["v482"]["total"]["n_success"],
                                 R["v485"]["total"]["n_success"]][i],
            ha="center", fontsize=11, color="white", fontweight="bold", zorder=5)
ax.set_xticks([0, 1]); ax.set_xticklabels(["v482\n（现役）", "v485\n（补 cube）"], fontsize=11, color=INK)
ax.set_ylim(0, 118); ax.set_yticks([0, 20, 40, 60, 80, 100])
ax.grid(axis="y", color=GRID, zorder=0)
for s in ("top", "right"): ax.spines[s].set_visible(False)
for s in ("left", "bottom"): ax.spines[s].set_color("#C9D1D9")
ax.tick_params(colors=MUTED)
ax.set_title("72600 带三形状合计（各 30 局）：净亏 7 局", fontsize=12.5,
             color=INK, fontweight="bold")

fig.tight_layout()
p = os.path.join(HERE, "figs", "fig_v485_tradeoff.png")
os.makedirs(os.path.dirname(p), exist_ok=True)
fig.savefig(p, facecolor="white", bbox_inches="tight")
print("wrote", p)
