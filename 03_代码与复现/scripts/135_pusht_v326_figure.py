#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""135 - v3.26 UBS figure, 300 DPI, JSON-driven, ZERO episodes.

A  cross-pool failure attribution (why 32/40 -> 28/40)
B  four arms x two DEV pools, with Wilson 95% CI
C  per-arm seed-level gained / lost vs the frozen OFF control
D  the four PRE-FROZEN decision clauses and the resulting verdict

Every number is read from a frozen JSON at run time.
"""
import json
import os

import matplotlib.pyplot as plt
import numpy as np

import figure_style as FS

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(ROOT, "05_report", "fig_v3_v326_ubs.png")
ARMS = ["OFF", "GATE", "GATE_STALL", "FIX_B3"]
POOLS = ["CAL", "GEN"]


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def note(ax, text, color=None):
    ax.text(0.015, 0.975, text, transform=ax.transAxes,
            ha="left", va="top", fontsize=8.6,
            color=color or FS.C["sub"],
            bbox=dict(facecolor="white", edgecolor="none", pad=1.5))


def style(ax):
    FS.style_axes(ax, ygrid=True, xgrid=False)
    ax.tick_params(axis="x", labelsize=9.2)
    ax.tick_params(axis="y", labelsize=9.2)


def main():
    FS.apply_rc()
    diag = J("v326_cross_pool_diag.json")
    verdict = J("v326_ubs_verdict.json")
    spec = J("v326_probe_spec.json")
    per = verdict["per_pool"]
    con = verdict["contrasts"]

    fig, axs = plt.subplots(2, 2, figsize=(15.6, 8.4))
    a, b, c, d = axs.ravel()
    FS.eyebrow(fig, "PJ7  /  PUSHT  /  v3.26  UBS"
               "     ·     300 DPI     ·     DEV-only, zero confirmation seeds")

    # ---------------- A: cross-pool failure attribution -------------------
    cats = ["E_pose_orientation_plateau", "B_near_miss_band_hold",
            "D_visual_state_collapse", "A_termination_cliff_overshoot"]
    labels = ["pose /\norientation\nplateau", "near-miss\nband hold",
              "visual state\ncollapse", "termination\ncliff"]
    xs = np.arange(len(cats))
    w = 0.36
    for off, key, col, lab in zip(
            [-w / 2, w / 2], ["calibration_pool", "fresh_pool"],
            [FS.C["blue"], FS.C["teal"]], ["CAL 18000..18039",
                                           "GEN 22000..22039"]):
        vals = [diag[key]["failure_categories"].get(k, 0) for k in cats]
        bars = a.bar(xs + off, vals, w, color=col, label=lab, zorder=3)
        for r, v in zip(bars, vals):
            if v:
                a.text(r.get_x() + r.get_width() / 2, v + 0.15, str(v),
                       ha="center", va="bottom", fontsize=9,
                       color=FS.C["ink"], fontweight="bold")
    a.set_xticks(xs)
    a.set_xticklabels(labels)
    a.set_ylabel("failed DEV seeds")
    a.set_ylim(0, max(diag["calibration_pool"]["n_fail"],
                      diag["fresh_pool"]["n_fail"]) + 3.0)
    FS.headline(a, "A  The fresh pool is NOT harder",
                "in-pool legacy baseline %d/40 -> %d/40, yet LBX %d/40 "
                "-> %d/40" % (
                    diag["calibration_pool"]["ocvc_baseline_n_success"],
                    diag["fresh_pool"]["ocvc_baseline_n_success"],
                    diag["calibration_pool"]["n_success"],
                    diag["fresh_pool"]["n_success"]))
    note(a, "success gap %+d equals reached-0.90 gap %+d\n"
            "dominant failure = pre-band orientation plateau" % (
                diag["deltas"]["success"],
                diag["deltas"]["reached_090"]), color=FS.C["red"])
    a.legend(loc="upper right", bbox_to_anchor=(0.99, 0.87), fontsize=8.6)
    style(a)

    # ---------------- B: four arms x two pools ----------------------------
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
                   fmt="none", ecolor=FS.C["dark"], elinewidth=1.1,
                   capsize=3, zorder=4)
        for r, x in zip(bars, ARMS):
            b.text(r.get_x() + r.get_width() / 2,
                   r.get_height() + 0.035, "%d/40" %
                   per[p][x]["n_success"], ha="center", va="bottom",
                   fontsize=8.8, color=FS.C["ink"], fontweight="bold",
                   zorder=6,
                   bbox=dict(facecolor="white", edgecolor="none", pad=0.8))
    b.set_xticks(xs)
    b.set_xticklabels([x.replace("_", "\n") for x in ARMS])
    b.set_ylabel("success rate")
    b.set_ylim(0, 1.12)
    FS.headline(b, "B  Uncertainty-gated budget vs frozen control",
                "fixed B=2 (OFF) and fixed B=3 (FIX_B3) isolate the value "
                "of adaptive gating")
    note(b, "error bars = Wilson 95% CI\n"
            "OFF is verified bit-identical to the frozen LBX rows")
    b.legend(loc="lower left", bbox_to_anchor=(0.01, 0.015), fontsize=8.8)
    style(b)

    # ---------------- C: seed-level gained / lost -------------------------
    names = ["GATE", "GATE_STALL", "FIX_B3"]
    xs = np.arange(len(names))
    w = 0.36
    lost = [con[x]["n_lost"] for x in names]
    gained = [con[x]["n_gained"] for x in names]
    bars1 = c.bar(xs - w / 2, lost, w, color=FS.C["red"],
                  label="seeds lost vs OFF", zorder=3)
    bars2 = c.bar(xs + w / 2, gained, w, color=FS.C["teal"],
                  label="seeds gained vs OFF", zorder=3)
    for rects in (bars1, bars2):
        for r in rects:
            h = r.get_height()
            c.text(r.get_x() + r.get_width() / 2, h + 0.12, str(int(h)),
                   ha="center", va="bottom", fontsize=9.2,
                   color=FS.C["ink"], fontweight="bold")
    c.set_xticks(xs)
    c.set_xticklabels(["%s\nnet %+d" % (x.replace("_", "\n"),
                                        con[x]["net"])
                       for x in names])
    c.set_ylabel("DEV seeds")
    c.set_ylim(0, max(max(lost), max(gained)) + 2.2)
    FS.headline(c, "C  Same-seed paired contrast",
                "pooled 80 seeds · red = lost vs OFF · teal = gained · "
                "FIX_B3 = constant-B control")
    style(c)

    # ---------------- D: pre-frozen decision clauses ----------------------
    d.set_xlim(0, 1)
    d.set_ylim(0, 1)
    d.axis("off")
    FS.headline(d, "D  Pre-frozen decision rule",
                "written at %s · both pools are reused DEV · "
                "Tier 1 untouched" %
                spec["written_at"][:19].replace("T", " "))
    rows = []
    for arm in ["GATE", "GATE_STALL"]:
        cc = con[arm]
        for i, ok in enumerate(cc["rule_pass"]):
            rows.append(("%s  clause %d" % (arm.replace("_", " "), i + 1),
                         ok))
    import textwrap
    y = 0.830
    for label, ok in rows:
        d.text(0.025, y, label, transform=d.transAxes, fontsize=9.0,
               color=FS.C["ink"], va="top")
        d.text(0.985, y, "PASS" if ok else "FAIL", transform=d.transAxes,
               fontsize=9.2, color=(FS.C["teal"] if ok else FS.C["red"]),
               ha="right", va="top", fontweight="bold")
        y -= 0.070
    y -= 0.020
    d.plot([0.025, 0.985], [y, y], transform=d.transAxes,
           color=FS.C["border"], linewidth=1.0)
    y -= 0.045
    d.text(0.025, y, "VERDICT", transform=d.transAxes, fontsize=9.4,
           color=FS.C["ink"], fontweight="bold", va="top")
    short = ("TIER-3 NEGATIVE - hypothesis FALSIFIED under the "
             "pre-frozen four-clause rule"
             if not verdict["promising_arms"] else
             "DEV-only PROMISING - NOT a confirmation; Tier 1 unchanged")
    txt = textwrap.fill(short, 62)
    col = FS.C["teal"] if verdict["promising_arms"] else FS.C["red"]
    d.text(0.025, y - 0.062, txt, transform=d.transAxes, fontsize=9.0,
           color=col, va="top", linespacing=1.32,
           bbox=dict(facecolor="white", edgecolor="none", pad=1.2))
    fig.tight_layout(rect=[0, 0, 1, 0.965], pad=1.5, h_pad=2.6)
    fig.subplots_adjust(bottom=0.135, hspace=0.55)
    FS.save(fig, OUT)
    from PIL import Image
    im = Image.open(OUT)
    print("wrote", OUT, im.size, "dpi", im.info.get("dpi"))
    print("verdict", verdict["verdict"])
    print("promising", verdict["promising_arms"])
    print("OFF bit-identical",
          {p: verdict["off_arm_bit_identity"][p]["bit_identical"]
           for p in POOLS})


if __name__ == "__main__":
    main()
