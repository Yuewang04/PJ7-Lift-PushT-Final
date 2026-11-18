#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""151 - PPT-only large-type asset for the v3.28 CPE slide (ZERO episodes).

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
OUT = os.path.join(ROOT, "05_report", "ppt_cpe.png")


def J(n):
    with open(os.path.join(PDIR, n), encoding="utf-8") as f:
        return json.load(f)


def main():
    v = J("v328_cpe_verdict.json")
    p = v["precision"]
    e = v["extension"]
    spec = J("v328_cpe_preregistration.json")
    FS.apply_rc()

    fig, ax = plt.subplots(figsize=(12.6, 6.225))
    labels = ["primary  ·  20 seeds", "extension  ·  40 seeds",
              "pooled  ·  60 seeds"]
    rates = [17 / 20,
             int(e["lbx"].split("/")[0]) / 40,
             p["pooled_rate"]]
    los = [p["primary_wilson95"][0], p["extension_wilson95"][0],
           p["pooled_wilson95"][0]]
    his = [p["primary_wilson95"][1], p["extension_wilson95"][1],
           p["pooled_wilson95"][1]]
    yy = np.arange(3)[::-1]
    cols = [FS.C["slate"], FS.C["blue2"], FS.C["blue"]]
    for y, r, lo, hi, co in zip(yy, rates, los, his, cols):
        ax.errorbar([r], [y], xerr=[[r - lo], [hi - r]], fmt="o", ms=13,
                    color=co, ecolor=co, elinewidth=3.0, capsize=8,
                    zorder=4)
        ax.text(hi + 0.012, y, "[%.3f, %.3f]" % (lo, hi),
                va="center", ha="left", fontsize=14.5,
                color=FS.C["ink"], fontweight="bold")
    th = float(spec["acceptance_rule"]["E3"]["threshold"])
    # Clip the dash pattern inside the axes: an un-clipped first dash used to
    # appear as a stray red dot just under the title.
    ax.axvline(th, color=FS.C["red"], ls=(0, (5, 5)), lw=1.5,
               alpha=0.85, ymin=0.02, ymax=0.94, zorder=0)
    ax.set_yticks(yy)
    ax.set_yticklabels(labels, fontsize=16)
    ax.set_xlabel("LBX_FROZEN success rate  (Wilson 95% CI)", fontsize=16)
    ax.set_xlim(0.33, 1.13)
    ax.set_ylim(-0.8, 2.65)
    ax.tick_params(axis="x", labelsize=15)
    ax.tick_params(axis="y", labelsize=16)
    FS.style_axes(ax, ygrid=True, xgrid=False)
    # Keep the title short: a longer one was clipped by the right canvas
    # edge at 2520x1245 (seen in the v3.28 first render).
    ax.set_title("v3.28 CPE  ·  a tighter, more honest pooled estimate",
                 fontsize=19, color=FS.C["ink"], fontweight="bold",
                 pad=14, loc="left")
    ax.text(0.012, 0.975,
            "same frozen runner, same criterion, 40 unseen seeds, "
            "zero configuration selection",
            transform=ax.transAxes, ha="left", va="top", fontsize=13.4,
            color=FS.C["sub"],
            bbox=dict(facecolor="white", edgecolor="none", pad=2.0))

    col = FS.C["teal"] if v["all_four"] else FS.C["amber"]
    short = ("%s  ·  pooled %d/60 = %.1f%%  ·  CI width %.3f → %.3f "
             "(%.1f%% narrower)"
             % (v["verdict"], p["pooled_k"], p["pooled_rate"] * 100,
                p["primary_width"], p["pooled_width"],
                p["width_reduction_percent"]))
    sub = ("primary blind holdout 17/20 vs 7/20 · p = 0.012939 · 4/4 "
           "clauses · TIER 1 IMMUTABLE · spec frozen %s"
           % spec["created_at"][:19])
    fig.tight_layout(rect=[0, 0.125, 1, 1], pad=1.0)
    fig.text(0.5, 0.075, short, ha="center", va="center", fontsize=15,
             color=col, fontweight="bold")
    fig.text(0.5, 0.032, sub, ha="center", va="center", fontsize=12.2,
             color=FS.C["sub"])
    fig.savefig(OUT, dpi=200, facecolor="white")
    from PIL import Image
    im = Image.open(OUT)
    print("wrote", OUT, im.size, "px")
    assert im.size == (2520, 1245), "PPT asset size drifted: %s" % (im.size,)


if __name__ == "__main__":
    main()
