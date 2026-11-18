#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""107 - v3.19 mechanism-diagnosis figure, 300 DPI, JSON-driven.

Four panels, ALL from frozen read-only artefacts (zero new episodes):
  A  40-seed DEV complementarity ladder: best single 25/40, teacher 30/40,
     deployable union 34/40, all-condition union 38/40.  The union is
     explicitly labelled as NOT a deployable policy.
  B  TD x AA 2x2 interaction from the v3.16 ACE ablations.
  C  pi-disambiguation accuracy does NOT track success (point-biserial).
  D  stall hypothesis falsified: failed episodes keep changing reward.

English labels are used deliberately: the shared DejaVu Sans font has no
CJK glyphs, and mixed-font Chinese would break the visual system.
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


def J(path):
    p = path if os.path.isabs(path) else os.path.join(PDIR, path)
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(
        RDIR, "fig_v3_v319_mechanism.png"))
    args = ap.parse_args()

    dev = J("v315_dev_formal.json")
    verdict = J("v317_mechanism_verdict.json")
    stall = J("v316_stall_diagnosis.json")

    fig, axes = plt.subplots(2, 2, figsize=(16.2, 8.9))
    fig.subplots_adjust(left=0.075, right=0.975, top=0.885,
                        bottom=0.095, wspace=0.24, hspace=0.42)
    FS.eyebrow(fig, "PJ7  /  v3.19  /  READ-ONLY MECHANISM DIAGNOSIS  "
                    "(zero environment steps executed)")

    # ---------------- A : complementarity ladder -------------------------
    ax = axes[0][0]
    conds = dev["conditions"]
    seeds = set(range(18000, 18040))
    sol = {k: {int(r["seed"]) for r in v["rows"] if r.get("success")}
           for k, v in conds.items()}
    dep = [k for k in dev["conditions_order"]
           if "TEACHER" not in k and k not in
           ("random", "OCVC_10_DRBH", "CAP_REFINE")]
    best_single = max(len(sol[k]) for k in dep)
    teacher = len(sol["UAP_TEACHER"])
    union_dep = len(set().union(*[sol[k] for k in dep]))
    union_all = len(set().union(*[sol[k] for k in sol if k != "random"]))

    labels = ["Best single\ndeployable config",
              "Privileged\nteacher (single)",
              "Union of 5\ndeployable configs",
              "Union of ALL\nconditions"]
    vals = [best_single, teacher, union_dep, union_all]
    cols = [C["blue"], C["dark"], C["teal"], C["teal2"]]
    y = np.arange(len(labels))[::-1]
    bars = ax.barh(y, vals, height=0.56, color=cols, edgecolor="white",
                   linewidth=1.2)
    for b, v in zip(bars, vals):
        ax.text(v + 0.45, b.get_y() + b.get_height() / 2,
                "%d / 40" % v, va="center", ha="left",
                fontsize=11, fontweight="bold", color=C["ink"])
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9.5)
    ax.set_ylim(-1.0, 3.6)
    ax.set_xlim(0, 43)
    ax.set_xticks([0, 10, 20, 30, 40])
    ax.set_xlabel("DEV seeds solved (18000..18039)")
    ax.set_title("A  Complementarity, not perception, is the bottleneck",
                 loc="left", fontsize=12.5)
    ax.text(0.02, 0.03,
            "Union exceeds the teacher  |  A union is NOT a deployable policy",
            transform=ax.transAxes, fontsize=8.6, color=C["red"],
            bbox=dict(facecolor="white", edgecolor=C["border"],
                      boxstyle="round,pad=0.35"))
    FS.style_axes(ax)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=C["grid"], linewidth=0.7, alpha=0.8)

    # ---------------- B : TD x AA interaction ----------------------------
    ax = axes[0][1]
    grid = verdict["td_aa_interaction"]["grid"]
    on_aa = grid["TD_ON_AA_ON"]["n_success"]
    on_no = grid["TD_ON_AA_OFF"]["n_success"]
    off_aa = grid["TD_OFF_AA_ON"]["n_success"]
    off_no = grid["TD_OFF_AA_OFF"]["n_success"]
    x = np.arange(2)
    w = 0.34
    b1 = ax.bar(x - w / 2, [on_aa, off_aa], w, label="AA on",
                color=C["blue"], edgecolor="white", linewidth=1.2)
    b2 = ax.bar(x + w / 2, [on_no, off_no], w, label="AA off",
                color=C["slate"], edgecolor="white", linewidth=1.2)
    for bs in (b1, b2):
        for b in bs:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.18,
                    "%d/16" % int(b.get_height()), ha="center",
                    va="bottom", fontsize=10, fontweight="bold",
                    color=C["ink"])
    ax.set_xticks(x)
    ax.set_xticklabels(["TD on", "TD off"], fontsize=10.5)
    ax.set_ylim(-3.6, 17)
    ax.set_yticks([0, 4, 8, 12, 16])
    ax.set_ylabel("DEV successes (16-seed probe)")
    ax.set_title("B  TD x AA interaction: both new terms are unstable",
                 loc="left", fontsize=12.5)
    ax.legend(frameon=False, fontsize=9.5, loc="upper left",
              ncol=2, bbox_to_anchor=(0.0, 1.0))
    inter = verdict["td_aa_interaction"]["interaction"]
    ax.text(0.02, 0.035,
            "AA effect: -1 (TD off) / +1 (TD on)   interaction = +%d\n"
            "Simplest config (no TD, no AA) ties the best: 11/16" % inter,
            transform=ax.transAxes, ha="left", va="bottom", fontsize=8.5,
            color=C["sub"],
            bbox=dict(facecolor="white", edgecolor=C["border"],
                      boxstyle="round,pad=0.35"))
    FS.style_axes(ax)

    # ---------------- C : pi accuracy vs success -------------------------
    ax = axes[1][0]
    rows = verdict["pi_hypothesis"]["per_condition"]
    rows = sorted(rows, key=lambda r: r["label"])
    names = [r["label"].replace("ACE_", "") for r in rows]
    low = [r["success_rate_low_pi"] if r["success_rate_low_pi"] is not None
           else 0.0 for r in rows]
    high = [r["success_rate_high_pi"] if r["success_rate_high_pi"] is not None
            else 0.0 for r in rows]
    x = np.arange(len(rows))
    ax.bar(x - w / 2, low, w, label="pi accuracy < 0.75",
           color=C["amber"], edgecolor="white", linewidth=1.2)
    ax.bar(x + w / 2, high, w, label="pi accuracy >= 0.75",
           color=C["blue2"], edgecolor="white", linewidth=1.2)
    ax.set_xticks(x)
    ax.set_xticklabels(names, fontsize=9)
    ax.set_ylim(-0.46, 1.38)
    ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2])
    ax.set_ylabel("success rate within group")
    ax.set_title("C  pi-disambiguation accuracy does not predict success",
                 loc="left", fontsize=12.5)
    ax.legend(frameon=False, fontsize=9, loc="upper left", ncol=2,
              bbox_to_anchor=(0.0, 1.0))
    for i, r in enumerate(rows):
        rp = r["point_biserial_pi_vs_success"]
        ax.text(i, 1.02, "r=%s" % (rp if rp is not None else "n/a"),
                ha="center", va="bottom", fontsize=8, color=C["sub"])
    ax.text(0.02, 0.035,
            "r changes sign across configs; clean configs ~ 0\n"
            "0.54 accuracy succeeds, 0.99 accuracy fails",
            transform=ax.transAxes, ha="left", va="bottom", fontsize=8.5,
            color=C["sub"],
            bbox=dict(facecolor="white", edgecolor=C["border"],
                      boxstyle="round,pad=0.35"))
    FS.style_axes(ax)

    # ---------------- D : stall falsification ----------------------------
    ax = axes[1][1]
    st = stall["stall"]
    nm = [s["label"].split(" (")[0].replace("UAP_", "U:")
          .replace("ACE_", "A:") for s in st]
    fs = [s["fail_mean"]["tail_fraction"] or 0.0 for s in st]
    ss = [s["success_mean"]["tail_fraction"] or 0.0 for s in st]
    x = np.arange(len(st))
    ax.bar(x - w / 2, fs, w, label="failed episodes",
           color=C["red"], edgecolor="white", linewidth=1.2)
    ax.bar(x + w / 2, ss, w, label="successful episodes",
           color=C["teal2"], edgecolor="white", linewidth=1.2)
    ax.set_xticks(x)
    ax.set_xticklabels(nm, rotation=0, ha="center", fontsize=7.5)
    ax.set_ylim(-0.075, 0.24)
    ax.set_yticks([0, 0.05, 0.10, 0.15, 0.20])
    ax.set_ylabel("mean tail flat fraction")
    ax.set_title("D  Stall hypothesis falsified",
                 loc="left", fontsize=12.5)
    ax.legend(frameon=False, fontsize=9, loc="upper left", ncol=2,
              bbox_to_anchor=(0.0, 1.0))
    dead = verdict["stall_hypothesis"]["fail_with_tail_flat_ge_100"]
    ax.text(0.02, 0.035,
            "Failures keep changing reward at ~the same rate\n"
            "episodes with >=100-step dead tail: %d of 8 condition pools"
            % dead,
            transform=ax.transAxes, ha="left", va="bottom", fontsize=8.5,
            color=C["sub"],
            bbox=dict(facecolor="white", edgecolor=C["border"],
                      boxstyle="round,pad=0.35"))
    FS.style_axes(ax)

    os.makedirs(RDIR, exist_ok=True)
    FS.save(fig, args.out)
    from PIL import Image
    im = Image.open(args.out)
    print("wrote", args.out, im.size, "px",
          "dpi", im.info.get("dpi"))
    print("ladder", best_single, teacher, union_dep, union_all)
    print("grid", on_aa, on_no, off_aa, off_no, "interaction", inter)


if __name__ == "__main__":
    main()
