#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""221 - v3.36 PAM 300 DPI four-panel report figure + PPT large-type asset.

  A  pre-registered paired blind comparison (OFF vs PAM)
  B  Stage-1 DEV dose-response and the single frozen arm choice
  C  dual-judge decomposition: v3.35 (frozen) vs v3.36 (new), plus the
     mandatory official_success endpoint per pool
  D  five frozen clauses C1-C5, caps, activation and the verdict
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
    """Only for 0..80 COUNT bars; never reuse for small deltas."""
    for b, v in zip(bars, values):
        ax.text(b.get_x() + b.get_width() / 2, max(float(v) * 0.46, 2.0),
                fmt % v, ha="center", va="center", fontsize=size,
                color="white", fontweight="bold", zorder=7)


def signed_labels(ax, bars, values, fmt="%+d", size=10.5):
    for b, v in zip(bars, values):
        x = b.get_x() + b.get_width() / 2
        if v >= 2:
            ax.text(x, float(v) * 0.45, fmt % v, ha="center", va="center",
                    fontsize=size, color="white", fontweight="bold",
                    zorder=7)
        elif v >= 0:
            ax.text(x, float(v) + 0.35, fmt % v, ha="center", va="bottom",
                    fontsize=size, color=FS.C["ink"], fontweight="bold",
                    zorder=7)
        else:
            ax.text(x, float(v) - 0.75, fmt % v, ha="center", va="top",
                    fontsize=size, color=FS.C["ink"], fontweight="bold",
                    zorder=7)


def text_panel(ax, lines, title, subtitle=""):
    ax.set_axis_off()
    FS.headline(ax, title, subtitle)
    y = 0.86
    for txt, color, size, bold in lines:
        ax.text(0.03, y, txt, transform=ax.transAxes, fontsize=size,
                color=color, va="top", fontweight="bold" if bold else "normal")
        y -= 0.083


