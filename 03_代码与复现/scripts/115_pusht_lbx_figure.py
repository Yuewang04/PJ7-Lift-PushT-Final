#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""115 - v3.21 final figure, 300 DPI, JSON-driven, unified visual system.

Four panels:
  A  frozen 40-seed DEV: every condition + Wilson 95% CI.
  B  mechanism progression on the SAME 16-seed probe pool (read-only,
     each bar from its own frozen probe JSON).
  C  holdout-7 single pre-registered blind test + Wilson 95% CI.
  D  the four pre-declared acceptance clauses, PASS/FAIL verbatim.
"""
import os
import sys
import json
import glob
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


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def short(n):
    """Two-line horizontal labels: no rotated micro-text in delivery figs."""
    m = {"LBX_FULL": "LBX\nFULL", "LBX_D1": "LBX\nD1",
         "LBX_TEACHER": "TEACHER\n(priv.)",
         "LBX_FROZEN": "LBX\nFROZEN",
         "RHE_NOCLIFF": "RHE\nNOCLIFF",
         "UAP_ROTGAIN": "UAP\nROTGAIN",
         "OCVC_10_DRBH": "OCVC\n10_DRBH",
         "CAP_REFINE": "CAP\nREFINE",
         "DCF_VV": "DCF\nVV", "DR_BH": "DR\nBH",
         "SR_H40": "SR\nH40", "random": "random"}
    return m.get(n, n.replace("_", "\n", 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(
        RDIR, "fig_v3_v321.png"))
    args = ap.parse_args()

    dev = J("v321_dev_formal.json")
    blind_d = J("v321_holdout7_formal.json")
    pre = J("v321_holdout7_preregistration.json")

    fig, axes = plt.subplots(2, 2, figsize=(16.2, 8.9))
    fig.subplots_adjust(left=0.075, right=0.975, top=0.885,
                        bottom=0.145, wspace=0.24, hspace=0.50)
    FS.eyebrow(fig, "PJ7  /  v3.21  /  LBX DEPTH-2 LOOKAHEAD  "
                    "(frozen DEV + single pre-registered confirmation)")

    # ---- A : frozen 40-seed DEV -----------------------------------------
    ax = axes[0][0]
    order = dev["conditions_order"]
    names = [short(n) for n in order]
    rates = [dev["conditions"][n]["success_rate"] for n in order]
    ci = [wilson(dev["conditions"][n]["n_success"],
                 dev["conditions"][n]["n"]) for n in order]
    lo = [r - c[0] for r, c in zip(rates, ci)]
    hi = [c[1] - r for r, c in zip(rates, ci)]
    cols = [C["teal"] if n.startswith("LBX") and "TEACHER" not in n
            else C["dark"] if "TEACHER" in n
            else C["blue2"] if n.startswith("RHE")
            else C["slate"] for n in order]
    x = np.arange(len(order))
    ax.bar(x, rates, 0.62, color=cols, edgecolor="white", linewidth=1.2)
    ax.errorbar(x, rates, yerr=[lo, hi], fmt="none", ecolor=C["ink"],
                elinewidth=1.1, capsize=3, capthick=1.1)
    for i, (n, r) in enumerate(zip(order, rates)):
        ax.text(i, r + (hi[i] if hi[i] > 0 else 0) + 0.025,
                "%d/40" % dev["conditions"][n]["n_success"],
                ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(names, fontsize=8.2)
    ax.set_ylim(0, 1.18)
    ax.set_ylabel("success rate (Wilson 95% CI)")
    ax.set_title("A  Frozen 40-seed DEV (v321_dev_spec.json)", loc="left",
                 fontsize=12.5)
    ax.text(0.02, 0.98, "DEV is exploratory; only panel C is confirmatory",
            transform=ax.transAxes, ha="left", va="top", fontsize=8.5,
            color=C["sub"])
    FS.style_axes(ax)

    # ---- B : mechanism progression, SAME 16-seed pool ------------------
    ax = axes[0][1]
    probes = [
        ("v315_dev_formal.json", "SPEC", "UAP_ROTGAIN", "UAP (v3.15)"),
        ("v316_probe_ace_NOBOTH.json", "PROBE", None, "ACE_NOBOTH"),
        ("v317_probe_FULL.json", "PROBE", None, "RHE (v3.17)"),
        ("v319_probe_FULL.json", "PROBE", None, "BPE (v3.19)"),
        ("v318_probe_FIXED.json", "PROBE", None, "APB_FIXED"),
        ("v321_probe_FULL.json", "PROBE", None, "LBX (v3.21)"),
    ]
    labels, vals, ns, cc = [], [], [], []
    for fn, kind, cond, lab in probes:
        try:
            d = J(fn)
        except Exception:
            continue
        if kind == "SPEC":
            rows = [r for r in d["conditions"][cond]["rows"]
                    if int(r["seed"]) <= 18015]
            k = sum(1 for r in rows if r.get("success"))
            n = len(rows)
        else:
            k, n = d["n_success"], d["n"]
        labels.append(lab)
        vals.append(k / n if n else 0.0)
        ns.append((k, n))
        cc.append(C["teal"] if lab.startswith("LBX") else
                  C["blue2"] if lab.startswith("UAP") else C["slate"])
    x = np.arange(len(labels))
    ax.bar(x, vals, 0.6, color=cc, edgecolor="white", linewidth=1.2)
    for i, (k, n) in enumerate(ns):
        ax.text(i, vals[i] + 0.025, "%d/%d" % (k, n), ha="center",
                va="bottom", fontsize=9, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels([l.replace(" (", "\n(").replace("_", "\n", 1)
                        for l in labels], fontsize=8.2)
    ax.set_ylim(0, 1.18)
    ax.set_ylabel("success rate")
    ax.set_title("B  Mechanism progression, same 16 DEV seeds", loc="left",
                 fontsize=12.5)
    ax.text(0.02, 0.98, "All bars read from their own frozen JSON",
            transform=ax.transAxes, ha="left", va="top", fontsize=8.5,
            color=C["sub"])
    FS.style_axes(ax)

    # ---- C : blind confirmation -----------------------------------------
    ax = axes[1][0]
    bo = blind_d["conditions_order"]
    bn = [short(n) for n in bo]
    br = [blind_d["conditions"][n]["success_rate"] for n in bo]
    bci = [wilson(blind_d["conditions"][n]["n_success"],
                  blind_d["conditions"][n]["n"]) for n in bo]
    blo = [r - c[0] for r, c in zip(br, bci)]
    bhi = [c[1] - r for r, c in zip(br, bci)]
    bcols = [C["teal"] if n == "LBX_FROZEN" else
             C["dark"] if "TEACHER" in n else
             C["amber"] if n == "OCVC_10_DRBH" else C["slate"]
             for n in bo]
    x = np.arange(len(bo))
    ax.bar(x, br, 0.62, color=bcols, edgecolor="white", linewidth=1.2)
    ax.errorbar(x, br, yerr=[blo, bhi], fmt="none", ecolor=C["ink"],
                elinewidth=1.1, capsize=3, capthick=1.1)
    for i, n in enumerate(bo):
        ax.text(i, br[i] + bhi[i] + 0.025,
                "%d/20" % blind_d["conditions"][n]["n_success"],
                ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(bn, fontsize=8.2)
    ax.set_ylim(0, 1.18)
    ax.axhline(13 / 20, color=C["red"], linestyle="--", linewidth=1.2)
    ax.text(0.015, 0.965,
            "dashed line = pre-registered 13/20 gate; "
            "TEACHER is a privileged upper bound, excluded",
            transform=ax.transAxes, ha="left", va="top",
            fontsize=8.3, color=C["red"])
    ax.set_ylabel("success rate (Wilson 95% CI)")
    ax.set_title("C  Holdout-7: ONE pre-registered blind test", loc="left",
                 fontsize=12.5)
    FS.style_axes(ax)

    # ---- D : four clauses ------------------------------------------------
    ax = axes[1][1]
    ax.axis("off")
    st = blind_d.get("statistics", {})
    froz = blind_d.get("frozen_condition", {})
    fname = froz.get("name", "LBX_FROZEN")
    comp = "OCVC_10_DRBH"
    mc = st.get("mcnemar_" + comp, {})
    bs = st.get("bootstrap_" + comp, {})
    c1 = blind_d["conditions"][fname]["n_success"] >= 13
    c2 = (blind_d["conditions"][fname]["success_rate"] >
          blind_d["conditions"][comp]["success_rate"])
    p = mc.get("p_exact_two_sided", mc.get("p", 1.0))
    c3 = bool(p < 0.05)
    dlo = bs.get("ci95", [0, 0])[0] if isinstance(
        bs.get("ci95"), (list, tuple)) else 0.0
    c4 = bool(dlo > 0)
    checks = [
        ("1  success >= 13/20", c1,
         "%d/20" % blind_d["conditions"][fname]["n_success"]),
        ("2  strictly > OCVC in same block", c2,
         "%.3f vs %.3f" % (blind_d["conditions"][fname]["success_rate"],
                           blind_d["conditions"][comp]["success_rate"])),
        ("3  McNemar exact two-sided p < 0.05", c3, "p = %s" % p),
        ("4  paired-bootstrap CI lower > 0", c4, "lower = %s" % dlo),
    ]
    ax.set_title("D  Four pre-declared clauses (fixed BEFORE the run)",
                 loc="left", fontsize=12.5)
    for i, (txt, ok, val) in enumerate(checks):
        y = 0.80 - i * 0.19
        col = C["teal"] if ok else C["red"]
        ax.add_patch(plt.Rectangle((0.02, y - 0.055), 0.96, 0.135,
                                   facecolor=C["band"],
                                   edgecolor=C["border"], linewidth=0.9,
                                   transform=ax.transAxes))
        ax.text(0.05, y + 0.012, "PASS" if ok else "FAIL",
                transform=ax.transAxes, fontsize=11, fontweight="bold",
                color=col, va="center")
        ax.text(0.19, y + 0.012, txt, transform=ax.transAxes,
                fontsize=10, va="center", color=C["ink"])
        ax.text(0.95, y + 0.012, val, transform=ax.transAxes,
                fontsize=9.5, va="center", ha="right", color=C["sub"])
    n_pass = sum(1 for _, ok, _ in checks if ok)
    tier = ("Tier 1" if n_pass == 4 else
            "Tier 2 / 3 (negative)" if n_pass < 4 else "?")
    ax.text(0.5, 0.045,
            "%d / 4 clauses pass  ->  %s   |   no threshold relaxed, "
            "no group merged, teacher excluded" % (n_pass, tier),
            transform=ax.transAxes, ha="center", va="bottom", fontsize=9.5,
            fontweight="bold", color=C["teal"] if n_pass == 4 else C["red"],
            bbox=dict(facecolor="white", edgecolor=C["border"],
                      boxstyle="round,pad=0.4"))

    os.makedirs(RDIR, exist_ok=True)
    FS.save(fig, args.out)
    from PIL import Image
    im = Image.open(args.out)
    print("wrote", args.out, im.size, "px dpi", im.info.get("dpi"))
    print("DEV", [(n, dev["conditions"][n]["n_success"]) for n in order])
    print("BLIND", [(n, blind_d["conditions"][n]["n_success"]) for n in bo])
    print("clauses", [(t, ok, v) for t, ok, v in checks])


if __name__ == "__main__":
    main()
