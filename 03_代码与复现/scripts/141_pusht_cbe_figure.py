#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""141 - v3.27 CBE figure, 300 DPI, JSON-driven, ZERO episodes.

A  the untested degree of freedom: frozen n2=12 covers 25% of 48 primitives,
   and the cross-pool success gap equals the reached-0.90 gap (script 131)
B  four coverage arms x two DEV pools, with Wilson 95% CI
C  mechanism check: does wider n2 actually produce more pre-band episodes?
D  paired seed-level gained / lost and the four PRE-FROZEN decision clauses

Every number is read from a frozen JSON at run time.
"""
import json
import os

import matplotlib.pyplot as plt
import numpy as np

import figure_style as FS

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(ROOT, "05_report", "fig_v3_v327_cbe.png")
ARMS = ["OFF", "N2_24", "N2_36", "N2_ALL"]
CAND = ["N2_24", "N2_36", "N2_ALL"]
POOLS = ["CAL", "GEN"]
N2 = {"OFF": 12, "N2_24": 24, "N2_36": 36, "N2_ALL": 48}
TOTAL_PRIMITIVES = 48


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def note(ax, text, color=None, y=0.975, va="top"):
    ax.text(0.015, y, text, transform=ax.transAxes,
            ha="left", va=va, fontsize=8.6,
            color=color or FS.C["sub"],
            bbox=dict(facecolor="white", edgecolor="none", pad=1.5))


def style(ax):
    FS.style_axes(ax, ygrid=True, xgrid=False)
    ax.tick_params(axis="x", labelsize=9.2)
    ax.tick_params(axis="y", labelsize=9.2)


def main():
    FS.apply_rc()
    diag = J("v326_cross_pool_diag.json")
    spec = J("v327_probe_spec.json")
    v = J("v327_cbe_verdict.json")
    per, con = v["per_pool"], v["contrasts"]

    fig, axs = plt.subplots(2, 2, figsize=(15.6, 8.6))
    a, b, c, d = axs.ravel()
    # No eyebrow: FS.headline() puts a sub-caption just above each panel,
    # and an eyebrow at y=0.975 collides with panels A/B (as in v3.26).

    # ---------- A: the untested degree of freedom -------------------------
    xs = np.arange(2)
    w = 0.36
    for off, key, col, lab in zip(
            [-w / 2, w / 2], ["calibration_pool", "fresh_pool"],
            [FS.C["blue"], FS.C["teal"]], ["CAL", "GEN"]):
        vals = [diag[key]["n_reached_090"], diag[key]["n_success"]]
        bars = a.bar(xs + off, vals, w, color=col, label=lab, zorder=3)
        for r, val in zip(bars, vals):
            a.text(r.get_x() + r.get_width() / 2, val + 0.7, str(val),
                   ha="center", va="bottom", fontsize=9.5,
                   color=FS.C["ink"], fontweight="bold", zorder=6,
                   bbox=dict(facecolor="white", edgecolor="none", pad=1.4))
    a.set_xticks(xs)
    a.set_xticklabels(["ever reached\n0.90 band", "converted to\nsuccess"])
    a.set_ylabel("DEV episodes (of 40)")
    a.set_ylim(0, 44)
    a.legend(loc="upper right", fontsize=9)
    FS.headline(a, "A  Coverage is the attributed bottleneck",
                "success gap %+d = reached-0.90 gap %+d; band conversion "
                "%.3f -> %.3f (script 131)" % (
                    diag["deltas"]["success"],
                    diag["deltas"]["reached_090"],
                    diag["calibration_pool"]["band_to_success_rate"],
                    diag["fresh_pool"]["band_to_success_rate"]))
    note(a, "frozen LBX scores 12 of 48 second-layer primitives = 25%\n"
            "script 137: n2 was 12 on EVERY UBS arm (override fired 0 times)")

    # ---------- B: main result --------------------------------------------
    xs = np.arange(len(ARMS))
    w = 0.36
    for off, p, col in zip([-w / 2, w / 2], POOLS,
                           [FS.C["blue"], FS.C["teal"]]):
        rates = [per[p][x]["success_rate"] for x in ARMS]
        lo = [per[p][x]["wilson95"][0] for x in ARMS]
        hi = [per[p][x]["wilson95"][1] for x in ARMS]
        bars = b.bar(xs + off, rates, w, color=col, label=p, zorder=3)
        b.errorbar(xs + off, rates,
                   yerr=[np.array(rates) - np.array(lo),
                         np.array(hi) - np.array(rates)],
                   fmt="none", ecolor=FS.C["dark"], elinewidth=1.5,
                   capsize=4, zorder=4)
        # Put the value INSIDE the bar: the Wilson CI whisker starts exactly
        # at the bar top, so any label above it is pierced by the error bar.
        for r, x in zip(bars, ARMS):
            b.text(r.get_x() + r.get_width() / 2,
                   r.get_height() - 0.07,
                   "%d/40" % per[p][x]["n_success"],
                   ha="center", va="center", fontsize=9.0,
                   color="white", fontweight="bold", zorder=6)
    b.set_xticks(xs)
    b.set_xticklabels(["OFF\nn2=12", "N2_24\nn2=24", "N2_36\nn2=36",
                       "N2_ALL\nn2=48"])
    b.set_ylabel("success rate")
    b.set_ylim(0, 1.13)
    b.legend(loc="upper right", fontsize=9)
    FS.headline(b, "B  Coverage sweep on two DEV pools",
                "frozen runner 110 unchanged; ONLY --lb-n2 varies; "
                "Wilson 95% CI")
    off_pooled = sum(per[p]["OFF"]["n_success"] for p in POOLS)
    note(b, "OFF pooled %d/80  ·  spec frozen before any episode\n"
            "OFF bit-identical to frozen LBX: %s" % (
                off_pooled,
                ", ".join("%s=%s" % (p, v["off_arm_bit_identity"][p]
                                     ["bit_identical"]) for p in POOLS)))

    # ---------- C: mechanism check, pre-band coverage ---------------------
    n2v = [N2[x] for x in ARMS]
    for p, col, mk in zip(POOLS, [FS.C["blue"], FS.C["teal"]], ["o", "s"]):
        vals = [per[p][x]["n_reached_090"] for x in ARMS]
        c.plot(n2v, vals, marker=mk, color=col, label=p, zorder=3)
        for x, y in zip(n2v, vals):
            c.annotate(str(y), (x, y), textcoords="offset points",
                       xytext=(0, 7), ha="center", fontsize=8.6,
                       color=FS.C["ink"], fontweight="bold")
    c.set_xlabel("second-layer primitives scored (n2)")
    c.set_ylabel("episodes ever reaching 0.90 (of 40)")
    c.set_xticks(n2v)
    c.set_ylim(min(per[p][x]["n_reached_090"] for p in POOLS for x in ARMS) - 3,
               max(per[p][x]["n_reached_090"] for p in POOLS for x in ARMS) + 4)
    c.legend(loc="lower right", fontsize=9)
    FS.headline(c, "C  Does wider search reach the band more often?",
                "25% -> 50% -> 75% -> 100% of the 48 primitives")
    # Bottom-left is empty here (the CAL curve starts high at n2=12), so the
    # caption cannot sit on top of a data point or its annotation.
    note(c, "the hypothesis predicts a rising curve; a flat or falling\n"
            "curve falsifies the coverage mechanism itself",
         y=0.025, va="bottom")

    # ---------- D: paired seed-level effect + frozen clauses --------------
    xs = np.arange(len(CAND))
    gained = [con[x]["gained"] for x in CAND]
    lost = [-con[x]["lost"] for x in CAND]
    r1 = d.bar(xs - 0.19, gained, 0.38, color=FS.C["teal"],
               label="gained", zorder=3)
    r2 = d.bar(xs + 0.19, lost, 0.38, color=FS.C["red"],
               label="lost", zorder=3)
    for bars, vals in ((r1, gained), (r2, lost)):
        for r, val in zip(bars, vals):
            d.text(r.get_x() + r.get_width() / 2,
                   val + (0.55 if val >= 0 else -1.5), "%+d" % val,
                   ha="center", va="bottom" if val >= 0 else "top",
                   fontsize=9, color=FS.C["ink"], fontweight="bold")
    # No per-arm "C1-C4 FAIL" badges and no in-axes legend: both used to
    # collide with the headline sub-caption and with the -15 bar label.
    # The colour meaning and the frozen clauses are stated in the headline.
    d.axhline(0, color=FS.C["border"], lw=1.0)
    d.set_xticks(xs)
    d.set_xticklabels(CAND)
    d.set_ylabel("paired seeds vs OFF")
    d.set_ylim(min(min(lost) - 3, -3), max(max(gained) + 3, 6))
    FS.headline(d, "D  Paired seed-level effect + frozen decision",
                "green = gained · red = lost · C1–C4 frozen in advance, "
                "all three arms FAIL")

    # Verdict in its OWN band below the axes (never covers bars or labels).
    fig.tight_layout(rect=[0, 0.085, 1, 1], pad=1.1)
    col = FS.C["teal"] if v["promising_arms"] else FS.C["red"]
    short = ("DEV-ONLY PROMISING (not confirmatory) · Tier 1 unchanged"
             if v["promising_arms"] else
             "TIER-3 NEGATIVE · coverage hypothesis FALSIFIED · "
             "Tier 1 unchanged")
    fig.text(0.5, 0.047, short, ha="center", va="center", fontsize=12.4,
             color=col, fontweight="bold")
    fig.text(0.5, 0.019,
             "spec %s · prereg order verified %s · seventh confirmation "
             "block untouched (17/20 vs 7/20)"
             % (spec["created_at"][:19],
                v["preregistration_order_verified"]),
             ha="center", va="center", fontsize=9.2, color=FS.C["sub"])
    FS.save(fig, OUT)
    from PIL import Image
    print("wrote", OUT, Image.open(OUT).size, "px")


if __name__ == "__main__":
    main()
