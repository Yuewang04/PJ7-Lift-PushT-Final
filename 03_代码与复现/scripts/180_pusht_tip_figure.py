#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.32 TIP -- 300 DPI four-panel report figure + PPT large-type asset.

Panel plan:
  A  pre-registered paired blind comparison (OFF vs TIP)
  B  Stage-1 DEV grid: the +16 that did NOT replicate
  C  secondary endpoint: both pools get CLOSER but do not HOLD
  D  four frozen clauses + no cap + external literature coordinate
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
        ax.text(b.get_x() + b.get_width() / 2,
                max(float(v) * 0.46, 3.0),
                fmt % v, ha="center", va="center",
                fontsize=size, color="white", fontweight="bold", zorder=7)


def signed_labels(ax, bars, values, fmt="%+d", size=10.5):
    for b, v in zip(bars, values):
        x = b.get_x() + b.get_width() / 2
        if v >= 2:
            ax.text(x, float(v) * 0.45, fmt % v,
                    ha="center", va="center", fontsize=size,
                    color="white", fontweight="bold", zorder=7)
        elif v >= 0:
            ax.text(x, float(v) + 0.35, fmt % v,
                    ha="center", va="bottom", fontsize=size,
                    color=FS.C["ink"], fontweight="bold", zorder=7)
        else:
            ax.text(x, float(v) - 0.75, fmt % v,
                    ha="center", va="top", fontsize=size,
                    color=FS.C["ink"], fontweight="bold", zorder=7)


def headline(ax, main, sub):
    FS.headline(ax, main, sub)


