#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""142 - PPT-only large-type asset for the v3.27 CBE slide (ZERO episodes).

Fixed 2520x1245 px @ 200 DPI, matching the existing PPT assets.
Every number comes from the frozen verdict JSON.
"""
import json
import os

import matplotlib.pyplot as plt
import numpy as np
import figure_style as FS

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(ROOT, "05_report", "ppt_cbe.png")
ARMS = ["OFF", "N2_24", "N2_36", "N2_ALL"]
CAND = ["N2_24", "N2_36", "N2_ALL"]


def J(n):
    with open(os.path.join(PDIR, n), encoding="utf-8") as f:
        return json.load(f)


def main():
    v = J("v327_cbe_verdict.json")
    per = v["per_pool"]
    FS.apply_rc()
    fig, ax = plt.subplots(figsize=(12.6, 6.225))
    xs = np.arange(len(ARMS))
    w = 0.36
    for off, p, col in zip([-w / 2, w / 2], ["CAL", "GEN"],
                           [FS.C["blue"], FS.C["teal"]]):
        rates = [per[p][a]["success_rate"] for a in ARMS]
        lo = [per[p][a]["wilson95"][0] for a in ARMS]
        hi = [per[p][a]["wilson95"][1] for a in ARMS]
        bars = ax.bar(xs + off, rates, w, color=col, label=p, zorder=3)
        ax.errorbar(xs + off, rates,
                    yerr=[np.array(rates) - np.array(lo),
                          np.array(hi) - np.array(rates)],
                    fmt="none", ecolor=FS.C["dark"], elinewidth=1.8,
                    capsize=5, zorder=4)
        # Inside-the-bar white labels keep the Wilson CI whiskers (which
        # start exactly at the bar top) from piercing the numbers.
        for r, a in zip(bars, ARMS):
            ax.text(r.get_x() + r.get_width() / 2,
                    r.get_height() - 0.075,
                    "%d/40" % per[p][a]["n_success"],
                    ha="center", va="center", fontsize=15.5,
                    color="white", fontweight="bold", zorder=6)
    ax.set_xticks(xs)
    ax.set_xticklabels(["OFF\nn2=12 (25%)", "N2_24\nn2=24 (50%)",
                        "N2_36\nn2=36 (75%)", "N2_ALL\nn2=48 (100%)"],
                       fontsize=15)
    ax.set_ylabel("success rate", fontsize=17)
    ax.set_ylim(0, 1.16)
    ax.tick_params(axis="y", labelsize=15)
    ax.tick_params(axis="x", labelsize=15)
    FS.style_axes(ax, ygrid=True, xgrid=False)
    ax.set_title("v3.27 CBE  ·  second-layer coverage sweep  ·  "
                 "Wilson 95% CI", fontsize=21, color=FS.C["ink"],
                 fontweight="bold", pad=14, loc="left")
    ax.text(0.012, 0.975,
            "frozen runner unchanged; ONLY n2 varies; OFF bit-identical "
            "to frozen LBX; spec frozen before any episode",
            transform=ax.transAxes, ha="left", va="top", fontsize=13.4,
            color=FS.C["sub"],
            bbox=dict(facecolor="white", edgecolor="none", pad=2.0))
    ax.legend(loc="upper right", bbox_to_anchor=(0.99, 0.985),
              fontsize=15, frameon=True)
    col = FS.C["teal"] if v["promising_arms"] else FS.C["red"]
    short = ("DEV-ONLY PROMISING · NOT a confirmation · Tier 1 unchanged"
             if v["promising_arms"] else
             "TIER-3 NEGATIVE · hypothesis FALSIFIED under the "
             "pre-frozen rule · Tier 1 unchanged")
    nets = ", ".join("%s net %+d" % (a, v["contrasts"][a]["net"])
                     for a in CAND)
    sub = "paired seeds vs OFF: %s  ·  C1-C4 frozen in advance" % nets
    fig.tight_layout(rect=[0, 0.115, 1, 1], pad=1.0)
    fig.text(0.5, 0.068, short, ha="center", va="center", fontsize=15,
             color=col, fontweight="bold")
    fig.text(0.5, 0.030, sub, ha="center", va="center", fontsize=12.4,
             color=FS.C["sub"])
    fig.savefig(OUT, dpi=200, facecolor="white")
    from PIL import Image
    im = Image.open(OUT)
    print("wrote", OUT, im.size, "px")
    assert im.size == (2520, 1245), "PPT asset size drifted: %s" % (im.size,)


if __name__ == "__main__":
    main()
