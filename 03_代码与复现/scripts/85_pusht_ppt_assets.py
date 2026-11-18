"""85 · Presentation-only charts for A20/A21 (large type, no crop artefacts)."""
import os
import sys
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
SDIR = os.path.join(ROOT, "scripts")
sys.path.insert(0, SDIR)
import figure_style as FS
FS.apply_rc()
C = FS.C


def J(n):
    with open(os.path.join(PDIR, n), encoding="utf-8") as f:
        return json.load(f)


dev, dvb, bl = (J("v313_dev_formal.json"),
                J("v313b_dev_formal.json"),
                J("v313_holdout6_formal.json"))


def style(ax, ymax):
    ax.set_ylim(0, ymax)
    ax.grid(axis="y", color="#DCE3EC", linewidth=0.8, alpha=0.75, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", labelsize=11)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color("#B7C1CE")
    ax.spines["bottom"].set_color("#B7C1CE")


# ---------------------------------------------------------------- DEV chart
keys = ([k for k in dev["conditions"] if k.startswith("CAP_")]
        + ["DCF_VV", "OCVC_10_DRBH"]
        + [k for k in dvb["conditions"] if k.startswith("CAP_")])
vals = []
for k in keys:
    src = dev["conditions"].get(k) or dvb["conditions"].get(k)
    vals.append(src["success_rate"])
labels = [k.replace("CAP_", "").replace("_10_DRBH", "*") for k in keys]
cols = [C["teal"] if k.startswith("CAP_") else C["blue2"] for k in keys]

fig, ax = plt.subplots(figsize=(8.4, 4.15), dpi=300, facecolor="white")
b = ax.bar(range(len(keys)), vals, color=cols, width=0.66, zorder=3)
for i, (bar, v) in enumerate(zip(b, vals)):
    ax.text(bar.get_x() + bar.get_width() / 2, v + 0.012, "%.3f" % v,
            ha="center", fontsize=10.5, fontweight="bold", color=C["ink"])
ax.set_xticks(range(len(keys)))
ax.set_xticklabels(labels, rotation=32, ha="right", fontsize=10.5)
ax.set_ylabel("DEV success rate", fontsize=12.5)
ax.set_title("DEV: portfolio ranking + continuous refinement",
             fontsize=15, fontweight="bold", color=C["ink"], loc="left", pad=12)
ax.text(0.0, 1.012, "2 frozen specs / 11 conditions / 40 seeds / one evaluator",
        transform=ax.transAxes, fontsize=10, color=C["sub"])
style(ax, max(vals) * 1.26)
fig.subplots_adjust(left=0.085, right=0.985, top=0.86, bottom=0.24)
out1 = os.path.join(RDIR, "ppt_cap_dev.png")
fig.savefig(out1, dpi=300, facecolor="white")
plt.close(fig)
print("[ppt-assets] wrote", out1)

# -------------------------------------------------------------- blind chart
bk = list(bl["conditions"])
rates = [bl["conditions"][k]["success_rate"] for k in bk]
lo = [bl["conditions"][k]["wilson95"][0] for k in bk]
hi = [bl["conditions"][k]["wilson95"][1] for k in bk]
cols2 = [C["teal"] if k == "CAP_FROZEN" else
         (C["slate"] if k in ("random", "DCF_TEACHER") else C["blue2"])
         for k in bk]
fig, ax = plt.subplots(figsize=(8.4, 4.15), dpi=300, facecolor="white")
ax.bar(range(len(bk)), rates, color=cols2, width=0.58, zorder=3)
ax.errorbar(range(len(bk)), rates,
            yerr=[[r - a for r, a in zip(rates, lo)],
                  [b - r for r, b in zip(rates, hi)]],
            fmt="none", ecolor=C["dark"], elinewidth=1.4,
            capsize=4, lw=1.3, zorder=4)
for i, k in enumerate(bk):
    ax.text(i, min(0.72, hi[i] + 0.028),
            "%d/%d" % (bl["conditions"][k]["n_success"],
                       bl["conditions"][k]["n"]),
            ha="center", fontsize=10.5, fontweight="bold", color=C["ink"])
ax.set_xticks(range(len(bk)))
ax.set_xticklabels(["FROZEN" if k == "CAP_FROZEN" else
                    k.replace("_10_DRBH", "*") for k in bk],
                   rotation=32, ha="right", fontsize=10.5)
ax.set_ylabel("Success rate", fontsize=12.5)
ax.set_title("Holdout-6: single pre-registered blind test",
             fontsize=15, fontweight="bold", color=C["ink"], loc="left", pad=12)
ax.text(0.0, 1.012, "17000-17019, never used  /  Wilson 95% CI  /  "
        "grey = random & privileged upper bound",
        transform=ax.transAxes, fontsize=10, color=C["sub"])
style(ax, max(hi) * 1.20)
fig.subplots_adjust(left=0.085, right=0.985, top=0.86, bottom=0.24)
out2 = os.path.join(RDIR, "ppt_cap_blind.png")
fig.savefig(out2, dpi=300, facecolor="white")
plt.close(fig)
print("[ppt-assets] wrote", out2)