def main():
    v = jload("v332_tip_verdict.json")
    s = jload("v332_dev_selection.json")
    B, P, S = v["blocks"], v["confirmatory_pooled"], v["secondary_endpoint"]
    E = v["offline_perception_evidence"]

    fig, axs = plt.subplots(2, 2, figsize=(15.6, 8.8))
    a, b, c, d = axs.ravel()
    w = 0.34

    # ---- A  pre-registered paired blind comparison -----------------------
    groups = ["BLIND-1\n40 seeds", "BLIND-2\n40 seeds", "pooled\n80 seeds"]
    off = [100 * B["B1_OFF"]["n_success"] / 40,
           100 * B["B2_OFF"]["n_success"] / 40,
           100 * P["off_rate"]]
    tip = [100 * B["B1_TIP"]["n_success"] / 40,
           100 * B["B2_TIP"]["n_success"] / 40,
           100 * P["tip_rate"]]
    e_off = [100 * B["B1_OFF"]["wilson95"][1] - off[0],
             100 * B["B2_OFF"]["wilson95"][1] - off[1],
             100 * P["off_wilson95"][1] - off[2]]
    e_tip = [100 * B["B1_TIP"]["wilson95"][1] - tip[0],
             100 * B["B2_TIP"]["wilson95"][1] - tip[1],
             100 * P["tip_wilson95"][1] - tip[2]]
    x = np.arange(3)
    r1 = a.bar(x - w / 2, off, w, color=FS.C["slate"], zorder=3,
               yerr=e_off, error_kw=dict(ecolor=FS.C["dark"],
                                         elinewidth=1.1, capsize=3))
    r2 = a.bar(x + w / 2, tip, w, color=FS.C["blue"], zorder=3,
               yerr=e_tip, error_kw=dict(ecolor=FS.C["blue2"],
                                         elinewidth=1.1, capsize=3))
    inside(a, r1, off, "%.0f%%")
    inside(a, r2, tip, "%.0f%%")
    a.set_xticks(x)
    a.set_xticklabels(groups)
    a.set_ylim(0, 108)
    a.set_ylabel("success rate  (%)   ·   Wilson 95% CI")
    a.legend([r1[0], r2[0]],
             ["OFF  (frozen 110)", "TIP  (mode = %s)" %
              v["selected_mode"]],
             loc="upper right", fontsize=8.8, ncol=1)
    headline(a, "A  Pre-registered paired blind test",
             "80 fresh paired seeds  ·  single arm frozen by Stage-1 DEV "
             "rule  ·  OFF uses the byte-frozen controller")
    FS.style_axes(a)

    # ---- B  Stage-1 DEV grid: the +16 that did not replicate -------------
    tb = s["dev_table"]
    labs = [t["arm"].replace("TIP_", "") + "\n" + t["mode"] for t in tb]
    d1 = [t["d1_delta"] for t in tb]
    d2 = [t["d2_delta"] for t in tb]
    xb = np.arange(len(tb))
    rb1 = b.bar(xb - w / 2, d1, w, color=FS.C["slate"], zorder=3)
    rb2 = b.bar(xb + w / 2, d2, w, color=FS.C["teal"], zorder=3)
    signed_labels(b, rb1, d1)
    signed_labels(b, rb2, d2)
    b.axhline(0, color=FS.C["dark"], lw=1.1, zorder=4)
    b.set_xticks(xb)
    b.set_xticklabels(labs)
    b.set_ylabel("DEV success delta vs OFF   (40 seeds per pool)")
    lo = min(d1 + d2 + [-3])
    hi = max(d1 + d2 + [3])
    b.set_ylim(lo - 3.4, hi + 3.4)
    b.legend([rb1[0], rb2[0]], ["DEV-1", "DEV-2"],
             loc="upper left", fontsize=9.0)
    headline(b, "B  Stage-1 DEV  ·  selected %s  (+%d)" %
             (v["selected_arm"], s["chosen"]["net"]),
             "3 eligible DEV arms  ·  blind nets %+d / %+d  ·  "
             "DEV never enters the primary estimate"
             % (P["per_block"]["B1"]["net"],
                P["per_block"]["B2"]["net"]))
    FS.style_axes(b)

    # ---- C  secondary endpoint: closer, but not held ---------------------
    groups2 = ["BLIND-1", "BLIND-2"]
    mo = [S["B1"]["off"], S["B2"]["off"]]
    mt = [S["B1"]["tip"], S["B2"]["tip"]]
    xc = np.arange(2)
    rc1 = c.bar(xc - w / 2, mo, w, color=FS.C["slate"], zorder=3)
    rc2 = c.bar(xc + w / 2, mt, w, color=FS.C["amber"], zorder=3)
    for bars, vals in ((rc1, mo), (rc2, mt)):
        for bar, val in zip(bars, vals):
            c.text(bar.get_x() + bar.get_width() / 2, 0.62,
                   "%.3f" % val, ha="center", va="center",
                   fontsize=10.0, color="white", fontweight="bold",
                   zorder=7)
    c.set_xticks(xc)
    c.set_xticklabels(groups2)
    c.set_ylim(0.55, 1.02)
    c.set_ylabel("mean per-episode max coverage")
    c.legend([rc1[0], rc2[0]], ["OFF", "TIP"],
             loc="upper right", fontsize=9.0)
    headline(c, "C  Closer is not the same as HOLDING",
             "angle error %.2f -> %.2f deg  ·  IoU %.3f  ·  "
             "0 fallbacks  ·  primary needs >=0.90 for 5 steps"
             % (E["moment_abs_err_deg"]["median"],
                E["template_abs_err_deg"]["median"],
                (B["B1_TIP"]["mean_fit_iou"] +
                 B["B2_TIP"]["mean_fit_iou"]) / 2))
    FS.style_axes(c)

    # ---- D  four frozen clauses + external coordinate --------------------
    cl = v["criteria"]
    names = ["C1 pooled +4", "C2 both pools", "C3 net + p<.05",
             "C4 CI lower > 0"]
    yy = np.arange(4)[::-1]
    for i, (k, nm) in enumerate(zip(["C1", "C2", "C3", "C4"], names)):
        ok = bool(cl[k]["pass"])
        col = FS.C["teal"] if ok else FS.C["red"]
        d.barh(yy[i], 1.0, 0.56, color=col, alpha=0.16, zorder=2)
        d.text(0.03, yy[i], nm, va="center", ha="left",
               fontsize=9.6, color=FS.C["ink"])
        d.text(0.97, yy[i], "PASS" if ok else "FAIL",
               va="center", ha="right", fontsize=10.2,
               color=col, fontweight="bold")
    d.set_yticks([])
    d.set_xticks([])
    d.set_xlim(0, 1)
    d.set_ylim(-0.7, 3.7)
    d.grid(False)
    cap_txt = ("  ·  TIER-3 HARD CAP ACTIVE" if v["hard_cap_active"]
               else "  ·  no cap (a non-degrading DEV arm existed)")
    headline(d, "D  Four frozen clauses  ·  %d/4%s" %
             (v["n_pass"], cap_txt),
             "external: LeRobot DP 63.8%% / 500 ep at a LOOSER judge  ·  "
             "our OFF %.1f%% on 80 fresh seeds"
             % (100 * P["off_rate"]))
    for side in ("left", "bottom", "top", "right"):
        d.spines[side].set_visible(False)

    fig.suptitle("v3.32 TIP  ·  template-IoU perception (a change of "
                 "representation, inspired by public PushT work)",
                 fontsize=15.0, fontweight="bold", color=FS.C["ink"],
                 x=0.012, ha="left", y=0.982)
    fig.tight_layout(rect=[0.012, 0.135, 0.99, 0.925], pad=1.1)
    boot = P["stratified_paired_bootstrap"]
    fig.text(0.5, 0.080,
             "OFF %d/80  ->  TIP %d/80   (%+.1f pp)   ·   "
             "gained %d / lost %d   ·   McNemar p = %.6f   ·   "
             "bootstrap 95%% CI [%+.4f, %+.4f]   ·   arm = %s"
             % (P["off_n_success"], P["tip_n_success"],
                100 * P["delta"], P["n_gained"], P["n_lost"],
                P["mcnemar_exact_p"], boot["ci95"][0], boot["ci95"][1],
                v["selected_arm"]),
             ha="center", va="center", fontsize=11.4,
             color=FS.C["blue"], fontweight="bold")
    fig.text(0.5, 0.038,
             "VERDICT  %s   ·   mode=off drift mismatch = %d   ·   "
             "primary 17/20 vs 7/20 and pooled 45/60 UNCHANGED"
             % (v["verdict"],
                v["implementation_drift_certificate"][
                    "success_bit_mismatch"]),
             ha="center", va="center", fontsize=11.8,
             color=FS.C["teal"] if v["verdict"].startswith("TIER-1")
             else FS.C["amber"], fontweight="bold")

    out = os.path.join(OUT_DIR, "fig_v3_v332_tip.png")
    FS.save(fig, out)
    print("wrote", out)
    return out


