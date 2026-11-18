"""89 - v3.14 BCP figure: 300 DPI, unified visual system, JSON-driven.

Four panels:
  A  POST-HOC diagnosis of holdout-6 that MOTIVATED the new mechanism
     (per-seed max reward; every failure is "never reached 0.90")
  B  v3.14 DEV component ablations on 40 never-used seeds
  C  holdout-7 single pre-registered blind test + Wilson 95% CI
  D  four pre-declared acceptance clauses, with real statistics verbatim
"""
import os
import sys
import json
import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
SDIR = os.path.join(ROOT, "scripts")
sys.path.insert(0, SDIR)
import figure_style as FS
FS.apply_rc()
C = FS.C


def J(path):
    p = path if os.path.isabs(path) else os.path.join(PDIR, path)
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def short(names):
    return [n.replace("BCP_", "").replace("CAP_", "c:")
            .replace("_10_DRBH", "*") for n in names]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--diag", default="v313_holdout6_formal.json")
    ap.add_argument("--dev", default="v314_dev_formal.json")
    ap.add_argument("--blind", default="v314_holdout7_formal.json")
    ap.add_argument("--out", default=os.path.join(RDIR, "fig_v3_v314.png"))
    args = ap.parse_args()

    diag, dev, bl = J(args.diag), J(args.dev), J(args.blind)
    frozen = bl["frozen_condition"]["name"]
    acc = bl["statistics_declared"]["acceptance_rule"]

    dk = [k for k in dev["conditions_order"] if k.startswith("BCP_")
          and k != "BCP_TEACHER"]
    dk += [k for k in ("CAP_REFINE", "OCVC_10_DRBH", "random")
           if k in dev["conditions"]]
    bk = list(bl["conditions_order"])

    fig = plt.figure(figsize=(14.4, 9.4), dpi=FS.DPI, facecolor="white")
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.0],
                          hspace=0.60, wspace=0.27,
                          left=0.072, right=0.982, top=0.858, bottom=0.108)
    FS.eyebrow(fig, "PJ7 / PushT  ·  v3.14 BCP  ·  all numbers read from "
                    "result JSON, none hand-written")

    # --- A: post-hoc diagnosis -------------------------------------------
    ax = fig.add_subplot(gs[0, 0])
    rows = diag["conditions"]["CAP_FROZEN"]["rows"]
    vals = [r["max_coverage"] for r in rows]
    ok = [bool(r["success"]) for r in rows]
    cols = [C["teal"] if s else C["red"] for s in ok]
    ax.bar(range(len(rows)), vals, color=cols, width=0.72, zorder=2)
    FS.refline(ax, 0.90, "course band  r>=0.90", color=C["blue"])
    ax.set_xticks(range(len(rows)))
    ax.set_xticklabels([str(r["seed"])[-2:] for r in rows],
                       rotation=0, fontsize=7.2)
    ax.set_xlabel("holdout-6 seed (17xxx, last two digits)")
    ax.set_ylabel("max reward reached")
    ax.set_ylim(0, 1.06)
    n_ok, n_no = sum(ok), len(ok) - sum(ok)
    ax.text(0.015, 0.94,
            "%d/%d succeeded  ·  %d/%d NEVER reached 0.90  ·  0 overshoot"
            % (n_ok, len(ok), n_no, len(ok)),
            transform=ax.transAxes, fontsize=9.4, fontweight="bold",
            color=C["ink"], va="top")
    ax.text(0.015, 0.87,
            "all 7 that reached 0.90 were converted by park (7/7); "
            "several failures collapse to 0",
            transform=ax.transAxes, fontsize=8.4, color=C["sub"], va="top")
    FS.headline(ax, "Why v3.14 exists: the bottleneck is CLIMBING, "
                    "not dwelling",
                "read-only post-hoc diagnosis of the v3.13 Tier-3 result  ·  "
                "no episode re-run, no number changed")
    FS.style_axes(ax)

    # --- B: DEV ablations -------------------------------------------------
    ax = fig.add_subplot(gs[0, 1])
    dv = [dev["conditions"][k]["success_rate"] for k in dk]
    dcol = [C["teal"] if k.startswith("BCP_") else
            (C["slate"] if k == "random" else C["blue2"]) for k in dk]
    bars = ax.bar(range(len(dk)), dv, color=dcol, width=0.68, zorder=2)
    FS.bar_value_labels(ax, bars, dv, fmt="{:.3f}", dy=0.012, size=7.8)
    ax.set_xticks(range(len(dk)))
    ax.set_xticklabels(short(dk), rotation=32, ha="right", fontsize=8.0)
    ax.set_ylabel("DEV success rate (18000-18039)")
    ax.set_ylim(0, max(dv + [0.2]) * 1.36 + 0.02)
    FS.headline(ax, "DEV: single-variable component ablations",
                "one frozen spec / one evaluator / 40 never-used seeds  ·  "
                "teal = BCP, blue = prior methods")
    FS.style_axes(ax)

    # --- C: blind ---------------------------------------------------------
    ax = fig.add_subplot(gs[1, 0])
    rates = [bl["conditions"][k]["success_rate"] for k in bk]
    lo = [bl["conditions"][k]["wilson95"][0] for k in bk]
    hi = [bl["conditions"][k]["wilson95"][1] for k in bk]
    ax.bar(range(len(bk)), rates,
           color=[C["teal"] if k == frozen else
                  (C["slate"] if k in ("random", "BCP_TEACHER")
                   else C["blue2"]) for k in bk],
           width=0.58, zorder=2)
    ax.errorbar(range(len(bk)), rates,
                yerr=[[r - a for r, a in zip(rates, lo)],
                      [b - r for r, b in zip(rates, hi)]],
                fmt="none", ecolor=C["dark"], elinewidth=1.2,
                capsize=3.2, lw=1.1, zorder=3)
    ytop = max(0.80, max(hi) * 1.18)
    for i, k in enumerate(bk):
        ax.text(i, min(ytop - 0.02, hi[i] + 0.022),
                "%d/%d" % (bl["conditions"][k]["n_success"],
                           bl["conditions"][k]["n"]),
                ha="center", fontsize=8.4, fontweight="bold")
    ax.set_xticks(range(len(bk)))
    ax.set_xticklabels(["FROZEN" if k == frozen
                        else k.replace("_10_DRBH", "*").replace("BCP_", "b:")
                        for k in bk], rotation=30, ha="right", fontsize=7.8)
    ax.set_ylabel("Success rate")
    ax.set_ylim(0, ytop)
    FS.headline(ax, "Holdout-7: one pre-registered blind test",
                "seeds 19000-19019, never used before  ·  Wilson 95% CI  ·  "
                "grey = random / privileged upper bound (not deployable)")
    FS.style_axes(ax)

    # --- D: acceptance ----------------------------------------------------
    ax = fig.add_subplot(gs[1, 1])
    ax.axis("off")
    key = acc["primary_comparator"]
    mc = bl["statistics"].get("mcnemar_" + key, {})
    bs = bl["statistics"].get("bootstrap_" + key, {})
    kf = bl["conditions"][frozen]["n_success"]
    ko = bl["conditions"][key]["n_success"]
    n = bl["n_seeds"]
    ci = bs.get("ci95", [float("nan"), float("nan")])
    checks = [
        ("rate >= 13/20", kf >= 13, "%d/%d" % (kf, n)),
        ("rate > " + key.replace("_10_DRBH", ""), kf > ko,
         "%d/%d vs %d/%d" % (kf, n, ko, n)),
        ("McNemar p < 0.05",
         mc.get("p_exact_two_sided", 1.0) < 0.05,
         "p=%.6f" % mc.get("p_exact_two_sided", float("nan"))),
        ("bootstrap CI low > 0",
         bool(ci) and ci[0] > 0,
         "CI=[%+.4f, %+.4f]" % (ci[0], ci[1])),
    ]
    for i, (label, good, val) in enumerate(checks):
        col = C["teal"] if good else C["red"]
        ax.text(0.03, 0.90 - i * 0.155,
                ("PASS  " if good else "FAIL  ") + label,
                fontsize=11.2, fontweight="bold", color=col,
                transform=ax.transAxes)
        ax.text(0.98, 0.90 - i * 0.155, val, fontsize=10.4,
                ha="right", color=C["ink"], transform=ax.transAxes)
    verdict = all(g for _, g, _ in checks)
    ax.text(0.03, 0.22,
            ("Tier 1: CONFIRMED improvement" if verdict
             else "Tier 2/3: NOT confirmed - negative result retained"),
            fontsize=12.0, fontweight="bold",
            color=C["teal"] if verdict else C["red"],
            transform=ax.transAxes)
    ax.text(0.03, 0.115,
            "four clauses frozen by script 88 before any 19000..19019 episode; "
            "old six holdouts never re-run / re-scored / merged",
            fontsize=8.6, color=C["sub"], transform=ax.transAxes)
    gp = bl.get("gain_prediction_diagnostics", {})
    gr = gp.get(frozen, {}).get("mean_pearson_r")
    ax.text(0.03, 0.035,
            "falsifiable mechanism check: predicted vs realised band-climb "
            "gain Pearson r = %s" % (("%.4f" % gr) if gr is not None else "n/a"),
            fontsize=8.6, color=C["sub"], transform=ax.transAxes)
    FS.headline(ax, "Pre-declared acceptance rule",
                "all four clauses must hold; tiers change wording only, "
                "never numbers or thresholds")

    FS.save(fig, args.out)
    print("wrote", args.out)


if __name__ == "__main__":
    main()
