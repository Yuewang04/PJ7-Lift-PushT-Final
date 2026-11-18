#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""117 - PPT-only LARGE-TYPE assets for A22/A23 (v3.21).

The full 4-panel 300 DPI report figures are deliberately NOT cropped into
the deck: cropping destroys titles and shrinks labels.  These two assets are
single-message, large-type panels built for 1280x720 projection.

Outputs (2520 x 1245 each):
  05_report/ppt_lbx_dev.png
  05_report/ppt_lbx_blind.png
Also copies them to PJ7_v3_Pre/assets/ for the slide DSL.
"""
import os
import sys
import json
import shutil

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
SDIR = os.path.join(ROOT, "scripts")
ASSETS = os.path.join(ROOT, "PJ7_v3_Pre", "assets")
sys.path.insert(0, SDIR)
import figure_style as FS

# Deliberately larger than the report default: PPT is projected, not printed.
plt.rcParams.update({"font.size": 20, "axes.titlesize": 25,
                     "axes.labelsize": 21, "xtick.labelsize": 18,
                     "ytick.labelsize": 18})
C = FS.C


def J(name, default=None):
    p = os.path.join(PDIR, name)
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def probe(name):
    d = J(name)
    if not d:
        return None
    return d["n_success"], d["n"], d["mean_max_reward"]


def dev_asset(out):
    items = [
        ("UAP 3.15", probe("v316_probe_ace_NOBOTH.json")),
        ("RHE 3.17", probe("v317_probe_FULL.json")),
        ("BPE 3.19", probe("v319_probe_FULL.json")),
        ("APB 3.18", probe("v318_probe_FIXED.json")),
        ("LBX D1", probe("v321_probe_D1.json")),
        ("LBX 3.21", probe("v321_probe_FULL.json")),
    ]
    items = [(n, v) for n, v in items if v]
    labels = [n for n, _ in items]
    vals = [v[0] / v[1] for _, v in items]
    txt = ["%d/%d" % (v[0], v[1]) for _, v in items]
    cols = [C["teal"] if "LBX 3.21" in n else
            C["blue2"] if "LBX D1" in n else C["slate"]
            for n in labels]
    fig, ax = plt.subplots(figsize=(12.6, 6.225), dpi=200)
    x = np.arange(len(items))
    b = ax.bar(x, vals, 0.62, color=cols, edgecolor="white", linewidth=2)
    for r, t, v in zip(b, txt, vals):
        ax.text(r.get_x() + r.get_width() / 2, v + 0.025, t,
                ha="center", va="bottom", fontsize=23, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=18)
    ax.set_ylim(0, 1.18)
    ax.set_ylabel("success rate (same 16 DEV seeds)", fontsize=20)
    ax.set_title("One variable: depth-2 lookahead  10/16  ->  16/16",
                 loc="left", fontsize=24, fontweight="bold", pad=18)
    ax.text(0.01, 0.965,
            "Every bar read from its own frozen probe JSON",
            transform=ax.transAxes, ha="left", va="top",
            fontsize=15, color=C["sub"])
    FS.style_axes(ax)
    # Keep the exact 2520x1245 canvas (12.6 x 6.225 in @ 200 dpi).
    # bbox_inches="tight" used to shrink the dev asset to 2133x1158.
    fig.tight_layout(pad=1.0)
    fig.savefig(out, dpi=200, facecolor="white")
    plt.close(fig)
    print("wrote", out)


def blind_asset(out):
    d = J("v321_holdout7_formal.json")
    pre = J("v321_holdout7_preregistration.json")
    if d is None:
        fig, ax = plt.subplots(figsize=(12.6, 6.225), dpi=200)
        ax.axis("off")
        ax.text(0.5, 0.5, "Holdout-7 result pending",
                ha="center", va="center", fontsize=34, color=C["sub"])
        fig.savefig(out, dpi=200, facecolor="white")
        plt.close(fig)
        print("wrote", out, "(pending)")
        return
    c = d["conditions"]
    st = d.get("statistics", {})
    fn = d.get("frozen_condition", {}).get("name", "LBX_FROZEN") \
        if isinstance(d.get("frozen_condition"), dict) else "LBX_FROZEN"
    comp = "OCVC_10_DRBH"
    mc = st.get("mcnemar_" + comp, {})
    bs = st.get("bootstrap_" + comp, {})
    p = mc.get("p_exact_two_sided", 1.0)
    ci = bs.get("ci95", [0.0, 0.0])
    checks = [
        ("success >= 13/20", c[fn]["n_success"] >= 13,
         "%d/20" % c[fn]["n_success"]),
        ("strictly greater than OCVC",
         c[fn]["n_success"] > c[comp]["n_success"],
         "%d/20 vs %d/20" % (c[fn]["n_success"], c[comp]["n_success"])),
        ("McNemar exact p less than 0.05", float(p) < 0.05, "p = %s" % p),
        ("bootstrap CI lower greater than 0",
         float(ci[0]) > 0, "lower = %s" % ci[0]),
    ]
    fig, ax = plt.subplots(figsize=(12.6, 6.225), dpi=200)
    ax.axis("off")
    ax.set_title("Holdout-7: four pre-declared clauses (one shot)",
                 loc="left", fontsize=25, fontweight="bold", pad=18)
    for i, (txt, ok, val) in enumerate(checks):
        y = 0.76 - i * 0.175
        col = C["teal"] if ok else C["red"]
        ax.add_patch(plt.Rectangle((0.015, y - 0.06), 0.97, 0.135,
                                   facecolor=C["band"],
                                   edgecolor=C["border"], linewidth=1.2,
                                   transform=ax.transAxes))
        ax.text(0.035, y + 0.007, "PASS" if ok else "FAIL",
                transform=ax.transAxes, fontsize=22, fontweight="bold",
                color=col, va="center")
        ax.text(0.20, y + 0.007, txt, transform=ax.transAxes,
                fontsize=19, va="center")
        ax.text(0.965, y + 0.007, val, transform=ax.transAxes,
                fontsize=19, va="center", ha="right", color=C["sub"])
    n = sum(1 for _, ok, _ in checks if ok)
    ax.text(0.5, 0.025, "%d / 4   |   no threshold relaxed, no group merged"
            % n, transform=ax.transAxes, ha="center", fontsize=20,
            fontweight="bold", color=C["teal"] if n == 4 else C["red"])
    # Keep the exact 2520x1245 canvas (12.6 x 6.225 in @ 200 dpi).
    # bbox_inches="tight" used to shrink the dev asset to 2133x1158.
    fig.tight_layout(pad=1.0)
    fig.savefig(out, dpi=200, facecolor="white")
    plt.close(fig)
    print("wrote", out, "clauses", n, "/ 4")


def main():
    os.makedirs(RDIR, exist_ok=True)
    os.makedirs(ASSETS, exist_ok=True)
    for name, fn in (("ppt_lbx_dev.png", dev_asset),
                     ("ppt_lbx_blind.png", blind_asset)):
        p = os.path.join(RDIR, name)
        fn(p)
        shutil.copyfile(p, os.path.join(ASSETS, name))
        from PIL import Image
        print("  ", name, Image.open(p).size, "px")


if __name__ == "__main__":
    main()
