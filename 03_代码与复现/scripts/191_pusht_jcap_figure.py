#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""191 - v3.33 JCAP 300 DPI four-panel report figure + PPT large-type asset.

Panel plan:
  A  pre-registered paired blind comparison (OFF vs JCAP)
  B  Stage-1 DEV dose-response: net by arm and the single frozen choice
  C  MANDATORY official_success safety endpoint (the honesty panel)
  D  four frozen clauses + hard caps + mechanism activation + judge conflict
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


def signed_labels(ax, bars, values, fmt="%+d", size=10.5):
    for b, v in zip(bars, values):
        x = b.get_x() + b.get_width() / 2
        if v >= 2:
            ax.text(x, float(v) * 0.45, fmt % v, ha="center",
                    va="center", fontsize=size, color="white",
                    fontweight="bold", zorder=7)
        elif v >= 0:
            ax.text(x, float(v) + 0.35, fmt % v, ha="center",
                    va="bottom", fontsize=size, color=FS.C["ink"],
                    fontweight="bold", zorder=7)
        else:
            ax.text(x, float(v) - 0.75, fmt % v, ha="center",
                    va="top", fontsize=size, color=FS.C["ink"],
                    fontweight="bold", zorder=7)


def headline(ax, main, sub):
    FS.headline(ax, main, sub)


