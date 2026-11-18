"""v3.29 TSA -- 300 DPI four-panel report figure.

Layout deliberately avoids the defects found in earlier rounds:
  * no FS.eyebrow (it collided with FS.headline subtitles)
  * numeric labels INSIDE bars in white bold (error-bar caps cannot pierce)
  * short titles, no rotated captions, no annotations on data points
  * two bottom verdict lines inside a reserved rect
"""

import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figure_style as FS

HERE = os.path.dirname(os.path.abspath(__file__))
PDIR = os.path.join(HERE, "06_pusht") if os.path.isdir(
    os.path.join(HERE, "06_pusht")) else "/personal/wy/13_PJ7_Lift_ACT/06_pusht"
OUT_DIR = (os.path.join(HERE, "05_report") if os.path.isdir(
    os.path.join(HERE, "05_report"))
    else "/personal/wy/13_PJ7_Lift_ACT/05_report")

FS.apply_rc()


def jload(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def inside(ax, bars, values, fmt="%d", size=10.5):
    """White bold labels INSIDE bars: error-bar caps can never pierce them."""
    for b, v in zip(bars, values):
        ax.text(b.get_x() + b.get_width() / 2,
                max(float(v) * 0.46, 3.0),
                fmt % v, ha="center", va="center",
                fontsize=size, color="white", fontweight="bold", zorder=7)


def note(ax, text):
    ax.text(0.015, 0.965, text, transform=ax.transAxes,
            ha="left", va="top", fontsize=8.6, color=FS.C["sub"],
            bbox=dict(facecolor="white", edgecolor="none", pad=1.2))


def main():
    v = jload("v329_tsa_verdict.json")
    B, P = v["blocks"], v["confirmatory_pooled"]
    M, D = v["mechanism_evidence"], v["dose_response"]

    fig, axs = plt.subplots(2, 2, figsize=(15.6, 8.8))
    a, b, c, d = axs.ravel()

    # ---- A  confirmatory main comparison ---------------------------------
    groups = ["BLOCK-A\n40 seeds", "BLOCK-B\n40 seeds", "pooled A+B\n80 seeds"]
    off = [100 * B["A"]["A_OFF"]["n_success"] / 40,
           100 * B["B"]["B_OFF"]["n_success"] / 40,
           100 * P["off_rate"]]
    tsa = [100 * B["A"]["A_TSA_K5"]["n_success"] / 40,
           100 * B["B"]["B_TSA_K5"]["n_success"] / 40,
           100 * P["tsa_rate"]]
    ci_off = [100 * B["A"]["A_OFF"]["wilson95"][1] - off[0],
              100 * B["B"]["B_OFF"]["wilson95"][1] - off[1],
              100 * P["off_wilson95"][1] - off[2]]
    ci_tsa = [100 * B["A"]["A_TSA_K5"]["wilson95"][1] - tsa[0],
              100 * B["B"]["B_TSA_K5"]["wilson95"][1] - tsa[1],
              100 * P["tsa_wilson95"][1] - tsa[2]]
    x = np.arange(3)
    w = 0.34
    r1 = a.bar(x - w / 2, off, w, color=FS.C["slate"], zorder=3,
               yerr=ci_off, error_kw=dict(ecolor=FS.C["dark"],
                                          elinewidth=1.1, capsize=3))
    r2 = a.bar(x + w / 2, tsa, w, color=FS.C["blue"], zorder=3,
               yerr=ci_tsa, error_kw=dict(ecolor=FS.C["blue2"],
                                          elinewidth=1.1, capsize=3))
    inside(a, r1, off, "%.0f%%")
    inside(a, r2, tsa, "%.0f%%")
    a.set_xticks(x)
    a.set_xticklabels(groups)
    a.set_ylim(0, 108)
    a.set_ylabel("success rate  (%)   ·   Wilson 95% CI")
    a.legend([r1[0], r2[0]], ["OFF  (frozen 110)", "TSA  (K=5)"],
             loc="upper right", fontsize=9.0, ncol=1)
    FS.headline(a, "A  Pre-registered confirmatory comparison",
                "K=5 fixed before any episode  ·  two independent 40-seed "
                "blocks  ·  OFF uses the byte-frozen controller")
    FS.style_axes(a)

    # ---- B  mechanism: entering the 0.90 band ----------------------------
    keys = ["A", "B"]
    xb = np.arange(2)
    ent_off = [M[k]["off_reached_090"] for k in keys]
    ent_tsa = [M[k]["tsa_reached_090"] for k in keys]
    rb1 = b.bar(xb - w / 2, ent_off, w, color=FS.C["slate"], zorder=3)
    rb2 = b.bar(xb + w / 2, ent_tsa, w, color=FS.C["teal"], zorder=3)
    inside(b, rb1, ent_off, "%d")
    inside(b, rb2, ent_tsa, "%d")
    b.set_xticks(xb)
    b.set_xticklabels(["BLOCK-A", "BLOCK-B"])
    b.set_ylim(0, 46)
    b.set_ylabel("episodes that EVER reached 0.90   (of 40)")
    b.legend([rb1[0], rb2[0]], ["OFF", "TSA K=5"],
             loc="upper right", fontsize=9.0)
    FS.headline(b, "B  Mechanism: the band-entry bottleneck",
                "the hypothesis is about ENTERING the 0.90 band, "
                "not about holding inside it  ·  descriptive only")
    FS.style_axes(b)

    # ---- C  exploratory dose-response + drift certificate ----------------
    ks = D["arms"]
    vals = [q[1] for q in ks]
    labs = [q[0] for q in ks]
    xc = np.arange(len(ks))
    cols = [FS.C["slate"], FS.C["blue2"], FS.C["blue"]]
    rc = c.bar(xc, vals, 0.56, color=cols, zorder=3)
    inside(c, rc, vals, "%d")
    c.plot(xc, vals, color=FS.C["amber"], lw=1.8, marker="o",
           ms=5.5, zorder=5, alpha=0.9)
    c.set_xticks(xc)
    c.set_xticklabels(labs)
    c.set_ylim(0, 46)
    c.set_ylabel("successes on BLOCK-C   (of 40)")
    FS.headline(c, "C  Dose-response (DECLARED exploratory)",
                "BLOCK-C only  ·  never used to select K or to rescue "
                "the confirmatory verdict")
    note(c, "K=1 drift certificate: %d/%d bit mismatch = %d"
         % (v["implementation_drift_certificate"]["n_pairs"],
            v["implementation_drift_certificate"]["n_pairs"],
            v["implementation_drift_certificate"]["success_bit_mismatch"]))
    FS.style_axes(c)

    # ---- D  frozen decision clauses --------------------------------------
    cl = v["criteria"]
    names = ["C1 pooled +4", "C2 both layers", "C3 net + p<.05",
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
    FS.headline(d, "D  Four frozen clauses  ·  %d/4" % v["n_pass"],
                "ALL FOUR required for a SUPPORT label  ·  "
                "published whatever the sign")
    for side in ("left", "bottom", "top", "right"):
        d.spines[side].set_visible(False)

    fig.suptitle("v3.29 TSA  ·  perception-layer intervention  ·  "
                 "the first test of the visual-angle estimator",
                 fontsize=15.5, fontweight="bold", color=FS.C["ink"],
                 x=0.012, ha="left", y=0.982)
    fig.tight_layout(rect=[0.012, 0.135, 0.99, 0.925], pad=1.1)
    boot = P["stratified_paired_bootstrap"]
    fig.text(0.5, 0.080,
             "OFF %d/80  ->  TSA(K=5) %d/80   (%+.1f pp)   ·   "
             "McNemar p = %.6f   ·   bootstrap 95%% CI [%+.4f, %+.4f]"
             % (P["off_n_success"], P["tsa_n_success"],
                100 * P["delta"], P["mcnemar_exact_p"],
                boot["ci95"][0], boot["ci95"][1]),
             ha="center", va="center", fontsize=12.6,
             color=FS.C["blue"], fontweight="bold")
    fig.text(0.5, 0.038,
             "VERDICT  %s   ·   K=1 drift mismatch = %d   ·   "
             "primary 17/20 vs 7/20 and v3.28 pooled 45/60 UNCHANGED"
             % (v["verdict"],
                v["implementation_drift_certificate"]["success_bit_mismatch"]),
             ha="center", va="center", fontsize=12.2,
             color=FS.C["teal"] if v["n_pass"] == 4 else FS.C["amber"],
             fontweight="bold")

    out = os.path.join(OUT_DIR, "fig_v3_v329_tsa.png")
    FS.save(fig, out)
    print("wrote", out)
    return out


def ppt_asset(v, out):
    """Single-panel, large-type version for the deck."""
    B, P = v["blocks"], v["confirmatory_pooled"]
    fig, ax = plt.subplots(figsize=(13.2, 6.4))
    groups = ["BLOCK-A  (40)", "BLOCK-B  (40)", "POOLED  (80)"]
    off = [100 * B["A"]["A_OFF"]["n_success"] / 40,
           100 * B["B"]["B_OFF"]["n_success"] / 40,
           100 * P["off_rate"]]
    tsa = [100 * B["A"]["A_TSA_K5"]["n_success"] / 40,
           100 * B["B"]["B_TSA_K5"]["n_success"] / 40,
           100 * P["tsa_rate"]]
    x = np.arange(3)
    w = 0.36
    r1 = ax.bar(x - w / 2, off, w, color=FS.C["slate"], zorder=3)
    r2 = ax.bar(x + w / 2, tsa, w, color=FS.C["blue"], zorder=3)
    inside(ax, r1, off, "%.0f%%", 17)
    inside(ax, r2, tsa, "%.0f%%", 17)
    ax.set_xticks(x)
    ax.set_xticklabels(groups, fontsize=15)
    ax.set_ylim(0, 108)
    ax.set_ylabel("success rate (%)", fontsize=14)
    ax.tick_params(axis="y", labelsize=12)
    ax.legend([r1[0], r2[0]], ["OFF  frozen 110", "TSA  K=5"],
              loc="upper right", fontsize=14)
    ax.set_title("v3.29 TSA  ·  pre-registered perception-layer test",
                 fontsize=20, color=FS.C["ink"], fontweight="bold",
                 pad=14, loc="left")
    FS.style_axes(ax)
    fig.tight_layout(rect=[0, 0.155, 1, 1], pad=1.0)
    boot = P["stratified_paired_bootstrap"]
    fig.text(0.5, 0.098,
             "OFF %d/80  ->  TSA %d/80   ·   McNemar p = %.6f   ·   "
             "bootstrap CI [%+.4f, %+.4f]"
             % (P["off_n_success"], P["tsa_n_success"],
                P["mcnemar_exact_p"], boot["ci95"][0], boot["ci95"][1]),
             ha="center", va="center", fontsize=15,
             color=FS.C["blue"], fontweight="bold")
    fig.text(0.5, 0.043,
             "VERDICT  %s   ·   K=1 drift mismatch = %d   ·   "
             "primary Tier 1 unchanged"
             % (v["verdict"],
                v["implementation_drift_certificate"]["success_bit_mismatch"]),
             ha="center", va="center", fontsize=14.5,
             color=FS.C["teal"] if v["n_pass"] == 4 else FS.C["amber"],
             fontweight="bold")
    FS.save(fig, out)
    print("wrote", out)


if __name__ == "__main__":
    v = jload("v329_tsa_verdict.json")
    main()
    ppt_asset(v, os.path.join(OUT_DIR, "ppt_tsa.png"))
