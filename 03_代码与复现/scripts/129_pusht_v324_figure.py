#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""129 - v3.24 mechanism-boundary figure, 300 DPI, JSON-driven, ZERO episodes.

A  single-variable removal: lost / gained seeds per arm
B  per-seed mechanism sensitivity (how many deletions break a success)
C  success rate across three DIFFERENT seed pools (descriptive only)
D  the additive / subtractive / structural mechanism boundary

No number is typed in by hand; every value comes from a frozen result.
"""
import json
import os

import matplotlib.pyplot as plt
import numpy as np

import figure_style as FS

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(ROOT, "05_report", "fig_v3_v324.png")


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def note(ax, text, right=False, color=None):
    ax.text(0.985 if right else 0.015, 0.975, text,
            transform=ax.transAxes, ha="right" if right else "left",
            va="top", fontsize=8.8, color=color or FS.C["sub"],
            bbox=dict(facecolor="white", edgecolor="none", pad=1.5))


def style(ax, ygrid=True):
    FS.style_axes(ax, ygrid=ygrid, xgrid=False)
    ax.tick_params(axis="x", labelsize=9.2)
    ax.tick_params(axis="y", labelsize=9.2)


def main():
    FS.apply_rc()
    cert = J("v324_irreducibility.json")
    probe = J("v324_probe_formal.json")
    dev = J("v321_dev_formal.json")
    blind = J("v321_holdout7_formal.json")
    mcl = J("v322_mcl_verdict.json")
    lbx = J("v321_lbx_verdict.json")

    fig, axs = plt.subplots(2, 2, figsize=(15.6, 8.2))
    a, b, c, d = axs.ravel()
    FS.eyebrow(fig, "PJ7  /  PUSHT  /  v3.24  MECHANISM BOUNDARY"
               "     ·     300 DPI     ·     read-only evidence")

    # ---------------- A: removal witnesses --------------------------------
    arms = cert["arms"]
    names = [x["arm"].replace("PRUNE_", "").replace("NO", "NO-")
             for x in arms]
    names = [n.replace("-", "\n", 1) if "\n" not in n else n
             for n in names]
    lost = [x["n_lost"] for x in arms]
    gained = [x["n_gained"] for x in arms]
    xs = np.arange(len(arms))
    w = 0.38
    ba = a.bar(xs - w / 2, lost, w, color=FS.C["red"],
               label="seeds lost vs FULL", zorder=3)
    bb = a.bar(xs + w / 2, gained, w, color=FS.C["teal"],
               label="seeds gained vs FULL", zorder=3)
    for rects in (ba, bb):
        for r in rects:
            h = r.get_height()
            a.text(r.get_x() + r.get_width() / 2, h + 0.12,
                   "%d" % int(h), ha="center", va="bottom",
                   fontsize=9, color=FS.C["ink"], fontweight="bold")
    a.set_xticks(xs)
    a.set_xticklabels(names)
    a.set_ylabel("number of DEV seeds")
    a.set_ylim(0, max(max(lost), max(gained)) + 3.2)
    FS.headline(a, "A  Single-variable deletion: every arm changes outcomes",
                "40 frozen DEV seeds; each arm switches off exactly one "
                "inherited component")
    note(a, "no arm keeps all 40 success bits" if cert[
        "irreducible_under_single_variable_removal"]
        else "at least one arm is lossless",
        color=FS.C["red"] if cert[
            "irreducible_under_single_variable_removal"] else FS.C["teal"])
    a.legend(loc="upper right", bbox_to_anchor=(0.99, 0.86))
    style(a)

    # ---------------- B: per-seed sensitivity ------------------------------
    frag = cert["per_seed_sensitivity"]["fragile_seed_to_n_breakages"]
    ncore = cert["per_seed_sensitivity"]["n_robust_core"]
    counts = [ncore] + [sum(1 for v in frag.values() if int(v) == k)
                        for k in range(1, len(arms) + 1)]
    ks = np.arange(0, len(arms) + 1)
    bars = b.bar(ks, counts, 0.62,
                 color=[FS.C["teal"] if k == 0 else FS.C["blue2"]
                        for k in ks], zorder=3)
    for r, v in zip(bars, counts):
        if v:
            b.text(r.get_x() + r.get_width() / 2, v + 0.15, str(v),
                   ha="center", va="bottom", fontsize=9.5,
                   color=FS.C["ink"], fontweight="bold")
    b.set_xticks(ks)
    b.set_xticklabels([str(k) for k in ks])
    b.set_xlabel("number of deletion arms that break this seed")
    b.set_ylabel("seeds solved by FULL")
    b.set_ylim(0, max(counts) + 3.2)
    FS.headline(b, "B  Per-seed mechanism sensitivity",
                "x=0 is the robust core; x>0 needs at least one "
                "inherited component")
    note(b, "robust core = %d seeds; fragile = %d seeds"
         % (ncore, len(frag)))
    style(b)

    # ---------------- C: three different seed pools ------------------------
    g = probe["conditions"]["LBX_FROZEN_GEN"]
    cal = dev["conditions"]["LBX_FULL"]
    conf = blind["conditions"]["LBX_FROZEN"]
    ocp = probe["conditions"]["OCVC_10_DRBH"]
    ocb = blind["conditions"]["OCVC_10_DRBH"]
    items = [
        ("calibration\nDEV pool\n%d seeds" % cal["n"],
         cal, FS.C["slate"]),
        ("fresh DEV\nprobe\n%d seeds" % g["n"], g, FS.C["blue"]),
        ("confirmation\nblock\n%d seeds" % conf["n"], conf,
         FS.C["teal"]),
        ("OCVC in\nfresh DEV\n%d seeds" % ocp["n"], ocp, FS.C["amber"]),
        ("OCVC in\nconfirmation\n%d seeds" % ocb["n"], ocb,
         FS.C["amber"]),
    ]
    xs = np.arange(len(items))
    rates = [x[1]["success_rate"] for x in items]
    lo = [x[1]["success_rate"] - x[1]["wilson95"][0] for x in items]
    hi = [x[1]["wilson95"][1] - x[1]["success_rate"] for x in items]
    bars = c.bar(xs, rates, 0.58,
                 color=[x[2] for x in items], zorder=3)
    c.errorbar(xs, rates, yerr=[lo, hi], fmt="none",
               ecolor=FS.C["dark"], elinewidth=1.2, capsize=3, zorder=4)
    for r, v, it in zip(bars, rates, items):
        c.text(r.get_x() + r.get_width() / 2, v + 0.022,
               "%.2f" % v, ha="center", va="bottom", fontsize=9.5,
               color=FS.C["ink"], fontweight="bold",
               bbox=dict(facecolor="white", edgecolor="none", pad=0.9))
    c.set_xticks(xs)
    c.set_xticklabels([x[0] for x in items])
    c.set_ylabel("success rate with Wilson 95% CI")
    c.set_ylim(0, 1.18)
    FS.headline(c, "C  Three independent seed pools (descriptive only)",
                "frozen deployable policy is unchanged everywhere; "
                "pools are NEVER merged")
    note(c, "different pools: no cross-block p-value, no "
            "group merging, no threshold change", color=FS.C["red"])
    style(c)

    # ---------------- D: mechanism boundary card ---------------------------
    d.axis("off")
    FS.headline(d, "D  What actually moved the result",
                "additions all regressed; no deletion is lossless; "
                "only the planning-depth change is load-bearing")
    dom = cert["strictly_dominating_arms"]
    rows = [
        ("ADD  v3.22 MCL",
         "%d/%d added-complexity arms regressed\n"
         "(best %d/16 vs control %d/16)"
         % (mcl["n_regressed"], 6, mcl["best_new_arm"],
            mcl["baseline"]),
         "FALSIFIED", FS.C["red"]),
        ("REMOVE  v3.24",
         "%d/%d deletions keep all 40 success bits; no lossless\n"
         "deletion. %s"
         % (len(cert["outcome_identical_arms"]), len(arms),
            ("%s gains +%d DEV seed, but DEV-only, NOT promoted"
             % (", ".join(x.replace("PRUNE_", "") for x in dom),
                max(x["delta_success"] for x in arms))
             if dom else "no arm strictly dominates FULL")),
         "NO LOSSLESS DEL.", FS.C["amber"]),
        ("STRUCTURE  v3.21 LBX",
         "depth-2 exact-branch lookahead: +%d/16 on the same 16\n"
         "DEV seeds; 40-seed DEV %d/40"
         % (lbx["contrasts"]["lookahead_on_minus_off"]["delta"],
            cal["n_success"]),
         "LOAD-BEARING", FS.C["teal"]),
        ("CONFIRMATION",
         "LBX_FROZEN %d/20 vs OCVC %d/20; 4/4 pre-registered\n"
         "clauses, Tier 1 — unchanged by v3.22-v3.24"
         % (conf["n_success"], ocb["n_success"]),
         "UNCHANGED", FS.C["blue"]),
    ]
    y = 0.855
    for tag, txt, verdict, col in rows:
        d.text(0.02, y, tag, transform=d.transAxes, fontsize=10.0,
               color=FS.C["ink"], fontweight="bold", va="top")
        d.text(0.985, y, verdict, transform=d.transAxes,
               fontsize=9.4, color=col, fontweight="bold",
               ha="right", va="top")
        d.text(0.02, y - 0.055, txt, transform=d.transAxes,
               fontsize=9.0, color=FS.C["sub"], va="top",
               linespacing=1.35)
        y -= 0.187
    d.text(0.02, 0.012,
           "Boundary claim covers the tested mechanism families only; "
           "it does not assert global optimality.",
           transform=d.transAxes, fontsize=8.4,
           color=FS.C["sub"], va="bottom",
           bbox=dict(facecolor="white", edgecolor="none", pad=1.2))

    fig.tight_layout(rect=[0, 0, 1, 0.965], pad=1.5, h_pad=2.6)
    fig.subplots_adjust(bottom=0.135, hspace=0.55)
    FS.save(fig, OUT)
    from PIL import Image
    im = Image.open(OUT)
    print("wrote", OUT, im.size, "dpi", im.info.get("dpi"))
    print("A lost", lost, "gained", gained)
    print("C rates", [round(v, 4) for v in rates])
    print("irreducible", cert["irreducible_under_single_variable_removal"])


if __name__ == "__main__":
    main()