def report_figure(v, sel, out):
    B, P = v["blocks"], v["confirmatory_pooled"]
    boot = P["stratified_paired_bootstrap"]
    fig, axes = plt.subplots(2, 2, figsize=(16.3, 8.7))
    a, b, c, d = axes.ravel()

    # ---- A: primary paired blind comparison ---------------------------
    groups = ["BLIND-1  (40)", "BLIND-2  (40)", "POOLED  (80)"]
    off = [B["B1_OFF"]["n_success"], B["B2_OFF"]["n_success"],
           P["off_n_success"]]
    jc = [B["B1_JCAP"]["n_success"], B["B2_JCAP"]["n_success"],
          P["jcap_n_success"]]
    x = np.arange(3)
    w = 0.36
    r1 = a.bar(x - w / 2, off, w, color=FS.C["slate"], zorder=3)
    r2 = a.bar(x + w / 2, jc, w, color=FS.C["blue"], zorder=3)
    inside(a, r1, off, "%d", 11)
    inside(a, r2, jc, "%d", 11)
    a.set_xticks(x)
    a.set_xticklabels(groups, fontsize=10.5)
    a.set_ylabel("project-judge successes", fontsize=10.5)
    a.set_ylim(0, 70)
    a.legend([r1[0], r2[0]],
             ["OFF  frozen 110", "JCAP  mode = %s" % v["selected_mode"]],
             loc="upper right", fontsize=10)
    headline(a, "A  Pre-registered paired blind test",
             "80 brand-new seeds, one single test, judge unchanged "
             "(reward >= 0.90 HELD 5 steps)")
    FS.style_axes(a)

    # ---- B: DEV dose-response ----------------------------------------
    arms = [t["arm"].replace("JCAP_", "") for t in sel["arms"]]
    nets = [t["net"] for t in sel["arms"]]
    xb = np.arange(len(arms))
    rb = b.bar(xb, nets, 0.56,
               color=[FS.C["blue"] if t["arm"] == sel["chosen_arm"]
                      else FS.C["blue3"] for t in sel["arms"]],
               zorder=3)
    b.axhline(0, color=FS.C["dark"], lw=1.1, zorder=4)
    signed_labels(b, rb, nets, "%+d", 11)
    b.set_xticks(xb)
    b.set_xticklabels(arms, fontsize=10.5)
    b.set_ylabel("DEV net successes vs OFF (D1 + D2)", fontsize=10.5)
    lo = min(nets + [0]) - 4
    hi = max(nets + [0]) + 5
    b.set_ylim(lo, hi)
    headline(b, "B  Stage-1 dose-response and frozen choice",
             "selected %s   ·   no non-degrading arm = %s"
             % (sel["chosen_arm"], sel["no_nondegrading_arm"]))
    FS.style_axes(b)

    # ---- C: MANDATORY official_success safety endpoint -----------------
    S = v["safety_endpoint"]["per_pool"]
    xc = np.arange(2)
    off_o = [S["B1"]["off"], S["B2"]["off"]]
    jc_o = [S["B1"]["jcap"], S["B2"]["jcap"]]
    r1 = c.bar(xc - w / 2, off_o, w, color=FS.C["slate"], zorder=3)
    r2 = c.bar(xc + w / 2, jc_o, w, color=FS.C["amber"], zorder=3)
    inside(c, r1, off_o, "%d", 11)
    inside(c, r2, jc_o, "%d", 11)
    c.set_xticks(xc)
    c.set_xticklabels(["BLIND-1", "BLIND-2"], fontsize=10.5)
    c.set_ylabel("environment official successes", fontsize=10.5)
    c.set_ylim(0, max(off_o + jc_o + [4]) * 1.40)
    c.legend([r1[0], r2[0]], ["OFF", "JCAP"],
             loc="upper right", fontsize=10)
    headline(c, "C  Environment's own success must not be traded away",
             "avoiding the 0.95 termination line can raise OUR judge while "
             "lowering THEIRS - a metric artefact, not capability")
    FS.style_axes(c)

    # ---- D: clauses, caps and mechanism evidence ----------------------
    d.axis("off")
    d.text(0.01, 0.97, "D  Four frozen clauses, caps and mechanism read-out",
           transform=d.transAxes, fontsize=13, fontweight="bold",
           color=FS.C["ink"], va="top")
    y = 0.87
    for key in ("C1", "C2", "C3", "C4"):
        item = v["criteria"][key]
        ok = item["pass"]
        d.text(0.03, y, key, transform=d.transAxes, fontsize=11.5,
               fontweight="bold", color=FS.C["ink"], va="top")
        d.text(0.13, y, "PASS" if ok else "FAIL", transform=d.transAxes,
               fontsize=11.5, fontweight="bold",
               color=FS.C["teal"] if ok else FS.C["red"], va="top")
        d.text(0.25, y, item["rule"], transform=d.transAxes, fontsize=9.6,
               color=FS.C["ink"], va="top")
        y -= 0.098
    tot = v["mechanism_evidence"]["pooled_jcap_counters"]
    cap_txt = ("DEV hard cap: %s   |   metric artefact cap: %s"
               % (v["hard_cap_active"],
                  v["safety_endpoint"]["metric_artifact_cap_active"]))
    d.text(0.03, y, cap_txt, transform=d.transAxes, fontsize=10.6,
           fontweight="bold", color=FS.C["amber"], va="top")
    y -= 0.09
    d.text(0.03, y,
           "JCAP activation: %d triggered / %d projected / %d infeasible "
           "/ %d substituted steps"
           % (tot["triggered"], tot["projected"], tot["infeasible"],
              tot["substituted_steps"]),
           transform=d.transAxes, fontsize=10.2,
           color=FS.C["ink"], va="top")
    y -= 0.085
    d.text(0.03, y,
           "Frozen-curve diagnosis: %d official-success/our-failure "
           "conflicts in %d episodes"
           % (v["judge_pathology"]["n_official_true_success_false"],
              v["judge_pathology"]["n_frozen_episodes_examined"]),
           transform=d.transAxes, fontsize=10.2,
           color=FS.C["ink"], va="top")
    y -= 0.085
    d.text(0.03, y,
           "Published numbers are NOT comparable to LeRobot DP 63.8%% "
           "(max coverage >= 0.95, no 5-step hold)",
           transform=d.transAxes, fontsize=9.8,
           color=FS.C["sub"], va="top")
    d.plot([0.0, 1.0], [0.055, 0.055],
           color=FS.C["border"], lw=1.0,
           transform=d.transAxes, clip_on=False)
    d.text(0.01, 0.015,
           "VERDICT  %s    |    primary Tier 1 (17/20 vs 7/20) UNCHANGED"
           % v["verdict"],
           transform=d.transAxes, fontsize=11.4, fontweight="bold",
           color=FS.C["teal"] if v["verdict"].startswith("TIER-1")
           else FS.C["amber"], va="bottom")

    fig.text(0.5, 0.020,
             "OFF %d/80  ->  JCAP %d/80   ·   McNemar p = %.6f   ·   "
             "bootstrap CI [%+.4f, %+.4f]   ·   gained %d / lost %d"
             % (P["off_n_success"], P["jcap_n_success"],
                P["mcnemar_exact_p"], boot["ci95"][0], boot["ci95"][1],
                P["n_gained"], P["n_lost"]),
             ha="center", va="bottom", fontsize=11.5,
             color=FS.C["blue"], fontweight="bold")
    fig.tight_layout(rect=[0, 0.045, 1, 1], pad=1.2)
    FS.save(fig, out)
    print("wrote", out)
    return out


