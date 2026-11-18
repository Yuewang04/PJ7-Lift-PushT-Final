"""84 · v3.13 CAP figure — 300 DPI, unified visual system, JSON-driven.

Four panels:
  A  DEV ablations (same evaluator, same 40 never-used seeds)
  B  sixth-block blind success rates + Wilson 95% CI
  C  mechanism evidence: predicted vs realised band dwell + Pearson r
  D  pre-declared acceptance rule, with the actual statistics shown verbatim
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
    return [n.replace("CAP_", "").replace("_10_DRBH", "*") for n in names]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", default="v313_dev_formal.json")
    ap.add_argument("--blind", default="v313_holdout6_formal.json")
    ap.add_argument("--out", default=os.path.join(RDIR, "fig_v3_v313.png"))
    args = ap.parse_args()
    dev, bl = J(args.dev), J(args.blind)
    dvb = J("v313b_dev_formal.json")
    dk = ([k for k in dev["conditions"] if k.startswith("CAP_")]
          + ["DCF_VV", "OCVC_10_DRBH"]
          + [k for k in dvb["conditions"] if k.startswith("CAP_")])
    bk = list(bl["conditions"])
    frozen = bl["frozen_condition"]["name"]
    acc = bl["statistics_declared"]["acceptance_rule"]

    def devcond(k):
        return dev["conditions"].get(k) or dvb["conditions"].get(k)

    fig = plt.figure(figsize=(14.4, 9.4), dpi=FS.DPI, facecolor="white")
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.0],
                          hspace=0.58, wspace=0.27,
                          left=0.072, right=0.982, top=0.858, bottom=0.108)

    # --- A: DEV -----------------------------------------------------------
    ax = fig.add_subplot(gs[0, 0])
    dv = [devcond(k)["success_rate"] for k in dk]
    cols = [C["teal"] if k.startswith("CAP_") else C["blue2"] for k in dk]
    bars = ax.bar(range(len(dk)), dv, color=cols, width=0.68, zorder=2)
    FS.bar_value_labels(ax, bars, dv, fmt="{:.3f}", dy=0.012, size=7.6)
    ax.set_xticks(range(len(dk)))
    ax.set_xticklabels(short(dk), rotation=34, ha="right", fontsize=7.8)
    ax.set_ylabel("DEV success rate (16000–16039)")
    ax.set_ylim(0, max(dv) * 1.34 + 0.02)
    FS.headline(ax, "DEV: portfolio ranking beats single-chunk fitting",
                "2 frozen DEV specs / 11 conditions / ONE evaluator / "
                "40 never-used seeds  ·  teal = CAP, blue = prior methods")
    FS.style_axes(ax)

    # --- B: blind ---------------------------------------------------------
    ax2 = fig.add_subplot(gs[0, 1])
    rates = [bl["conditions"][k]["success_rate"] for k in bk]
    lo = [bl["conditions"][k]["wilson95"][0] for k in bk]
    hi = [bl["conditions"][k]["wilson95"][1] for k in bk]
    ax2.bar(range(len(bk)), rates,
            color=[C["teal"] if k == frozen else
                   (C["slate"] if k in ("random", "DCF_TEACHER")
                    else C["blue2"]) for k in bk],
            width=0.56, zorder=2)
    ax2.errorbar(range(len(bk)), rates,
                 yerr=[[r - a for r, a in zip(rates, lo)],
                       [b - r for r, b in zip(rates, hi)]],
                 fmt="none", ecolor=C["dark"], elinewidth=1.2,
                 capsize=3.2, lw=1.1, zorder=3)
    ytop = max(0.78, max(hi) * 1.18)
    for i, k in enumerate(bk):
        ax2.text(i, min(ytop - 0.02, hi[i] + 0.022),
                 "%d/%d" % (bl["conditions"][k]["n_success"],
                            bl["conditions"][k]["n"]),
                 ha="center", fontsize=8.8, fontweight="bold")
    ax2.set_xticks(range(len(bk)))
    ax2.set_xticklabels(["FROZEN" if k == frozen else k.replace("_10_DRBH", "*")
                         for k in bk], rotation=30, ha="right", fontsize=8.0)
    ax2.set_ylabel("Success rate")
    ax2.set_ylim(0, ytop)
    FS.headline(ax2, "Sixth-block pre-registered blind test",
                "seeds 17000–17019, never used before  ·  Wilson 95% CI  ·  "
                "grey = random / privileged upper bound (not deployable)")
    FS.style_axes(ax2)

    # --- C: dwell prediction evidence ------------------------------------
    ax3 = fig.add_subplot(gs[1, 0])
    dd = bl["dwell_prediction_diagnostics"]
    capk = [k for k in bk if k in dd and dd[k].get(
        "mean_predicted_dwell") is not None]
    if not capk:
        capk = [k for k in dk if k in dev["dwell_prediction_diagnostics"]
                and dev["dwell_prediction_diagnostics"][k].get(
                    "mean_predicted_dwell") is not None]
        dd = dev["dwell_prediction_diagnostics"]
    x = np.arange(len(capk))
    pred = [dd[k]["mean_predicted_dwell"] for k in capk]
    real = [dd[k]["mean_realised_dwell"] for k in capk]
    ax3.bar(x - 0.19, pred, width=0.36, color=C["blue"],
            label="branch-predicted in-band dwell", zorder=2)
    ax3.bar(x + 0.19, real, width=0.36, color=C["teal"],
            label="realised in-band dwell", zorder=2)
    for i, k in enumerate(capk):
        r = dd[k].get("mean_pearson_r")
        if r is not None:
            ax3.text(i, max(pred[i], real[i]) + 0.012, "r=%.2f" % r,
                     ha="center", fontsize=8.6, fontweight="bold",
                     color=C["ink"])
    ax3.set_xticks(x)
    ax3.set_xticklabels(short(capk), rotation=18, ha="right", fontsize=8.6)
    ax3.set_ylabel("Fraction of steps inside [0.90, 0.95)")
    ax3.set_ylim(0, max(pred + real + [0.1]) * 1.36)
    ax3.legend(fontsize=8, loc="upper right", frameon=False)
    FS.headline(ax3, "Mechanism check: can the exact branch predict dwell?",
                "per executed segment, predicted vs realised  ·  "
                "SFC fix: reward error 0.24379 -> 0.00000")
    FS.style_axes(ax3)

    # --- D: acceptance rule ----------------------------------------------
    ax4 = fig.add_subplot(gs[1, 1])
    ax4.axis("off")
    key = "OCVC_10_DRBH"
    mc = bl["statistics"].get("mcnemar_" + key, {})
    bs = bl["statistics"].get("bootstrap_" + key, {})
    kf = bl["conditions"][frozen]["n_success"]
    ko = bl["conditions"][key]["n_success"]
    n = bl["n_seeds"]
    ci = bs.get("ci95", [float("nan"), float("nan")])
    checks = [
        ("rate >= 13/20", kf >= 13, "%d/%d" % (kf, n)),
        ("rate > OCVC", kf > ko, "%d/%d vs %d/%d" % (kf, n, ko, n)),
        ("McNemar p < 0.05",
         mc.get("p_exact_two_sided", 1.0) < 0.05,
         "p=%.6f" % mc.get("p_exact_two_sided", float("nan"))),
        ("bootstrap CI low > 0",
         bool(ci) and ci[0] > 0,
         "CI=[%+.4f, %+.4f]" % (ci[0], ci[1])),
    ]
    lines = []
    for i, (label, ok, val) in enumerate(checks):
        col = C["teal"] if ok else C["red"]
        ax4.text(0.03, 0.90 - i * 0.155, ("PASS  " if ok else "FAIL  ") + label,
                 fontsize=11.5, fontweight="bold", color=col,
                 transform=ax4.transAxes)
        ax4.text(0.98, 0.90 - i * 0.155, val, fontsize=10.5,
                 ha="right", color=C["ink"], transform=ax4.transAxes)
    verdict = all(ok for _, ok, _ in checks)
    ax4.text(0.03, 0.20,
             ("CONFIRMED improvement" if verdict
              else "NOT confirmed — negative result retained verbatim"),
             fontsize=12.2, fontweight="bold",
             color=C["teal"] if verdict else C["red"],
             transform=ax4.transAxes)
    ax4.text(0.03, 0.105,
             "four clauses declared BEFORE any confirmation episode; "
             "no threshold relaxed, no seed block merged, no re-test",
             fontsize=9.0, color=C["sub"], transform=ax4.transAxes)
    ax4.text(0.03, 0.03,
             "delta mean max reward = %+.4f  ·  teacher is background only"
             % bs.get("delta", float("nan")),
             fontsize=9.2, color=C["ink"], transform=ax4.transAxes)
    ax4.set_title("Pre-declared acceptance rule (v3.13)",
                  fontsize=12, fontweight="bold", color=C["ink"],
                  loc="left", pad=8)

    fig.text(0.012, 0.958,
             "PJ7 · v3.13 CAP / counterfactual action portfolio",
             fontsize=9, color=C["blue"], fontweight="bold", va="top")
    fig.text(0.982, 0.958,
             "holdout-6 single confirmation run  /  holdout-1..5 reported "
             "unchanged, never merged",
             fontsize=9, color=C["sub"], ha="right", va="top")
    FS.save(fig, args.out, pad=0.11)
    print("[fig-v313] wrote", args.out, flush=True)


if __name__ == "__main__":
    main()
