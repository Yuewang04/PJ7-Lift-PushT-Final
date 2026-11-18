#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""150 - v3.28 CPE figure, 300 DPI, JSON-driven, ZERO episodes.

A  the real weakness: 20-seed Wilson CI is wide; show primary / extension /
   pooled intervals and how much the pooled interval tightens
B  three arms on the 40-seed extension block (teacher = upper bound only)
C  deployability-gap certificate: are the remaining failures intrinsically
   unsolved, or already solvable by the privileged teacher?
D  the four clauses that were frozen BEFORE any extension episode

Layout rules learned from v3.26/v3.27 (do not regress):
  * NO FS.eyebrow - it collides with FS.headline's sub-caption
  * numeric labels INSIDE bars in white - a Wilson whisker starts at the bar
    top and pierces any label placed above it
  * no in-axes legend / per-clause badges in panel D
  * verdict lines live in their own band below all axes
"""
import json
import os

import matplotlib.pyplot as plt
import numpy as np

import figure_style as FS

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(ROOT, "05_report", "fig_v3_v328_cpe.png")


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def style(ax):
    FS.style_axes(ax, ygrid=True, xgrid=False)
    ax.tick_params(axis="x", labelsize=9.2)
    ax.tick_params(axis="y", labelsize=9.2)


def main():
    FS.apply_rc()
    v = J("v328_cpe_verdict.json")
    spec = J("v328_cpe_preregistration.json")
    p = v["precision"]
    e = v["extension"]
    cl = v["clauses"]

    fig, axs = plt.subplots(2, 2, figsize=(15.6, 8.8))
    a, b, c, d = axs.ravel()

    # ---------- A: interval precision -------------------------------------
    labels = ["primary\n20 seeds", "extension\n40 seeds", "pooled\n60 seeds"]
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
        a.errorbar([r], [y],
                   xerr=[[r - lo], [hi - r]], fmt="o", ms=9,
                   color=co, ecolor=co, elinewidth=2.4, capsize=6,
                   zorder=4)
        a.text(hi + 0.012, y, "[%.3f, %.3f]" % (lo, hi),
               va="center", ha="left", fontsize=9.0,
               color=FS.C["ink"], fontweight="bold")
    th = float(spec["acceptance_rule"]["E3"]["threshold"])
    a.axvline(th, color=FS.C["red"], ls="--", lw=1.3, zorder=0)
    a.set_yticks(yy)
    a.set_yticklabels(labels)
    a.set_xlabel("LBX_FROZEN success rate  (Wilson 95% CI)")
    a.set_xlim(0.35, 1.16)
    a.set_ylim(-1.0, 2.75)
    # Horizontal caption at the bottom of the panel: a rotated inline label
    # next to the dashed line used to collide with the headline sub-caption.
    a.text(0.36, -0.82,
           "dashed = primary lower bound %.4f; E3 requires the pooled "
           "lower bound to move RIGHT" % th,
           ha="left", va="center", fontsize=8.7, color=FS.C["red"])
    FS.headline(a, "A  The 20-seed estimate was optimistic; pooling "
                "tightens it",
                "primary %.0f%% (n=20) -> pooled %.0f%% (n=60)  ·  "
                "CI width %.3f -> %.3f  ·  two-stage registered design"
                % (100 * 17 / 20, p["pooled_rate"] * 100,
                   p["primary_width"], p["pooled_width"]))

    # ---------- B: extension block, three arms ----------------------------
    arms = ["LBX_FROZEN", "OCVC_10_DRBH", "LBX_TEACHER"]
    short = ["deployable\nLBX", "prior method\nOCVC", "privileged\nteacher"]
    ks = [int(e["lbx"].split("/")[0]), int(e["ocvc"].split("/")[0]),
          int(e["teacher"].split("/")[0])]
    cis = [e["lbx_wilson95"], e["ocvc_wilson95"], e["teacher_wilson95"]]
    xs = np.arange(3)
    rr = [k / 40 for k in ks]
    barcols = [FS.C["blue"], FS.C["slate"], FS.C["dark"]]
    bars = b.bar(xs, rr, 0.56, color=barcols, zorder=3)
    b.errorbar(xs, rr,
               yerr=[np.array(rr) - np.array([x[0] for x in cis]),
                     np.array([x[1] for x in cis]) - np.array(rr)],
               fmt="none", ecolor=FS.C["dark"], elinewidth=1.6,
               capsize=5, zorder=4)
    for r, k in zip(bars, ks):
        b.text(r.get_x() + r.get_width() / 2, r.get_height() - 0.075,
               "%d/40" % k, ha="center", va="center", fontsize=11,
               color="white", fontweight="bold", zorder=6)
    b.set_xticks(xs)
    b.set_xticklabels(short)
    b.set_ylabel("success rate")
    b.set_ylim(0, 1.14)
    FS.headline(b, "B  Independent 40-seed extension block "
                "(23000..23039)",
                "same frozen runner 111, same criterion, zero config "
                "selection; teacher is an upper bound only")

    # ---------- C: deployability gap certificate --------------------------
    cert = v["deployability_gap_certificate"]
    keys = [("primary", "PRIMARY\n20 seeds"),
            ("extension", "EXTENSION\n40 seeds")]
    yy2 = np.arange(2)[::-1]
    for y, (key, lab) in zip(yy2, keys):
        g = cert[key]
        nt = len(g["teacher_solves_those"])
        nb = len(g["both_fail"])
        c.barh(y, nt, 0.44, color=FS.C["teal"], zorder=3)
        if nb:
            c.barh(y, nb, 0.44, left=nt, color=FS.C["red"], zorder=3)
        c.text(nt + nb + 0.15, y, "%d / %d" % (nt, nb),
               va="center", ha="left", fontsize=10,
               color=FS.C["ink"], fontweight="bold")
    c.set_yticks(yy2)
    c.set_yticklabels([x[1] for x in keys])
    c.set_xlabel("failed seeds  (teacher-solvable / neither-solves)")
    maxf = max(len(cert[k]["lbx_failed_seeds"]) for k, _ in keys)
    c.set_xlim(0, max(6.0, maxf + 2.0))
    c.set_ylim(-1.05, 1.55)
    gp = cert["primary"]
    c.text(0, -0.78,
           "format = teacher-solvable / neither-solves · primary failed "
           "seeds %s, all max_hold %s (never entered the 0.90 band)"
           % (gp["lbx_failed_seeds"], gp["failed_seed_max_hold"]),
           ha="left", va="center", fontsize=8.4, color=FS.C["sub"])
    ge = cert["extension"]
    FS.headline(c, "C  Most remaining failures are a DEPLOYABILITY gap",
                "green = teacher already solves · red = neither solves · "
                "primary %d/%d, extension %d/%d teacher-solvable"
                % (len(gp["teacher_solves_those"]),
                   len(gp["lbx_failed_seeds"]),
                   len(ge["teacher_solves_those"]),
                   len(ge["lbx_failed_seeds"])))

    # ---------- D: four frozen clauses ------------------------------------
    order = ["E1", "E2", "E3", "E4"]
    yy3 = np.arange(4)[::-1]
    desc = {
        "E1": "Wilson lower on extension > 0.50",
        "E2": "LBX > OCVC  &  McNemar p < 0.05",
        "E3": "pooled Wilson lower > 0.6396",
        "E4": "pooled paired Δ > 0  &  CI lower > 0",
    }
    for y, k in zip(yy3, order):
        ok = cl[k]["passed"]
        co = FS.C["teal"] if ok else FS.C["red"]
        d.barh(y, 1.52, 0.56, color=co, alpha=0.16, zorder=2)
        val = cl[k].get("value", cl[k].get("mcnemar_p",
                                          cl[k].get("ci_lower")))
        # One single text block per row: separate value blocks used to
        # collide with the clause description in earlier versions.
        d.text(0.04, y, "%s   %s   =  %s" % (k, desc[k], val),
               va="center", ha="left", fontsize=9.2,
               color=FS.C["ink"])
        d.text(1.47, y, "PASS" if ok else "FAIL",
               va="center", ha="right", fontsize=10,
               color=co, fontweight="bold")
    d.set_yticks([])
    d.set_xlim(0, 1.55)
    d.set_ylim(-0.7, 3.7)
    d.set_xticks([])
    d.grid(False)
    FS.headline(d, "D  Four clauses frozen BEFORE any episode",
                "%d/4 pass  ·  %s  ·  primary Tier 1 unchanged"
                % (v["n_pass"], v["verdict"]))

    fig.tight_layout(rect=[0, 0.095, 1, 1], pad=1.15)
    col = FS.C["teal"] if v["all_four"] else FS.C["amber"]
    fig.text(0.5, 0.055,
             "%s  ·  pooled %d/60 = %.1f%%  ·  Wilson CI width %.3f → "
             "%.3f  (%.1f%% narrower)"
             % (v["verdict"], p["pooled_k"], p["pooled_rate"] * 100,
                p["primary_width"], p["pooled_width"],
                p["width_reduction_percent"]),
             ha="center", va="center", fontsize=12.2,
             color=col, fontweight="bold")
    fig.text(0.5, 0.022,
             "primary blind holdout 17/20 vs 7/20, p = 0.012939, 4/4 "
             "clauses, TIER 1 — IMMUTABLE  ·  spec frozen %s  ·  "
             "extension is a precision supplement, NOT a re-adjudication"
             % spec["created_at"][:19],
             ha="center", va="center", fontsize=9.0, color=FS.C["sub"])
    FS.save(fig, OUT)
    from PIL import Image
    print("wrote", OUT, Image.open(OUT).size, "px")


if __name__ == "__main__":
    main()
