#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""210 - v3.35 ASR 300 DPI four-panel report figure + PPT large-type asset.

Panel plan:
  A  pre-registered paired blind comparison (OFF vs ASR)
  B  Stage-1 DEV dose-response and the single frozen choice
  C  ZERO-EPISODE failure-dominance attribution (the scope correction to
     v3.32-v3.34): the loss is a reachability GAP, not a boundary problem
  D  four frozen clauses, hard caps, safety endpoint, mechanism
     activation, comparability warning and the verdict
"""
import json, os, sys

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


def count_labels(ax, bars, values, size=11):
    for b, v in zip(bars, values):
        x = b.get_x() + b.get_width() / 2
        if v >= 3:
            ax.text(x, float(v) * 0.48, "%d" % v, ha="center",
                    va="center", fontsize=size, color="white",
                    fontweight="bold", zorder=7)
        else:
            ax.text(x, float(v) + 0.6, "%d" % v, ha="center",
                    va="bottom", fontsize=size, color=FS.C["ink"],
                    fontweight="bold", zorder=7)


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


def report_figure(v, sel, attr, out):
    B, P = v["arm_summaries"], v["primary"]
    boot = P["stratified_paired_bootstrap"]
    off = attr["frozen_OFF_110_pooled"]
    fig, axes = plt.subplots(2, 2, figsize=(16.3, 8.7))
    a, b, c, d = axes.ravel()
    w = 0.36

    # ---- A: primary paired blind comparison ---------------------------
    groups = ["BLIND-1  (40)", "BLIND-2  (40)", "POOLED  (80)"]
    offv = [B["B1_OFF"]["n_success"], B["B2_OFF"]["n_success"],
            P["off_n_success"]]
    asrv = [B["B1_ASR"]["n_success"], B["B2_ASR"]["n_success"],
            P["asr_n_success"]]
    x = np.arange(3)
    r1 = a.bar(x - w / 2, offv, w, color=FS.C["slate"], zorder=3)
    r2 = a.bar(x + w / 2, asrv, w, color=FS.C["blue"], zorder=3)
    inside(a, r1, offv, "%d", 11)
    inside(a, r2, asrv, "%d", 11)
    a.set_xticks(x)
    a.set_xticklabels(groups, fontsize=10.5)
    a.set_ylabel("project-judge successes", fontsize=10.5)
    a.set_ylim(0, 70)
    a.legend([r1[0], r2[0]],
             ["OFF  frozen 110", "ASR  mode = %s" % v["selected_mode"]],
             loc="upper right", fontsize=10)
    headline(a, "A  Pre-registered paired blind test",
             "80 brand-new seeds, one single test, judge unchanged "
             "(reward >= 0.90 HELD 5 steps)")
    FS.style_axes(a)

    # ---- B: DEV dose-response ----------------------------------------
    arms = [t["arm"].replace("ASR_", "") for t in sel["arms"]]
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

    # ---- C: ZERO-EPISODE failure dominance (the scope correction) -----
    cats = ["never reached\n0.90", "reached 0.90\nbut failed",
            "near miss\n[0.85, 0.90)"]
    vals = [off["failure_never_reached_090"],
            off["failure_reached_090_but_failed"],
            off["failure_in_nearmiss_085_090"]]
    xc = np.arange(3)
    rc = c.bar(xc, vals, 0.54,
               color=[FS.C["red"], FS.C["amber"], FS.C["blue3"]],
               zorder=3)
    count_labels(c, rc, vals, 12)
    c.set_xticks(xc)
    c.set_xticklabels(cats, fontsize=9.6)
    c.set_ylabel("frozen OFF blind failures (n = %d)" % off["n_failure"],
                 fontsize=10.5)
    c.set_ylim(0, max(vals + [1]) * 1.55)
    c.text(0.02, 0.93,
           "random CEM polish wins %.1f%% of plans"
           % (100.0 * off["polish_win_rate_all"]),
           transform=c.transAxes, fontsize=9.8, color=FS.C["ink"],
           va="top")
    c.text(0.02, 0.84,
           "late-40-step max reward %.4f (regression %.4f)"
           % (off["failure_mean_max_reward_last40"],
              off["failure_mean_late_regression"]),
           transform=c.transAxes, fontsize=9.8, color=FS.C["sub"],
           va="top")
    headline(c, "C  A reachability GAP, not a boundary problem",
             "zero-episode attribution on 4 FROZEN blind JSONs  ·  "
             "v3.32-v3.34 addressed only the 2/21 slice")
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
        y -= 0.090
    S = v["safety_endpoint"]
    d.text(0.03, y,
           "DEV hard cap: %s   |   metric artefact cap: %s"
           % (v["dev_hard_cap"], v["metric_artifact_cap_active"]),
           transform=d.transAxes, fontsize=10.6, fontweight="bold",
           color=FS.C["amber"], va="top")
    y -= 0.082
    d.text(0.03, y,
           "official_success (mandatory safety endpoint): OFF %d -> ASR %d"
           "   |   degraded pools: %s"
           % (S["pooled_off"], S["pooled_asr"], S["degraded_pools"]),
           transform=d.transAxes, fontsize=10.2,
           color=FS.C["red"] if v["metric_artifact_cap_active"]
           else FS.C["ink"], va="top")
    y -= 0.078
    if v["metric_artifact_cap_active"]:
        d.text(0.03, y,
               "METRIC ARTEFACT CAP: +%d on project judge, "
               "official_success %d -> %d (BOTH pools) - NOT capability gain, "
               "no Tier rises"
               % (P["asr_n_success"] - P["off_n_success"],
                  S["pooled_off"], S["pooled_asr"]),
               transform=d.transAxes, fontsize=9.8, fontweight="bold",
               color=FS.C["red"], va="top")
        y -= 0.078
    me = v["mechanism_evidence"]
    d.text(0.03, y,
           "ASR activation: %d / %d extra candidates scored (B1 / B2); "
           "%d / %d selected  -  NOT a placebo"
           % (me["blind"]["B1"]["n_extra_scored_total"],
              me["blind"]["B2"]["n_extra_scored_total"],
              me["blind"]["B1"]["n_wins_total"],
              me["blind"]["B2"]["n_wins_total"]),
           transform=d.transAxes, fontsize=10.0,
           color=FS.C["ink"], va="top")
    y -= 0.078
    d.text(0.03, y,
           "SCOPE correction only: v3.32-v3.34 numbers, clauses, "
           "Tiers and files are UNCHANGED",
           transform=d.transAxes, fontsize=9.8,
           color=FS.C["sub"], va="top")
    y -= 0.076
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
             "OFF %d/80  ->  ASR %d/80   ·   McNemar p = %.6f   ·   "
             "bootstrap CI [%+.4f, %+.4f]   ·   gained %d / lost %d"
             % (P["off_n_success"], P["asr_n_success"],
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
    asr = [100 * B["B1_ASR"]["n_success"] / 40,
           100 * B["B2_ASR"]["n_success"] / 40,
           100 * P["asr_rate"]]
    x = np.arange(3)
    w = 0.36
    r1 = ax.bar(x - w / 2, off, w, color=FS.C["slate"], zorder=3)
    r2 = ax.bar(x + w / 2, asr, w, color=FS.C["blue"], zorder=3)
    inside(ax, r1, off, "%.0f%%", 17)
    inside(ax, r2, asr, "%.0f%%", 17)
    ax.set_xticks(x)
    ax.set_xticklabels(groups, fontsize=15)
    ax.set_ylim(0, 108)
    ax.set_ylabel("success rate (%)", fontsize=14)
    ax.tick_params(axis="y", labelsize=12)
    ax.legend([r1[0], r2[0]],
              ["OFF  frozen 110", "ASR  mode = %s" % v["selected_mode"]],
              loc="upper right", fontsize=13)
    ax.set_title("v3.35 ASR  ·  candidate action-library scale repertoire, "
                 "pre-registered blind test", fontsize=19,
                 color=FS.C["ink"], fontweight="bold", pad=14, loc="left")
    FS.style_axes(ax)
    fig.tight_layout(rect=[0, 0.155, 1, 1], pad=1.0)
    boot = P["stratified_paired_bootstrap"]
    fig.text(0.5, 0.098,
             "OFF %d/80  ->  ASR %d/80   ·   McNemar p = %.6f   ·   "
             "bootstrap CI [%+.4f, %+.4f]"
             % (P["off_n_success"], P["asr_n_success"],
                P["mcnemar_exact_p"], boot["ci95"][0], boot["ci95"][1]),
             ha="center", va="center", fontsize=15,
             color=FS.C["blue"], fontweight="bold")
    cap_suffix = ("   ·   METRIC ARTEFACT: official_success fell %d -> %d, "
                  "NOT a capability gain"
                  % (v["safety_endpoint"]["pooled_off"],
                     v["safety_endpoint"]["pooled_asr"])
                  if v["metric_artifact_cap_active"] else
                  "   ·   zero-episode attribution retargets the research")
    fig.text(0.5, 0.043,
             "VERDICT  %s%s   ·   primary Tier 1 (17/20 vs 7/20) UNCHANGED"
             % (v["verdict"], cap_suffix),
             ha="center", va="center", fontsize=12.6,
             color=FS.C["teal"] if v["verdict"].startswith("TIER-1")
             else FS.C["red"] if v["metric_artifact_cap_active"]
             else FS.C["amber"], fontweight="bold")
    FS.save(fig, out)
    print("wrote", out)


if __name__ == "__main__":
    v = jload("v335_asr_verdict.json")
    sel = jload("v335_dev_selection.json")
    attr = jload("v335_failure_attribution.json")
    report_figure(v, sel, attr,
                  os.path.join(OUT_DIR, "fig_v3_v335_asr.png"))
    ppt_asset(v, os.path.join(OUT_DIR, "ppt_asr.png"))
