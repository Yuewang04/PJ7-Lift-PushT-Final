#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""136 - PPT-only large-type asset for the v3.26 UBS slide (ZERO episodes).

Fixed 2520x1245 px @ 200 DPI, exactly matching the two existing PPT assets.
Every number comes from the frozen verdict JSON.
"""
import json
import os
import textwrap

import matplotlib.pyplot as plt
import numpy as np
import figure_style as FS

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(ROOT, "05_report", "ppt_ubs.png")
ARMS = ["OFF", "GATE", "GATE_STALL", "FIX_B3"]


def J(n):
    with open(os.path.join(PDIR, n), encoding="utf-8") as f:
        return json.load(f)


def main():
    v = J("v326_ubs_verdict.json")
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
        for r, a in zip(bars, ARMS):
            ax.text(r.get_x() + r.get_width() / 2,
                    r.get_height() + 0.055,
                    "%d/40" % per[p][a]["n_success"],
                    ha="center", va="bottom", fontsize=16,
                    color=FS.C["ink"], fontweight="bold", zorder=6,
                    bbox=dict(facecolor="white", edgecolor="none", pad=2.2))
    ax.set_xticks(xs)
    ax.set_xticklabels(["OFF\nfrozen LBX", "GATE\nadaptive B",
                        "GATE_STALL\nplateau widen", "FIX_B3\nconstant B=3"],
                       fontsize=15)
    ax.set_ylabel("success rate", fontsize=17)
    ax.set_ylim(0, 1.16)
    ax.tick_params(axis="y", labelsize=15)
    ax.tick_params(axis="x", labelsize=15)
    FS.style_axes(ax, ygrid=True, xgrid=False)
    ax.set_title("v3.26 UBS  ·  DEV-only two-pool screening  ·  "
                 "Wilson 95% CI", fontsize=21, color=FS.C["ink"],
                 fontweight="bold", pad=14, loc="left")
    ax.text(0.012, 0.975,
            "OFF is verified bit-identical to the frozen LBX rows; "
            "spec frozen before any episode",
            transform=ax.transAxes, ha="left", va="top", fontsize=14,
            color=FS.C["sub"],
            bbox=dict(facecolor="white", edgecolor="none", pad=2.0))
    ax.legend(loc="upper right", bbox_to_anchor=(0.99, 0.985),
              fontsize=15, frameon=True)
    col = FS.C["teal"] if v["promising_arms"] else FS.C["red"]
    short = ("TIER-3 NEGATIVE · hypothesis FALSIFIED under the "
             "pre-frozen rule · Tier 1 unchanged"
             if not v["promising_arms"] else
             "DEV-only PROMISING · NOT a confirmation · Tier 1 unchanged")
    sub = ("GATE / GATE_STALL net %+d seeds · FIX_B3 crosses pools "
           "(%+d / %+d) · plateau override never fired"
           % (v["contrasts"]["GATE"]["net"],
              v["per_pool"]["CAL"]["FIX_B3"]["n_success"] -
              v["per_pool"]["CAL"]["OFF"]["n_success"],
              v["per_pool"]["GEN"]["FIX_B3"]["n_success"] -
              v["per_pool"]["GEN"]["OFF"]["n_success"]))
    # Verdict lives in its OWN band below the axes so it can never cover
    # a bar, an error bar or an x-axis label.
    fig.tight_layout(rect=[0, 0.115, 1, 1], pad=1.0)
    fig.text(0.5, 0.068, short, ha="center", va="center", fontsize=15,
             color=col, fontweight="bold")
    fig.text(0.5, 0.030, sub, ha="center", va="center", fontsize=12.4,
             color=FS.C["sub"])
    fig.savefig(OUT, dpi=200, facecolor="white")
    from PIL import Image
    im = Image.open(OUT)
    print("wrote", OUT, im.size, "px")
    print("verdict", v["verdict"])
    assert im.size == (2520, 1245), "PPT asset size drifted: %s" % (
        im.size,)


if __name__ == "__main__":
    main()
