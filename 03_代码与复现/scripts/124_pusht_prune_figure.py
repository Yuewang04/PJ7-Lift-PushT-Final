#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""124 - v3.22/v3.23 mechanism-boundary figure, 300 DPI, JSON-driven.

Four panels, all from frozen read-only artefacts (zero new episodes):
  A  v3.22 MCL: all six added-complexity arms regress vs the v3.21 control.
  B  v3.21 LBX ablation: branch budget is NON-monotonic; the privileged
     true-state teacher is WORSE than the deployable vision policy.
  C  Zero-episode re-classification of the eight remaining 40-seed DEV
     failures; three are band/termination failures, not pose-planning ones.
  D  v3.23 PRUNE single-variable removals (40-seed DEV), or an explicit
     "pending" note if the frozen result has not landed yet.  No number
     is ever pre-filled.

English labels only: the shared DejaVu Sans font has no CJK glyphs.
"""
import os
import sys
import json
import argparse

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


def J(name, optional=False):
    p = os.path.join(PDIR, name)
    if optional and not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def style(ax, ygrid=True):
    FS.style_axes(ax, ygrid=True, xgrid=False)
    if ygrid:
        ax.grid(axis="y", color=C["grid"], linewidth=0.8, alpha=0.9)
    else:
        ax.grid(axis="y", visible=False)
    ax.grid(axis="x", visible=False)


def note(ax, text, right=False):
    """Caption in the TOP inner margin, never over bars or tick labels."""
    ax.text(0.985 if right else 0.015, 0.965, text,
            transform=ax.transAxes,
            ha="right" if right else "left", va="top",
            fontsize=8.6, color=C["sub"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(
        RDIR, "fig_v3_v322_mcl.png"))
    args = ap.parse_args()

    mcl = J("v322_mcl_verdict.json")
    lbx = J("v321_lbx_verdict.json")
    modes = J("v323_failure_modes.json")
    prune = J("v323_dev_formal.json", optional=True)

    fig, axes = plt.subplots(2, 2, figsize=(16.2, 8.9))
    fig.subplots_adjust(left=0.078, right=0.975, top=0.875,
                        bottom=0.135, wspace=0.24, hspace=0.42)
    FS.eyebrow(fig, "PJ7  /  PUSHT  /  v3.22-v3.23  /  DEV-ONLY EXPLORATION")
    fig.text(0.012, 0.928,
             "Adding complexity regresses 6/6; the remaining headroom is "
             "in the termination band, not in perception",
             fontsize=15.5, color=C["ink"], ha="left",
             va="center", fontweight="bold")

    # ---- A: v3.22 MCL ---------------------------------------------------
    ax = axes[0][0]
    names = ["OFF", "SOFT", "GOAL", "SOFT_GOAL", "SOFT_B3",
             "GOAL_B3", "MACRO_SOFT"]
    vals = [mcl["conditions"][n]["n_success"] for n in names]
    cols = [C["teal"] if n == "OFF" else
            C["red"] if "MACRO" in n else C["blue2"] for n in names]
    x = np.arange(len(names))
    b = ax.bar(x, vals, 0.62, color=cols, edgecolor="white", linewidth=1.6)
    for r, v in zip(b, vals):
        ax.text(r.get_x() + r.get_width() / 2, v + 0.35, str(v),
                ha="center", va="bottom", fontsize=10.5, fontweight="bold")
    ax.axhline(16, color=C["teal"], linestyle="--", linewidth=1.2, alpha=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(["OFF", "SOFT", "GOAL", "SOFT\nGOAL",
                        "SOFT\nB3", "GOAL\nB3", "MACRO\nSOFT"],
                       fontsize=8.8)
    ax.set_ylabel("successes / 16 DEV seeds", fontsize=10)
    ax.set_ylim(0, 19.5)
    ax.set_title("A  v3.22 MCL: every added switch regresses",
                 loc="left", fontsize=12.5, fontweight="bold", pad=11)
    note(ax, "OFF reproduces frozen v3.21 LBX bit-for-bit; "
             "macro splices are worst (smoke 1/4)")
    style(ax)

    # ---- B: v3.21 LBX ablation ------------------------------------------
    ax = axes[0][1]
    order = ["D1", "B1", "B3", "G035", "TEACHER", "FULL"]
    lab = ["depth-1", "B=1", "B=3", "gamma=.35", "teacher", "B=2 (full)"]
    vals = [lbx["conditions"][n]["n_success"] for n in order]
    cols = [C["slate"], C["blue3"], C["blue3"], C["blue2"],
            C["dark"], C["teal"]]
    x = np.arange(len(order))
    b = ax.bar(x, vals, 0.6, color=cols, edgecolor="white", linewidth=1.6)
    for r, v in zip(b, vals):
        ax.text(r.get_x() + r.get_width() / 2, v + 0.35, str(v),
                ha="center", va="bottom", fontsize=10.5, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(["depth-1", "B=1", "B=3", "gamma\n=.35",
                        "teacher", "B=2\nfull"], fontsize=8.8)
    ax.set_ylabel("successes / 16 DEV seeds", fontsize=10)
    ax.set_ylim(0, 19.5)
    ax.set_title("B  Branch budget non-monotonic; teacher is not better",
                 loc="left", fontsize=12.5, fontweight="bold", pad=11)
    note(ax, "B=2 peak (16) vs B=3 (12); privileged true state 14 < "
             "deployable vision 16")
    style(ax)

    # ---- C: failure-mode categories --------------------------------------
    ax = axes[1][0]
    cc = modes["category_counts"]
    keys = ["E_pose_orientation_plateau", "D_visual_state_collapse",
            "B_near_miss_band_hold", "A_termination_cliff_overshoot"]
    short = ["pose / angle\nplateau", "visual state\ncollapse",
             "near-miss\nband hold", "termination\ncliff"]
    vals = [cc.get(k, 0) for k in keys]
    cols = [C["slate"], C["dark"], C["amber"], C["red"]]
    y = np.arange(len(keys))
    b = ax.barh(y, vals, 0.6, color=cols, edgecolor="white", linewidth=1.6)
    for r, v in zip(b, vals):
        ax.text(v + 0.12, r.get_y() + r.get_height() / 2, str(v),
                va="center", fontsize=11, fontweight="bold")
    ax.set_yticks(y)
    ax.set_yticklabels(short, fontsize=9)
    ax.set_xlabel("failed DEV seeds (of 8)", fontsize=10)
    ax.set_xlim(0, 5.6)
    ax.set_title("C  Eight remaining DEV failures re-classified",
                 loc="left", fontsize=12.5, fontweight="bold", pad=11)
    note(ax, "3 seeds need cliff guarding / earlier parking, "
             "not better pose planning", right=True)
    style(ax, ygrid=False)
    ax.grid(axis="x", visible=True, color=C["grid"],
            linewidth=0.8, alpha=0.9)
    ax.grid(axis="y", visible=False)

    # ---- D: v3.23 PRUNE --------------------------------------------------
    ax = axes[1][1]
    if prune is not None:
        pn = [n.replace("PRUNE_", "") for n in prune["conditions_order"]]
        pv = [prune["conditions"][n]["n_success"]
              for n in prune["conditions_order"]]
        cols = [C["teal"] if v >= 32 else C["blue2"] if v >= 28
                else C["slate"] for v in pv]
        x = np.arange(len(pn))
        b = ax.bar(x, pv, 0.62, color=cols, edgecolor="white", linewidth=1.6)
        for r, v in zip(b, pv):
            ax.text(r.get_x() + r.get_width() / 2, v + 0.6, str(v),
                    ha="center", va="bottom", fontsize=9.5,
                    fontweight="bold")
        ax.axhline(32, color=C["teal"], linestyle="--",
                   linewidth=1.2, alpha=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels(pn, fontsize=8.0)
        ax.set_ylabel("successes / 40 DEV seeds", fontsize=10)
        ax.set_ylim(0, 44)
        note_txt = ("DEV-only: no confirmation seed consumed, no post-hoc "
                    "promotion, seventh block NOT re-ranked")
    else:
        ax.axis("off")
        ax.text(0.5, 0.58, "v3.23 PRUNE DEV evaluation pending",
                ha="center", va="center", fontsize=14,
                color=C["sub"], fontweight="bold", transform=ax.transAxes)
        ax.text(0.5, 0.42, "No number is pre-filled before the frozen "
                "result lands", ha="center", va="center", fontsize=10,
                color=C["sub"], transform=ax.transAxes)
        note_txt = ("Spec frozen before any PRUNE episode; result shown "
                    "only after it is written to disk")
    ax.set_title("D  v3.23 PRUNE: single-variable removals",
                 loc="left", fontsize=12.5, fontweight="bold", pad=11)
    note(ax, note_txt)
    if prune is not None:
        style(ax)

    FS.save(fig, args.out)
    from PIL import Image
    im = Image.open(args.out)
    print("wrote", args.out, im.size, "px dpi", im.info.get("dpi"))
    print("MCL", [mcl["conditions"][n]["n_success"] for n in names])
    print("LBX", [lbx["conditions"][n]["n_success"] for n in order])
    print("failure categories", cc)
    print("PRUNE", "pending" if prune is None else
          [prune["conditions"][n]["n_success"]
           for n in prune["conditions_order"]])


if __name__ == "__main__":
    main()