def report_figure(v, sel, diag, out):
    B, P = v["arm_summaries"], v["primary"]
    boot = P["stratified_paired_bootstrap"]
    dec, S = v["dual_judge_decomposition"], v["safety_endpoint"]
    fig, axes = plt.subplots(2, 2, figsize=(16.3, 8.7))
    a, b, c, d = axes.ravel()
    w = 0.36

    # ---- A: primary paired blind comparison ---------------------------
    groups = ["BLIND-1  (40)", "BLIND-2  (40)", "POOLED  (80)"]
    offv = [B["B1_OFF"]["n_success"], B["B2_OFF"]["n_success"],
            P["off_n_success"]]
    pamv = [B["B1_PAM"]["n_success"], B["B2_PAM"]["n_success"],
            P["pam_n_success"]]
    x = np.arange(3)
    r1 = a.bar(x - w / 2, offv, w, color=FS.C["slate"], zorder=3)
    r2 = a.bar(x + w / 2, pamv, w, color=FS.C["blue"], zorder=3)
    inside(a, r1, offv, "%d", 11)
    inside(a, r2, pamv, "%d", 11)
    a.set_xticks(x)
    a.set_xticklabels(groups, fontsize=10.5)
    a.set_ylabel("project-judge successes", fontsize=10.5)
    a.set_ylim(0, 70)
    a.legend([r1[0], r2[0]],
             ["OFF  frozen 110", "PAM  mode = %s" % v["selected_mode"]],
             loc="upper left", fontsize=9.5)
    FS.headline(a, "A  Pre-registered paired blind test",
                "80 brand-new seeds, tested exactly once; identical frozen judge")
    FS.style_axes(a)

    # ---- B: DEV dose-response -----------------------------------------
    labels = [z["arm"].replace("PAM_", "") for z in sel["arms"]]
    nets = [z["net"] for z in sel["arms"]]
    xb = np.arange(len(labels))
    rb = b.bar(xb, nets, 0.52,
               color=[FS.C["teal"] if z["arm"] == sel["chosen_arm"]
                      else FS.C["blue3"] for z in sel["arms"]],
               zorder=3)
    signed_labels(b, rb, nets, "%+d", 11)
    b.axhline(0, color=FS.C["ink"], lw=1.1, zorder=4)
    b.set_xticks(xb)
    b.set_xticklabels(labels, fontsize=10.5)
    b.set_ylabel("DEV net successes vs OFF (2 x 40)", fontsize=10.5)
    lo = min(nets + [0]) - 3
    hi = max(nets + [0]) + 3
    b.set_ylim(lo, hi)
    FS.headline(b, "B  Stage-1 DEV dose-response",
                "frozen rule: eligible = no pool degrades; chosen = %s (net %+d)"
                % (sel["chosen_arm"], sel["chosen_net"]))
    FS.style_axes(b)

    # ---- C: dual-judge decomposition + safety endpoint -----------------
    cats = ["REAL\nreachability", "BOUNDARY\nconversion", "DWELL\nrescue"]
    v335 = [dec["v335_reference"]["n_real"],
            dec["v335_reference"]["n_boundary"],
            dec["v335_reference"]["n_dwell"]]
    v336 = [dec["n_real_reachability_gain"], dec["n_boundary_conversion"],
            dec["n_dwell_rescue"]]
    xc = np.arange(3)
    c1b = c.bar(xc - w / 2, v335, w, color=FS.C["slate"], zorder=3)
    c2b = c.bar(xc + w / 2, v336, w, color=FS.C["teal"], zorder=3)
    for bars, vals in ((c1b, v335), (c2b, v336)):
        for bar, val in zip(bars, vals):
            c.text(bar.get_x() + bar.get_width() / 2, float(val) + 0.35,
                   "%d" % val, ha="center", va="bottom", fontsize=10,
                   color=FS.C["ink"], fontweight="bold")
    c.set_xticks(xc)
    c.set_xticklabels(cats, fontsize=9.5)
    c.set_ylabel("gained seeds", fontsize=10.5)
    c.set_ylim(0, max(v335 + v336 + [1]) * 1.28 + 1)
    c.legend([c1b[0], c2b[0]], ["v3.35 ASR (frozen)", "v3.36 PAM (new)"],
             loc="upper right", fontsize=9.5)
    c5_sub = ("C5 official_success OFF %d -> PAM %d "
              "(B1 %d->%d, B2 %d->%d): %s"
              % (S["pooled_off"], S["pooled_pam"],
                 S["per_pool"]["B1"]["off"], S["per_pool"]["B1"]["pam"],
                 S["per_pool"]["B2"]["off"], S["per_pool"]["B2"]["pam"],
                 "PASS" if S["c5_pass"] else "FAIL"))
    FS.headline(c, "C  Dual-judge decomposition of gained seeds", c5_sub)
    FS.style_axes(c)

    # ---- D: clauses, caps, activation, verdict -------------------------
    short_rule = {
        "C1": "pooled gain >= +4 of 80 paired seeds",
        "C2": "no degradation in EITHER blind pool",
        "C3": "net >= +4 AND McNemar exact p < 0.05",
        "C4": "stratified paired bootstrap 95% CI lower > 0",
        "C5": "official_success must NOT degrade in either pool",
    }
    lines = []
    for k in ("C1", "C2", "C3", "C4", "C5"):
        ok = v["clauses"][k]["pass"]
        lines.append(("%s  %s   %s" % (k, "PASS" if ok else "FAIL",
                                       short_rule[k]),
                      FS.C["teal"] if ok else FS.C["red"], 9.6, False))
    me = v["mechanism_evidence"]
    lines.append(("memory updates (B1/B2): %d / %d  -  NOT a placebo"
                  % (me["blind"]["B1"]["n_updates_total"],
                     me["blind"]["B2"]["n_updates_total"]),
                  FS.C["ink"], 9.8, True))
    lines.append(("DEV hard cap: %s   |   metric-artifact cap: %s"
                  % (v["dev_hard_cap"], v["metric_artifact_cap_active"]),
                  FS.C["sub"], 9.6, False))
    lines.append(("Tier 1 (17/20 vs 7/20), 45/60 = 75%% and v3.35 verdict UNCHANGED",
                  FS.C["sub"], 9.6, False))
    lines.append(("Literature uses a >=95%% max-overlap judge with NO 5-step hold "
                  "- not comparable", FS.C["sub"], 9.4, False))
    text_panel(d, lines, "D  Five frozen clauses and the verdict",
               "highest possible this block: TIER-2 PROSPECTIVE SUPPORT (5/5)")
    d.plot([0.0, 1.0], [0.055, 0.055], color=FS.C["border"], lw=1.0,
           transform=d.transAxes, clip_on=False)
    d.text(0.01, 0.015, "VERDICT  %s" % v["verdict"],
           transform=d.transAxes, fontsize=11.4, fontweight="bold",
           color=FS.C["teal"] if v["verdict"].startswith("TIER-2")
           else FS.C["amber"], va="bottom")

    fig.text(0.5, 0.020,
             "OFF %d/80  ->  PAM %d/80   ·   McNemar p = %.6f   ·   "
             "bootstrap CI [%+.4f, %+.4f]   ·   gained %d / lost %d"
             % (P["off_n_success"], P["pam_n_success"],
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
    pam = [100 * B["B1_PAM"]["n_success"] / 40,
           100 * B["B2_PAM"]["n_success"] / 40,
           100 * P["pam_rate"]]
    x = np.arange(3)
    w = 0.36
    r1 = ax.bar(x - w / 2, off, w, color=FS.C["slate"], zorder=3)
    r2 = ax.bar(x + w / 2, pam, w, color=FS.C["blue"], zorder=3)
    inside(ax, r1, off, "%.0f%%", 17)
    inside(ax, r2, pam, "%.0f%%", 17)
    ax.set_xticks(x)
    ax.set_xticklabels(groups, fontsize=15)
    ax.set_ylim(0, 108)
    ax.set_ylabel("success rate (%)", fontsize=14)
    ax.tick_params(axis="y", labelsize=12)
    ax.legend([r1[0], r2[0]],
              ["OFF  frozen 110", "PAM  mode = %s" % v["selected_mode"]],
              loc="upper right", fontsize=13)
    ax.set_title("v3.36 PAM  ·  cross-replan candidate-generation memory, "
                 "pre-registered blind test", fontsize=19,
                 color=FS.C["ink"], fontweight="bold", pad=14, loc="left")
    FS.style_axes(ax)
    fig.tight_layout(rect=[0, 0.155, 1, 1], pad=1.0)
    boot = P["stratified_paired_bootstrap"]
    fig.text(0.5, 0.098,
             "OFF %d/80  ->  PAM %d/80   ·   McNemar p = %.6f   ·   "
             "bootstrap CI [%+.4f, %+.4f]"
             % (P["off_n_success"], P["pam_n_success"],
                P["mcnemar_exact_p"], boot["ci95"][0], boot["ci95"][1]),
             ha="center", va="center", fontsize=15,
             color=FS.C["blue"], fontweight="bold")
    suffix = ("   ·   C5 FAILED: official_success fell %d -> %d, "
              "METRIC ARTIFACT ONLY"
              % (v["safety_endpoint"]["pooled_off"],
                 v["safety_endpoint"]["pooled_pam"])
              if v["metric_artifact_cap_active"] else
              "   ·   C5 dual-judge Pareto satisfied")
    fig.text(0.5, 0.043,
             "VERDICT  %s%s   ·   primary Tier 1 (17/20 vs 7/20) UNCHANGED"
             % (v["verdict"], suffix),
             ha="center", va="center", fontsize=12.6,
             color=FS.C["teal"] if v["verdict"].startswith("TIER-2")
             else FS.C["red"] if v["metric_artifact_cap_active"]
             else FS.C["amber"], fontweight="bold")
    FS.save(fig, out)
    print("wrote", out)


if __name__ == "__main__":
    v = jload("v336_pam_verdict.json")
    sel = jload("v336_dev_selection.json")
    diag = jload("v336_judge_conflict_diag.json")
    report_figure(v, sel, diag,
                  os.path.join(OUT_DIR, "fig_v3_v336_pam.png"))
    ppt_asset(v, os.path.join(OUT_DIR, "ppt_pam.png"))
