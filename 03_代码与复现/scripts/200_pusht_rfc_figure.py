#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""200 - v3.34 RFC 300 DPI four-panel report figure + PPT large-type asset.

Panel plan:
  A  pre-registered paired blind comparison (OFF vs RFC)
  B  Stage-1 DEV dose-response and the single frozen choice
  C  ZERO-EPISODE fidelity diagnosis: rollout is OPTIMISTIC, not
     conservative (the causal correction to v3.33)
  D  four frozen clauses, hard caps, mandatory safety endpoint,
     mechanism activation and comparability warning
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


def inside_small(ax, bars, values, fmt="%.3f", size=9.5):
    """Bar labels for SMALL fractional values (gain ~0.0-0.2).  The shared
    inside() has a max(v*0.46, 2.0) floor designed for success counts;
    using it here would place text at y=2.0 far outside a 0-0.3 ylim and
    blow up the bbox_inches='tight' canvas."""
    for b, v in zip(bars, values):
        ax.text(b.get_x() + b.get_width() / 2, float(v) * 0.50,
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


def report_figure(v, sel, diag, out):
    B, P = v["arm_summaries"], v["primary"]
    boot = P["stratified_paired_bootstrap"]
    fig, axes = plt.subplots(2, 2, figsize=(16.3, 8.7))
    a, b, c, d = axes.ravel()
    w = 0.36

    # ---- A: primary paired blind comparison ---------------------------
    groups = ["BLIND-1  (40)", "BLIND-2  (40)", "POOLED  (80)"]
    off = [B["B1_OFF"]["n_success"], B["B2_OFF"]["n_success"],
           P["off_n_success"]]
    rfc = [B["B1_RFC"]["n_success"], B["B2_RFC"]["n_success"],
           P["rfc_n_success"]]
    x = np.arange(3)
    r1 = a.bar(x - w / 2, off, w, color=FS.C["slate"], zorder=3)
    r2 = a.bar(x + w / 2, rfc, w, color=FS.C["blue"], zorder=3)
    inside(a, r1, off, "%d", 11)
    inside(a, r2, rfc, "%d", 11)
    a.set_xticks(x)
    a.set_xticklabels(groups, fontsize=10.5)
    a.set_ylabel("project-judge successes", fontsize=10.5)
    a.set_ylim(0, 70)
    a.legend([r1[0], r2[0]],
             ["OFF  frozen 110", "RFC  mode = %s" % v["selected_mode"]],
             loc="upper right", fontsize=10)
    headline(a, "A  Pre-registered paired blind test",
             "80 brand-new seeds, one single test, judge unchanged "
             "(reward >= 0.90 HELD 5 steps)")
    FS.style_axes(a)

    # ---- B: DEV dose-response ----------------------------------------
    arms = [t["arm"].replace("RFC_", "") for t in sel["arms"]]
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
    b.set_ylim(min(nets + [0]) - 4, max(nets + [0]) + 5)
    headline(b, "B  Stage-1 dose-response and frozen choice",
             "selected %s   ·   no non-degrading arm = %s"
             % (sel["chosen_arm"], sel["no_nondegrading_arm"]))
    FS.style_axes(b)

    # ---- C: zero-episode fidelity diagnosis (the causal correction) ----
    bins = [q for q in diag["by_start_complete"] if q["n"] > 0]
    labels = ["%.2f-%.2f\nn=%d" % (q["start_lo"], q["start_hi"], q["n"])
              for q in bins]
    pred = [q["mean_pred_gain"] for q in bins]
    real = [q["mean_real_gain"] for q in bins]
    xc = np.arange(len(bins))
    r1 = c.bar(xc - w / 2, pred, w, color=FS.C["slate"], zorder=3)
    r2 = c.bar(xc + w / 2, real, w, color=FS.C["amber"], zorder=3)
    inside_small(c, r1, pred, "%.3f", 9.5)
    inside_small(c, r2, real, "%.3f", 9.5)
    c.set_xticks(xc)
    c.set_xticklabels(labels, fontsize=9.5)
    c.set_ylabel("mean chunk reward gain", fontsize=10.5)
    c.set_ylim(0, max(pred + real) * 1.45)
    c.legend([r1[0], r2[0]], ["rollout predicted", "actually realised"],
             loc="upper right", fontsize=9.5)
    ct = diag["v333_claim_test"]
    headline(c, "C  Rollout is OPTIMISTIC, not conservative",
             "%d chunks · pred %.4f vs real %.4f · %.1f%% over · "
             "v3.33 claim FALSIFIED"
             % (diag["segment_totals"]["n_complete"],
                ct["mean_pred_gain"], ct["mean_real_gain"],
                100.0 * float(ct["relative_over_prediction"])))
    FS.style_axes(c)

    # ---- D: clauses, caps, safety endpoint, activation ----------------
    d.axis("off")
    d.text(0.01, 0.97, "D  Frozen clauses, guardrails and mechanism read-out",
           transform=d.transAxes, fontsize=13, fontweight="bold",
           color=FS.C["ink"], va="top")
    y = 0.87
    for key in ("C1", "C2", "C3", "C4"):
        item = v["clauses"][key]
        ok = item["pass"]
        d.text(0.03, y, key, transform=d.transAxes, fontsize=11.5,
               fontweight="bold", color=FS.C["ink"], va="top")
        d.text(0.13, y, "PASS" if ok else "FAIL", transform=d.transAxes,
               fontsize=11.5, fontweight="bold",
               color=FS.C["teal"] if ok else FS.C["red"], va="top")
        d.text(0.25, y, item["rule"], transform=d.transAxes, fontsize=9.6,
               color=FS.C["ink"], va="top")
        y -= 0.098
    S = v["safety_endpoint"]
    d.text(0.03, y,
           "DEV hard cap: %s   |   metric artefact cap: %s"
           % (v["dev_hard_cap"], v["metric_artifact_cap_active"]),
           transform=d.transAxes, fontsize=10.6, fontweight="bold",
           color=FS.C["amber"], va="top")
    y -= 0.088
    d.text(0.03, y,
           "official_success (mandatory safety endpoint): OFF %d -> RFC %d"
           "   |   degraded pools: %s"
           % (S["pooled_off"], S["pooled_rfc"], S["degraded_pools"]),
           transform=d.transAxes, fontsize=10.2,
           color=FS.C["ink"], va="top")
    y -= 0.083
    me = v["mechanism_evidence"]
    d.text(0.03, y,
           "RFC activation: %d / %d online rho updates (B1 / B2), "
           "mean rho %.3f / %.3f  -  NOT a placebo"
           % (me["blind"]["B1"]["n_updates_total"],
              me["blind"]["B2"]["n_updates_total"],
              me["blind"]["B1"]["mean_final_rho"],
              me["blind"]["B2"]["mean_final_rho"]),
           transform=d.transAxes, fontsize=10.2,
           color=FS.C["ink"], va="top")
    y -= 0.083
    d.text(0.03, y,
           "Terminal boundary NOT determinable on the calibration pool "
           "(0 real terminations); no >=0.90 start chunk observed",
           transform=d.transAxes, fontsize=9.8,
           color=FS.C["sub"], va="top")
    y -= 0.080
    d.text(0.03, y,
           "Published PushT numbers (LeRobot DP 63.8%) use a "
           "max-overlap judge with NO 5-step hold - not comparable",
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
             "OFF %d/80  ->  RFC %d/80   ·   McNemar p = %.6f   ·   "
             "bootstrap CI [%+.4f, %+.4f]   ·   gained %d / lost %d"
             % (P["off_n_success"], P["rfc_n_success"],
                P["mcnemar_exact_p"], boot["ci95"][0], boot["ci95"][1],
                P["n_gained"], P["n_lost"]),
             ha="center", va="bottom", fontsize=11.5,
             color=FS.C["blue"], fontweight="bold")
    fig.tight_layout(rect=[0, 0.045, 1, 1], pad=1.2)
    FS.save(fig, out)
    print("wrote", out)
    return out


def ppt_asset(v, out):
    B, P = v["arm_summaries"], v["primary"]
    fig, ax = plt.subplots(figsize=(13.2, 6.4))
    groups = ["BLIND-1  (40)", "BLIND-2  (40)", "POOLED  (80)"]
    off = [100 * B["B1_OFF"]["n_success"] / 40,
           100 * B["B2_OFF"]["n_success"] / 40,
           100 * P["off_rate"]]
    rfc = [100 * B["B1_RFC"]["n_success"] / 40,
           100 * B["B2_RFC"]["n_success"] / 40,
           100 * P["rfc_rate"]]
    x = np.arange(3)
    w = 0.36
    r1 = ax.bar(x - w / 2, off, w, color=FS.C["slate"], zorder=3)
    r2 = ax.bar(x + w / 2, rfc, w, color=FS.C["blue"], zorder=3)
    inside(ax, r1, off, "%.0f%%", 17)
    inside(ax, r2, rfc, "%.0f%%", 17)
    ax.set_xticks(x)
    ax.set_xticklabels(groups, fontsize=15)
    ax.set_ylim(0, 108)
    ax.set_ylabel("success rate (%)", fontsize=14)
    ax.tick_params(axis="y", labelsize=12)
    ax.legend([r1[0], r2[0]],
              ["OFF  frozen 110", "RFC  mode = %s" % v["selected_mode"]],
              loc="upper right", fontsize=13)
    ax.set_title("v3.34 RFC  ·  online rollout-fidelity calibration, "
                 "pre-registered blind test", fontsize=19,
                 color=FS.C["ink"], fontweight="bold", pad=14, loc="left")
    FS.style_axes(ax)
    fig.tight_layout(rect=[0, 0.155, 1, 1], pad=1.0)
    boot = P["stratified_paired_bootstrap"]
    fig.text(0.5, 0.098,
             "OFF %d/80  ->  RFC %d/80   ·   McNemar p = %.6f   ·   "
             "bootstrap CI [%+.4f, %+.4f]"
             % (P["off_n_success"], P["rfc_n_success"],
                P["mcnemar_exact_p"], boot["ci95"][0], boot["ci95"][1]),
             ha="center", va="center", fontsize=15,
             color=FS.C["blue"], fontweight="bold")
    fig.text(0.5, 0.043,
             "VERDICT  %s   ·   v3.33 causality corrected by direct "
             "measurement   ·   primary Tier 1 unchanged" % v["verdict"],
             ha="center", va="center", fontsize=14.0,
             color=FS.C["teal"] if v["verdict"].startswith("TIER-1")
             else FS.C["amber"], fontweight="bold")
    FS.save(fig, out)
    print("wrote", out)


if __name__ == "__main__":
    v = jload("v334_rfc_verdict.json")
    sel = jload("v334_dev_selection.json")
    diag = jload("v334_rfc_diagnosis.json")
    report_figure(v, sel, diag,
                  os.path.join(OUT_DIR, "fig_v3_v334_rfc.png"))
    ppt_asset(v, os.path.join(OUT_DIR, "ppt_rfc.png"))
