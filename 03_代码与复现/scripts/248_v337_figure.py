#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""248 - v3.37 RPR 300 DPI four-panel figure + PPT large-type asset.

  A  the single pre-registered paired blind test (OFF vs RPR)
  B  the ZERO-EPISODE 60-seed failure topology that motivated a global-search
     mechanism, plus the Stage-1 DEV dose-response
  C  the falsifiable mechanism endpoint: what the 52 resets actually did
  D  frozen C1-C5, DEV hard cap and the honest verdict
"""
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figure_style as FS

HERE = os.path.dirname(os.path.abspath(__file__))
PDIR = (os.path.join(HERE, "06_pusht")
        if os.path.isdir(os.path.join(HERE, "06_pusht"))
        else "/personal/wy/13_PJ7_Lift_ACT/06_pusht")
OUT_DIR = (os.path.join(HERE, "05_report")
           if os.path.isdir(os.path.join(HERE, "05_report"))
           else "/personal/wy/13_PJ7_Lift_ACT/05_report")
FS.apply_rc()


def jload(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def inside(ax, bars, values, fmt="%d", size=10.5):
    for b, v in zip(bars, values):
        ax.text(b.get_x() + b.get_width() / 2, max(float(v) * 0.46, 2.0),
                fmt % v, ha="center", va="center", fontsize=size,
                color="white", fontweight="bold", zorder=7)


def text_panel(ax, lines, title, subtitle=""):
    ax.set_axis_off()
    FS.headline(ax, title, subtitle)
    y = 0.85
    for txt, color, size, bold in lines:
        ax.text(0.03, y, txt, transform=ax.transAxes, fontsize=size,
                color=color, va="top",
                fontweight="bold" if bold else "normal")
        y -= 0.079


def report_figure(v, sel, topo, out):
    B, P = v["blind"]["per_pool"], v["blind"]
    boot = P["stratified_paired_bootstrap"]
    M = v["mechanism_endpoint"]
    fig, axes = plt.subplots(2, 2, figsize=(16.3, 8.9))
    a, b, c, d = axes.ravel()
    w = 0.36

    # ---- A: primary paired blind ---------------------------------------
    groups = ["BLIND-1  (40)", "BLIND-2  (40)", "POOLED  (80)"]
    offv = [B["B1"]["off"], B["B2"]["off"], P["off"]]
    rprv = [B["B1"]["rpr"], B["B2"]["rpr"], P["rpr"]]
    x = np.arange(3)
    r1 = a.bar(x - w / 2, offv, w, color=FS.C["slate"], zorder=3)
    r2 = a.bar(x + w / 2, rprv, w, color=FS.C["blue"], zorder=3)
    inside(a, r1, offv)
    inside(a, r2, rprv)
    a.set_xticks(x)
    a.set_xticklabels(groups, fontsize=10.5)
    a.set_ylim(0, 92)
    a.set_ylabel("successful seeds", fontsize=10)
    a.tick_params(axis="y", labelsize=9)
    a.legend([r1[0], r2[0]], ["OFF  frozen 110", "RPR  mode = low"],
             loc="upper right", fontsize=9.5, framealpha=0.95)
    FS.headline(a, "A  ·  One pre-registered paired blind test",
                "OFF %d/80 -> RPR %d/80 (delta %+.4f)  ·  McNemar p = %.6f  ·  B1/B2 once"
                % (P["off"], P["rpr"], P["delta"],
                   P["mcnemar_exact_two_sided"]))
    FS.style_axes(a)

    # ---- B: motivation topology + DEV dose response ---------------------
    labels = ["both OK", "teacher\nonly", "student\nonly", "both\nfail"]
    cells = topo["cells"]
    vals = [cells["both_ok"], cells["teacher_only"],
            cells["student_only"], cells["both_fail"]]
    cols = [FS.C["teal"], FS.C["amber"], FS.C["slate"], FS.C["red"]]
    bx = np.arange(4)
    rb = b.bar(bx, vals, 0.58, color=cols, zorder=3)
    b.bar_label(rb, fmt="%d", padding=2, fontsize=10, fontweight="bold")
    b.set_xticks(bx)
    b.set_xticklabels(labels, fontsize=9)
    b.set_ylim(0, 48)
    b.set_ylabel("seeds (of 60)", fontsize=10)
    b.tick_params(axis="y", labelsize=9)
    FS.headline(b, "B  ·  Where the 15 pp gap actually is",
                "10/13 recoverable = global search; DEV net low -4 / mid -18 "
                "/ high -22 -> hard cap")
    FS.style_axes(b)

    # ---- C: falsifiable mechanism endpoint ------------------------------
    cls = M["gained_seed_classes"]
    keys = ["STUCK_BELOW_050", "MID_050_080", "NEAR_MISS_080_090",
            "REACHED_BUT_DWELL_BROKEN"]
    short = ["<0.50", "0.50-0.80", "0.80-0.90", "reached 0.90"]
    cv = [cls.get(k, 0) for k in keys]
    cx = np.arange(4)
    rc = c.bar(cx, cv, 0.58, color=FS.C["blue2"], zorder=3)
    c.bar_label(rc, fmt="%d", padding=2, fontsize=10, fontweight="bold")
    c.set_xticks(cx)
    c.set_xticklabels(short, fontsize=9)
    c.set_ylim(0, max(cv + [1]) * 1.35 + 1)
    c.set_ylabel("gained seeds by OFF max coverage", fontsize=9.5)
    c.tick_params(axis="y", labelsize=9)
    dg = M["hypothesis"]["mean_delta_max_coverage_on_gained"]
    dl = M["hypothesis"]["mean_delta_max_coverage_on_lost"]
    c5_flag = "C5 degraded" if not P["c5_pass"] else "C5 satisfied"
    FS.headline(c, "C  ·  What the %d committed resets actually did"
                % M["n_blind_resets"],
                "gained %d / lost %d (net %+d)  ·  delta max_cov %s / %s  ·  %s"
                % (P["gained"], P["lost"], P["net"],
                   "%+.4f" % dg if dg is not None else "n/a",
                   "%+.4f" % dl if dl is not None else "n/a", c5_flag))
    FS.style_axes(c)

    # ---- D: frozen clauses ----------------------------------------------
    short_rule = {
        "C1": "pooled gain >= +4 of 80 paired seeds",
        "C2": "no degradation in EITHER blind pool",
        "C3": "net >= +4 AND McNemar exact p < 0.05",
        "C4": "bootstrap 95% CI lower > 0",
        "C5": "official_success must NOT degrade in either pool",
    }
    lines = []
    for k in ("C1", "C2", "C3", "C4", "C5"):
        ok = P["clauses"][k]
        lines.append(("%s   %s   %s" % (k, "PASS" if ok else "FAIL",
                                        short_rule[k]),
                      FS.C["teal"] if ok else FS.C["red"], 9.4, ok))
    lines.append(("DEV hard cap ACTIVE (no non-degrading arm in Stage 1)",
                  FS.C["amber"], 9.4, True))
    lines.append(("Bootstrap CI95 [%+.4f, %+.4f], B=10000, seed=20261108"
                  % (boot["ci95"][0], boot["ci95"][1]),
                  FS.C["sub"], 9.0, False))
    lines.append(("Frozen ceiling TIER-2 (5/5); never replaces Tier 1",
                  FS.C["sub"], 9.0, False))
    text_panel(d, lines, "D  ·  Frozen clauses, caps and verdict",
               "All rules written BEFORE any v3.37 episode")
    d.plot([0.0, 1.0], [0.055, 0.055], color=FS.C["border"], lw=1.0,
           transform=d.transAxes, clip_on=False)
    d.text(0.01, 0.015, "VERDICT  %s" % v["verdict"],
           transform=d.transAxes, fontsize=11.4, fontweight="bold",
           color=FS.C["teal"] if v["verdict"].startswith("TIER-2")
           else FS.C["amber"], va="bottom")

    fig.text(0.5, 0.020,
             "OFF %d/80 -> RPR %d/80   ·   McNemar p = %.6f   ·   "
             "bootstrap CI [%+.4f, %+.4f]   ·   gained %d / lost %d"
             % (P["off"], P["rpr"], P["mcnemar_exact_two_sided"],
                boot["ci95"][0], boot["ci95"][1], P["gained"], P["lost"]),
             ha="center", va="bottom", fontsize=11.5,
             color=FS.C["blue"], fontweight="bold")
    fig.tight_layout(rect=[0, 0.045, 1, 1], pad=1.2)
    FS.save(fig, out)
    print("wrote", out)
    return out


def ppt_asset(v, out):
    B, P = v["blind"]["per_pool"], v["blind"]
    fig, ax = plt.subplots(figsize=(13.2, 6.4))
    groups = ["BLIND-1  (40)", "BLIND-2  (40)", "POOLED  (80)"]
    off = [100 * B["B1"]["off"] / 40, 100 * B["B2"]["off"] / 40,
           100 * P["off"] / 80]
    rpr = [100 * B["B1"]["rpr"] / 40, 100 * B["B2"]["rpr"] / 40,
           100 * P["rpr"] / 80]
    x = np.arange(3)
    w = 0.36
    r1 = ax.bar(x - w / 2, off, w, color=FS.C["slate"], zorder=3)
    r2 = ax.bar(x + w / 2, rpr, w, color=FS.C["blue"], zorder=3)
    inside(ax, r1, off, "%.0f%%", 17)
    inside(ax, r2, rpr, "%.0f%%", 17)
    ax.set_xticks(x)
    ax.set_xticklabels(groups, fontsize=15)
    ax.set_ylim(0, 108)
    ax.set_ylabel("success rate (%)", fontsize=14)
    ax.tick_params(axis="y", labelsize=12)
    ax.legend([r1[0], r2[0]],
              ["OFF  frozen 110", "RPR  mode = %s" % v["selected_mode"]],
              loc="upper right", fontsize=13)
    ax.set_title("v3.37 RPR  ·  committed physical contact-configuration "
                 "reset, pre-registered blind test",
                 fontsize=19, color=FS.C["ink"], fontweight="bold",
                 pad=14, loc="left")
    FS.style_axes(ax)
    fig.tight_layout(rect=[0, 0.155, 1, 1], pad=1.0)
    boot = P["stratified_paired_bootstrap"]
    fig.text(0.5, 0.098,
             "OFF %d/80 -> RPR %d/80   ·   McNemar p = %.6f   ·   "
             "bootstrap CI [%+.4f, %+.4f]"
             % (P["off"], P["rpr"], P["mcnemar_exact_two_sided"],
                boot["ci95"][0], boot["ci95"][1]),
             ha="center", va="center", fontsize=15,
             color=FS.C["blue"], fontweight="bold")
    fig.text(0.5, 0.043,
             "VERDICT  %s   ·   DEV hard cap ACTIVE   ·   52 real resets, "
             "not a placebo   ·   Tier 1 UNCHANGED"
             % v["verdict"],
             ha="center", va="center", fontsize=12.4,
             color=FS.C["amber"], fontweight="bold")
    FS.save(fig, out)
    print("wrote", out)


if __name__ == "__main__":
    v = jload("v337_rpr_verdict.json")
    sel = jload("v337_dev_selection.json")
    topo = jload("v337_failure_topology.json")
    report_figure(v, sel, topo,
                  os.path.join(OUT_DIR, "fig_v3_v337_rpr.png"))
    ppt_asset(v, os.path.join(OUT_DIR, "ppt_rpr.png"))
