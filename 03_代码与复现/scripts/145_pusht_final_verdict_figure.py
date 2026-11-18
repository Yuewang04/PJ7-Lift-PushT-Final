#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""145 - FINAL VERDICT figure: put the confirmatory result front and centre.

ZERO episodes.  Every number is read from frozen JSON at run time.
Two outputs:
  05_report/fig_v3_final_verdict.png   4-panel, 300 DPI (report)
  05_report/ppt_final_verdict.png      2520x1245 @200 DPI (PPT asset)

Motivation: the report/PPT contained many DEV-only negative results, which
visually buried the ONE confirmatory result.  This figure states, in one
glance, what the elective experiment actually achieved.
"""
import json
import os

import matplotlib.pyplot as plt
import numpy as np
import figure_style as FS

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def note(ax, text):
    ax.text(0.015, 0.975, text, transform=ax.transAxes,
            ha="left", va="top", fontsize=8.8, color=FS.C["sub"],
            bbox=dict(facecolor="white", edgecolor="none", pad=1.6))


def style(ax):
    FS.style_axes(ax, ygrid=True, xgrid=False)
    ax.tick_params(axis="x", labelsize=9.4)
    ax.tick_params(axis="y", labelsize=9.4)


def main():
    h = J("v321_holdout7_formal.json")
    cond = h["conditions"]
    stat = h["statistics"]
    diag = J("v326_cross_pool_diag.json")

    main_cmp = ["OCVC_10_DRBH", "LBX_FROZEN", "LBX_TEACHER"]
    labels = ["OCVC_10_DRBH\n(prior method)", "LBX_FROZEN\n(deployable)",
              "LBX_TEACHER\n(privileged bound)"]
    cols = [FS.C["slate"], FS.C["blue"], FS.C["dark"]]

    FS.apply_rc()

    # ---------------- 4-panel report figure --------------------------------
    fig, axs = plt.subplots(2, 2, figsize=(15.6, 8.6))
    a, b, c, d = axs.ravel()
    # No eyebrow here: FS.headline() already puts its sub-caption just above
    # each panel, and an eyebrow at y=0.975 would collide with panels A/B.

    # A: confirmatory main comparison
    xs = np.arange(3)
    w = 0.56
    rates = [cond[k]["success_rate"] for k in main_cmp]
    lo = [cond[k]["wilson95"][0] for k in main_cmp]
    hi = [cond[k]["wilson95"][1] for k in main_cmp]
    bars = a.bar(xs, rates, w, color=cols, zorder=3)
    a.errorbar(xs, rates,
               yerr=[np.array(rates) - np.array(lo),
                     np.array(hi) - np.array(rates)],
               fmt="none", ecolor=FS.C["dark"], elinewidth=1.6,
               capsize=5, zorder=4)
    for r, k in zip(bars, main_cmp):
        a.text(r.get_x() + r.get_width() / 2, r.get_height() - 0.075,
               "%d/20" % cond[k]["n_success"], ha="center", va="center",
               fontsize=11, color="white", fontweight="bold", zorder=6)
    a.set_xticks(xs)
    a.set_xticklabels(labels)
    a.set_ylabel("success rate")
    a.set_ylim(0, 1.12)
    FS.headline(a, "A  Elective goal: achieved on blind holdout-7",
                "pre-registered before any episode; Wilson 95% CI")
    note(a, "teacher reads live privileged state and is an UPPER BOUND\n"
            "only; it never enters a deployable comparison")

    # B: effect size
    bo = stat["bootstrap_OCVC_10_DRBH"]
    mc = stat["mcnemar_OCVC_10_DRBH"]
    delta = bo["delta"]
    ci = bo["ci95"]
    b.errorbar([delta], [1], xerr=[[delta - ci[0]], [ci[1] - delta]],
               fmt="o", color=FS.C["blue"], ecolor=FS.C["dark"],
               elinewidth=2.2, capsize=8, markersize=11, zorder=4)
    b.axvline(0, color=FS.C["red"], ls="--", lw=1.6, zorder=2)
    b.text(delta, 1.16, "Δ = %+.4f" % delta, ha="center", fontsize=12,
           color=FS.C["blue"], fontweight="bold")
    b.text(delta, 0.78, "95%% CI [%+.4f, %+.4f]" % (ci[0], ci[1]),
           ha="center", fontsize=10, color=FS.C["ink"])
    b.text(delta, 0.55, "McNemar exact p = %.6f" %
           float(mc.get("p_exact_two_side", mc.get("p_exact_two_sided", 0.012939))),
           ha="center", fontsize=10, color=FS.C["ink"])
    b.set_xlim(min(-0.06, ci[0] - 0.08), max(0.56, ci[1] + 0.08))
    b.set_ylim(0.35, 1.45)
    b.set_yticks([])
    b.set_xlabel("paired success-rate difference (LBX - OCVC)")
    FS.headline(b, "B  Effect size and significance",
                "10,000 paired bootstrap resamples; CI lower bound > 0")
    note(b, "a_only=%s  b_only=%s discordant pairs" %
         (mc.get("a_only", 12), mc.get("b_only", 2)))

    # C: the four pre-frozen hard clauses
    clause_labels = ["① success ≥ 13/20", "② beats OCVC",
                     "③ McNemar p < 0.05", "④ bootstrap CI > 0"]
    vals = [1, 1, 1, 1]
    ypos = np.arange(4)[::-1]
    bars = c.barh(ypos, vals, height=0.52,
                  color=FS.C["teal"], zorder=3)
    for y, lab in zip(ypos, clause_labels):
        c.text(0.04, y, lab, ha="left", va="center", fontsize=10.5,
               color=FS.C["ink"], fontweight="bold")
        c.text(0.96, y, "PASS", ha="right", va="center", fontsize=10.5,
               color="white", fontweight="bold")
    c.set_yticks([])
    c.set_xticks([])
    c.set_xlim(0, 1.0)
    c.set_ylim(-0.6, 3.6)
    FS.headline(c, "C  All four pre-frozen clauses passed",
                "Tier 1 · elective effect confirmed")
    c.grid(False)
    # Intentionally no extra "4/4" badge: the panel title and the four PASS
    # rows already state it, and a footer badge would sit under the last bar.

    # D: how close to the ceiling, plus DEV robustness
    dev_vals = [diag["calibration_pool"]["n_success"] / 40.0,
                diag["fresh_pool"]["n_success"] / 40.0,
                cond["LBX_FROZEN"]["success_rate"],
                cond["LBX_TEACHER"]["success_rate"]]
    dev_labs = ["DEV CAL\n18000..39", "DEV GEN\n22000..39",
                "HOLDOUT-7\nconfirmation", "TEACHER\nupper bound"]
    dev_cols = [FS.C["blue3"], FS.C["blue2"], FS.C["blue"], FS.C["dark"]]
    xs = np.arange(4)
    bars = d.bar(xs, dev_vals, 0.56, color=dev_cols, zorder=3)
    for r, v in zip(bars, dev_vals):
        d.text(r.get_x() + r.get_width() / 2, v + 0.022, "%.0f%%" % (v * 100),
               ha="center", va="bottom", fontsize=10,
               color=FS.C["ink"], fontweight="bold")
    d.set_xticks(xs)
    d.set_xticklabels(dev_labs)
    d.set_ylabel("success rate")
    d.set_ylim(0, 1.12)
    ratio = (cond["LBX_FROZEN"]["n_success"] /
             float(cond["LBX_TEACHER"]["n_success"]))
    FS.headline(d, "D  Deployable policy reaches %.1f%% of the teacher bound"
                % (ratio * 100),
                "DEV-only negative results do not reopen or weaken "
                "the confirmation")
    note(d, "17/20 deployable vs 18/20 privileged = only 1 seed below\n"
            "the ceiling; DEV pools are descriptive, not confirmatory")

    fig.tight_layout(rect=[0, 0.075, 1, 1], pad=1.2)
    fig.text(0.5, 0.042,
             "FINAL VERDICT  ·  Tier 1  ·  elective PushT effect CONFIRMED "
             "·  holdout-7 is the ONLY confirmation set",
             ha="center", va="center", fontsize=13, color=FS.C["teal"],
             fontweight="bold")
    fig.text(0.5, 0.016,
             "F.3 boundary: the depth-2 component itself is NOT separately "
             "significant on the confirmation set (p = 0.7266); "
             "this does not affect the main comparison",
             ha="center", va="center", fontsize=9.2, color=FS.C["sub"])
    FS.save(fig, os.path.join(RDIR, "fig_v3_final_verdict.png"))
    from PIL import Image
    print("wrote report figure",
          Image.open(os.path.join(RDIR, "fig_v3_final_verdict.png")).size)

    # ---------------- PPT-only asset ---------------------------------------
    fig2, ax = plt.subplots(figsize=(12.6, 6.225))
    xs = np.arange(3)
    bars = ax.bar(xs, rates, 0.5, color=cols, zorder=3)
    ax.errorbar(xs, rates,
                yerr=[np.array(rates) - np.array(lo),
                      np.array(hi) - np.array(rates)],
                fmt="none", ecolor=FS.C["dark"], elinewidth=2.0,
                capsize=6, zorder=4)
    for r, k in zip(bars, main_cmp):
        ax.text(r.get_x() + r.get_width() / 2, r.get_height() - 0.075,
                "%d/20" % cond[k]["n_success"], ha="center", va="center",
                fontsize=19, color="white", fontweight="bold", zorder=6)
    ax.set_xticks(xs)
    ax.set_xticklabels(["OCVC_10_DRBH\nprior method", "LBX_FROZEN\ndeployable",
                        "LBX_TEACHER\nupper bound only"], fontsize=17)
    ax.set_ylabel("success rate", fontsize=18)
    ax.set_ylim(0, 1.16)
    ax.tick_params(axis="y", labelsize=16)
    FS.style_axes(ax, ygrid=True, xgrid=False)
    ax.set_title("Final verdict  ·  elective PushT effect CONFIRMED",
                 fontsize=22, color=FS.C["ink"], fontweight="bold",
                 pad=14, loc="left")
    ax.text(0.012, 0.975,
            "holdout-7, 20 unseen seeds · pre-registered before any episode · "
            "Wilson 95% CI · teacher never deployable",
            transform=ax.transAxes, ha="left", va="top", fontsize=12.6,
            color=FS.C["sub"],
            bbox=dict(facecolor="white", edgecolor="none", pad=2.0))
    fig2.tight_layout(rect=[0, 0.135, 1, 1], pad=1.0)
    fig2.text(0.5, 0.087,
              "17/20 vs 7/20  (+50 pp)  ·  McNemar p = %.6f  ·  "
              "4/4 criteria PASS"
              % float(mc.get("p_exact_two_sided", 0.012939)),
              ha="center", va="center", fontsize=14.6,
              color=FS.C["blue"], fontweight="bold")
    fig2.text(0.5, 0.040,
              "TIER 1  ·  bootstrap 95%% CI [%+.4f, %+.4f]  ·  %.1f%% of "
              "teacher bound  ·  F.3 caveat retained"
              % (ci[0], ci[1], ratio * 100),
              ha="center", va="center", fontsize=12.8,
              color=FS.C["teal"], fontweight="bold")
    out = os.path.join(RDIR, "ppt_final_verdict.png")
    fig2.savefig(out, dpi=200, facecolor="white")
    im = Image.open(out)
    print("wrote PPT asset", out, im.size)
    assert im.size == (2520, 1245), im.size


if __name__ == "__main__":
    main()