def ppt_asset(v, out):
    B, P = v["blocks"], v["confirmatory_pooled"]
    fig, ax = plt.subplots(figsize=(13.2, 6.4))
    groups = ["BLIND-1  (40)", "BLIND-2  (40)", "POOLED  (80)"]
    off = [100 * B["B1_OFF"]["n_success"] / 40,
           100 * B["B2_OFF"]["n_success"] / 40,
           100 * P["off_rate"]]
    jc = [100 * B["B1_JCAP"]["n_success"] / 40,
          100 * B["B2_JCAP"]["n_success"] / 40,
          100 * P["jcap_rate"]]
    x = np.arange(3)
    w = 0.36
    r1 = ax.bar(x - w / 2, off, w, color=FS.C["slate"], zorder=3)
    r2 = ax.bar(x + w / 2, jc, w, color=FS.C["blue"], zorder=3)
    inside(ax, r1, off, "%.0f%%", 17)
    inside(ax, r2, jc, "%.0f%%", 17)
    ax.set_xticks(x)
    ax.set_xticklabels(groups, fontsize=15)
    ax.set_ylim(0, 108)
    ax.set_ylabel("success rate (%)", fontsize=14)
    ax.tick_params(axis="y", labelsize=12)
    ax.legend([r1[0], r2[0]],
              ["OFF  frozen 110", "JCAP  mode = %s" % v["selected_mode"]],
              loc="upper right", fontsize=13)
    ax.set_title("v3.33 JCAP  ·  judge-compiled action projection, "
                 "pre-registered blind test", fontsize=19,
                 color=FS.C["ink"], fontweight="bold", pad=14, loc="left")
    FS.style_axes(ax)
    fig.tight_layout(rect=[0, 0.155, 1, 1], pad=1.0)
    boot = P["stratified_paired_bootstrap"]
    fig.text(0.5, 0.098,
             "OFF %d/80  ->  JCAP %d/80   ·   McNemar p = %.6f   ·   "
             "bootstrap CI [%+.4f, %+.4f]"
             % (P["off_n_success"], P["jcap_n_success"],
                P["mcnemar_exact_p"], boot["ci95"][0], boot["ci95"][1]),
             ha="center", va="center", fontsize=15,
             color=FS.C["blue"], fontweight="bold")
    fig.text(0.5, 0.043,
             "VERDICT  %s   ·   official-success guardrail ON   ·   "
             "primary Tier 1 unchanged" % v["verdict"],
             ha="center", va="center", fontsize=14.5,
             color=FS.C["teal"] if v["verdict"].startswith("TIER-1")
             else FS.C["amber"], fontweight="bold")
    FS.save(fig, out)
    print("wrote", out)


if __name__ == "__main__":
    v = jload("v333_jcap_verdict.json")
    sel = jload("v333_dev_selection.json")
    report_figure(v, sel, os.path.join(OUT_DIR, "fig_v3_v333_jcap.png"))
    ppt_asset(v, os.path.join(OUT_DIR, "ppt_jcap.png"))
