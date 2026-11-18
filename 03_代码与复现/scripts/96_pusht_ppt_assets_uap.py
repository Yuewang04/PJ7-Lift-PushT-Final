"""96 - Presentation-only charts for v3.15 appendix A22/A23.

Large type, standalone rendering (never crop a 2x2 figure: cropping breaks
titles and mixes neighbouring panels' axis labels).  300 DPI.
"""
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


dev = J("v315_dev_formal.json")
bl = J("v315_holdout7_formal.json")
pr = J("v315_holdout7_preregistration.json")


def style(ax, ymax):
    ax.set_ylim(0, ymax)
    ax.grid(axis="y", color="#DCE3EC", linewidth=0.8, alpha=0.75, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", labelsize=11)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color("#B7C1CE")
    ax.spines["bottom"].set_color("#B7C1CE")


# ------------------------------------------------------------- DEV chart ----
keys = [k for k in dev["conditions_order"] if k.startswith("UAP_")
        and k != "UAP_TEACHER"]
keys += [k for k in ("CAP_REFINE", "OCVC_10_DRBH")
         if k in dev["conditions"]]
vals = [dev["conditions"][k]["success_rate"] for k in keys]
labels = [k.replace("UAP_", "").replace("CAP_", "c:")
          .replace("_10_DRBH", "*") for k in keys]
cols = [C["teal"] if k.startswith("UAP_") else C["blue2"] for k in keys]

fig, ax = plt.subplots(figsize=(8.4, 4.15), dpi=300, facecolor="white")
b = ax.bar(range(len(keys)), vals, color=cols, width=0.66, zorder=3)
for bar, v in zip(b, vals):
    ax.text(bar.get_x() + bar.get_width() / 2, v + 0.012, "%.3f" % v,
            ha="center", fontsize=10.5, fontweight="bold", color=C["ink"])
ax.set_xticks(range(len(keys)))
ax.set_xticklabels(labels, rotation=30, ha="right", fontsize=10.5)
ax.set_ylabel("DEV success rate", fontsize=12.5)
ax.set_title("DEV 18000-18039: UAP component ablations, one evaluator",
             fontsize=13.5, fontweight="bold", color=C["ink"], pad=12)
style(ax, max(vals + [0.2]) * 1.32 + 0.02)
fig.text(0.012, 0.015,
         "teal = UAP variants  |  blue = prior methods  |  "
         "40 exploratory seeds, frozen spec before any episode",
         fontsize=9.5, color=C["sub"])
fig.tight_layout(rect=(0, 0.045, 1, 1))
out1 = os.path.join(RDIR, "ppt_uap_dev.png")
fig.savefig(out1, dpi=300, facecolor="white")
plt.close(fig)
print("wrote", out1)

# ----------------------------------------------------------- blind chart ----
order = list(bl["conditions_order"])
frozen = bl["frozen_condition"]["name"]
rates = [bl["conditions"][k]["success_rate"] for k in order]
lo = [bl["conditions"][k]["wilson95"][0] for k in order]
hi = [bl["conditions"][k]["wilson95"][1] for k in order]
cols = [C["teal"] if k == frozen else
        (C["slate"] if k in ("random", "UAP_TEACHER") else C["blue2"])
        for k in order]

fig, ax = plt.subplots(figsize=(8.4, 4.15), dpi=300, facecolor="white")
ax.bar(range(len(order)), rates, color=cols, width=0.60, zorder=3)
ax.errorbar(range(len(order)), rates,
            yerr=[[r - a for r, a in zip(rates, lo)],
                  [b - r for r, b in zip(rates, hi)]],
            fmt="none", ecolor=C["dark"], elinewidth=1.5,
            capsize=4.0, lw=1.4, zorder=4)
ytop = max(0.82, max(hi) * 1.20)
for i, k in enumerate(order):
    ax.text(i, min(ytop - 0.02, hi[i] + 0.025),
            "%d/%d" % (bl["conditions"][k]["n_success"],
                       bl["conditions"][k]["n"]),
            ha="center", fontsize=10.5, fontweight="bold", color=C["ink"])
ax.set_xticks(range(len(order)))
ax.set_xticklabels(["FROZEN" if k == frozen
                    else k.replace("UAP_", "u:").replace("BCP_", "b:")
                    .replace("_10_DRBH", "*")
                    for k in order], rotation=30, ha="right", fontsize=10.0)
ax.set_ylabel("Success rate", fontsize=12.5)
ax.set_title("Holdout-7 19000-19019: one pre-registered blind test",
             fontsize=13.5, fontweight="bold", color=C["ink"], pad=12)
style(ax, ytop)

key = pr["acceptance_rule"]["primary_comparator"]
mc = bl["statistics"].get("mcnemar_" + key, {})
bs = bl["statistics"].get("bootstrap_" + key, {})
kf = bl["conditions"][frozen]["n_success"]
ko = bl["conditions"][key]["n_success"]
ci = bs.get("ci95", [float("nan"), float("nan")])
checks = [kf >= 13, kf > ko,
          mc.get("p_exact_two_sided", 1.0) < 0.05,
          bool(ci) and ci[0] > 0]
txt = ("four pre-declared clauses: %d/4 PASS   |   McNemar p=%.4f   |   "
       "bootstrap CI [%+.4f, %+.4f]"
       % (sum(checks), mc.get("p_exact_two_sided", float("nan")),
          ci[0], ci[1]))
fig.text(0.012, 0.015, txt, fontsize=9.5,
         color=C["teal"] if all(checks) else C["red"], fontweight="bold")
fig.tight_layout(rect=(0, 0.055, 1, 1))
out2 = os.path.join(RDIR, "ppt_uap_blind.png")
fig.savefig(out2, dpi=300, facecolor="white")
plt.close(fig)
print("wrote", out2)