def ppt_asset(v, out):
    """Single-panel, large-type version for the deck."""
    B, P = v["blocks"], v["confirmatory_pooled"]
    fig, ax = plt.subplots(figsize=(13.2, 6.4))
    groups = ["BLIND-1  (40)", "BLIND-2  (40)", "POOLED  (80)"]
    off = [100 * B["B1_OFF"]["n_success"] / 40,
           100 * B["B2_OFF"]["n_success"] / 40,
           100 * P["off_rate"]]
    tip = [100 * B["B1_TIP"]["n_success"] / 40,
           100 * B["B2_TIP"]["n_success"] / 40,
           100 * P["tip_rate"]]
    x = np.arange(3)
    w = 0.36
    r1 = ax.bar(x - w / 2, off, w, color=FS.C["slate"], zorder=3)
    r2 = ax.bar(x + w / 2, tip, w, color=FS.C["blue"], zorder=3)
    inside(ax, r1, off, "%.0f%%", 17)
    inside(ax, r2, tip, "%.0f%%", 17)
    ax.set_xticks(x)
    ax.set_xticklabels(groups, fontsize=15)
    ax.set_ylim(0, 108)
    ax.set_ylabel("success rate (%)", fontsize=14)
    ax.tick_params(axis="y", labelsize=12)
    ax.legend([r1[0], r2[0]],
              ["OFF  frozen 110", "TIP  mode = %s" % v["selected_mode"]],
              loc="upper right", fontsize=13)
    ax.set_title("v3.32 TIP  ·  template-IoU perception, pre-registered "
                 "blind test", fontsize=19, color=FS.C["ink"],
                 fontweight="bold", pad=14, loc="left")
    FS.style_axes(ax)
    fig.tight_layout(rect=[0, 0.155, 1, 1], pad=1.0)
    boot = P["stratified_paired_bootstrap"]
    fig.text(0.5, 0.098,
             "OFF %d/80  ->  TIP %d/80   ·   McNemar p = %.6f   ·   "
             "bootstrap CI [%+.4f, %+.4f]"
             % (P["off_n_success"], P["tip_n_success"],
                P["mcnemar_exact_p"], boot["ci95"][0], boot["ci95"][1]),
             ha="center", va="center", fontsize=15,
             color=FS.C["blue"], fontweight="bold")
    fig.text(0.5, 0.043,
             "VERDICT  %s   ·   drift mismatch = %d   ·   "
             "primary Tier 1 unchanged"
             % (v["verdict"],
                v["implementation_drift_certificate"][
                    "success_bit_mismatch"]),
             ha="center", va="center", fontsize=14.5,
             color=FS.C["teal"] if v["verdict"].startswith("TIER-1")
             else FS.C["amber"], fontweight="bold")
    FS.save(fig, out)
    print("wrote", out)


if __name__ == "__main__":
    v = jload("v332_tip_verdict.json")
    main()
    ppt_asset(v, os.path.join(OUT_DIR, "ppt_tip.png"))
