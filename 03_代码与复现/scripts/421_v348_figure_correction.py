#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""421 - v3.48 FIGURE LAYOUT CORRECTION disclosure.  ZERO episodes.

During the mandatory human full-figure ViewImage review of the four 300 DPI
figures, `fig_v3_v348_meta.png` (six-round forest plot) was found to have a
LAYOUT DEFECT: all six round labels AND the pooled label started at data
coordinate x = -0.305, i.e. INSIDE the data region, so every CI horizontal
line ran straight through its own label text.  Example: the string
"v3.43 piBMA  Δ-0.1375  p0.07076  TIER-3 NEGATIVE (1/5)" was struck
through by the blue CI line.  This violates the "no ugly / low-quality
figures" delivery rule even though no number was wrong.

FIX (FIG 2 of scripts/413_v348_figure.py ONLY):

  * xlim  -0.32..0.20  ->  -0.62..0.20   (dedicated left label column)
  * label x  -0.305    ->  -0.61         (six rows + pooled row)
  * explicit xticks [-0.3, -0.2, -0.1, 0.0, 0.1, 0.2], so x grid lines
    stay inside the data region and do not cross the label column
  * 413 re-run once; all four figures regenerated, still 300 DPI.

NO number, certificate, criterion, Tier, statistic, seed, prediction,
meta-analysis or narrative boundary changed.  No effect episode executed.

episodes_run = 0.
"""
import io
import os
import json
import hashlib
import datetime
from PIL import Image

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
REPDIR = os.path.join(ROOT, "05_report")
SRC = os.path.join(SDIR, "413_v348_figure.py")
OUT = os.path.join(PDIR, "v348_figure_correction.json")
FIGS = ["fig_v3_v348_clc.png", "fig_v3_v348_meta.png",
        "ppt_v348a.png", "ppt_v348b.png"]

REV0_LABEL_X = "ax.text(-0.305,"
FIX_LABEL_X = "ax.text(-0.61,"


def main():
    assert not os.path.isfile(OUT), "figure correction already disclosed"
    src = io.open(SRC, encoding="utf-8").read()
    # the deployed producer script must be the corrected one
    assert "ax.set_xlim(-0.62, 0.20)" in src, "xlim fix missing"
    assert "ax.set_xticks([-0.3, -0.2, -0.1, 0.0, 0.1, 0.2])" in src, \
        "xticks fix missing"
    assert src.count(FIX_LABEL_X) == 2, "expected 2 relocated labels"
    assert REV0_LABEL_X not in src, "old label coordinate still present"
    assert "LAYOUT FIX (421)" in src, "in-code disclosure missing"

    figs = {}
    for f in FIGS:
        p = os.path.join(REPDIR, f)
        assert os.path.isfile(p), "missing figure " + f
        im = Image.open(p)
        dpi = im.info.get("dpi", (0, 0))
        assert abs(float(dpi[0]) - 300) < 1.0 and \
            abs(float(dpi[1]) - 300) < 1.0, "not 300 DPI: " + f
        figs[f] = dict(
            width=int(im.size[0]), height=int(im.size[1]),
            dpi=[float(dpi[0]), float(dpi[1])],
            sha256=hashlib.sha256(open(p, "rb").read()).hexdigest())

    doc = dict(
        certificate="v3.48 300 DPI figure layout correction disclosure",
        created_utc=datetime.datetime.utcnow().isoformat() + "Z",
        episodes_run=0,
        episodes_run_by_this_script=0,
        detection=dict(
            method="mandatory HUMAN ViewImage review of the full figure "
                   "(not an automated check)",
            figure="fig_v3_v348_meta.png",
            defect="all six round labels and the pooled label started at "
                   "data x=-0.305, inside the data region; each CI "
                   "horizontal line ran through its own label text",
            severity="presentation only; no number, statistic, Tier or "
                     "certificate was wrong",
            rule_violated="no ugly / low-quality figures in the delivery"),
        fix=dict(
            file="scripts/413_v348_figure.py (FIG 2 ONLY)",
            xlim_before=[-0.32, 0.20], xlim_after=[-0.62, 0.20],
            label_x_before=-0.305, label_x_after=-0.61,
            xticks=[-0.3, -0.2, -0.1, 0.0, 0.1, 0.2],
            action="413 re-run once; all four figures regenerated at 300 DPI",
            other_panels_untouched=True),
        figures=figs,
        scientific_anchors_unchanged=dict(
            verdict="TIER-3 NEGATIVE (2/5)",
            delta=-0.1500,
            mcnemar_exact_two_sided_p=0.04277395,
            delta_ci_95=[-0.264491, -0.004531],
            pooled_delta=-0.045833,
            prediction_hit=False,
            certificates_edited=False,
            documents_edited=False,
            criteria_edited=False,
            seed_pools_edited=False,
            blind_results_edited=False,
            honest_boundary="Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升；"
                            "p<0.05 且 Δ<0 = 显著变差，不是提分"),
        compliance=dict(
            figure_revision_is_not_an_effect_improvement=True,
            human_review_performed=True,
            no_effect_episode_executed=True),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("V348 FIGURE CORRECTION DISCLOSED")
    print("  defect: forest labels overlapped CI lines (x=-0.305)")
    print("  fix: dedicated left label column x=-0.61, xlim -0.62..0.20")
    print("  4 figures regenerated, all 300 DPI | episodes_run 0")


if __name__ == "__main__":
    main()
