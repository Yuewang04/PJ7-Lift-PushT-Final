#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""422 - v3.48 FIGURE LAYOUT REVISION 2 disclosure.  ZERO episodes.

421 (rev1) fixed the forest-plot labels overlapping the CI lines.  A second
mandatory HUMAN ViewImage review of the regenerated figure found TWO smaller
defects, both in fig_v3_v348_meta.png:

  (1) The zero reference line (axvline at x=0) ran vertically through the
      middle of its own annotation "Δ = 0", so at 300 DPI it could be
      misread as "Δ ≠ 0" -- a potentially misleading reading of the null
      line.  A white bbox now masks only the line behind the annotation.
  (2) The bottom-left Q / I² note was long enough to sit almost flush with
      the x-axis title, making the footer look crowded.  The note was
      shortened ("仅结构诊断，不能改 Tier") without dropping any number.

Both are presentation-only.  NO number, certificate, criterion, Tier,
statistic, seed, prediction, meta-analysis or narrative boundary changed.
413 was re-run once; all four figures remain 300 DPI.  episodes_run = 0.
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
OUT = os.path.join(PDIR, "v348_figure_revision2.json")
FIGS = ["fig_v3_v348_clc.png", "fig_v3_v348_meta.png",
        "ppt_v348a.png", "ppt_v348b.png"]


def main():
    assert not os.path.isfile(OUT), "revision2 already disclosed"
    assert os.path.isfile(os.path.join(PDIR, "v348_figure_correction.json")), \
        "rev1 disclosure (421) missing"
    src = io.open(SRC, encoding="utf-8").read()
    assert "LAYOUT FIX rev2 (422)" in src, "rev2 in-code disclosure missing"
    assert 'boxstyle="square,pad=0.2"' in src, "zero-label bbox missing"
    assert "仅结构诊断，不能改 Tier" in src, "footer shortening missing"
    assert "元分析仅结构诊断，不能改任何单轮 Tier" not in src, \
        "old long footer still present"
    assert "ax.set_xlim(-0.62, 0.20)" in src, "rev1 fix lost"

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
        certificate="v3.48 300 DPI figure layout revision 2 disclosure",
        created_utc=datetime.datetime.utcnow().isoformat() + "Z",
        episodes_run=0,
        episodes_run_by_this_script=0,
        prior_disclosure="06_pusht/v348_figure_correction.json (421, rev1: "
                         "forest labels no longer crossed by CI lines)",
        detection=dict(
            method="second mandatory HUMAN ViewImage review of the "
                   "regenerated full figure",
            defects=[
                "axvline(0) ran through the middle of the annotation "
                "'Δ = 0', which could be misread as 'Δ ≠ 0'",
                "bottom-left Q / I² note sat almost flush with the "
                "x-axis title, making the footer crowded",
            ],
            severity="presentation only; no number or verdict changed"),
        fix=dict(
            file="scripts/413_v348_figure.py (FIG 2 ONLY)",
            zero_label="white bbox masks the reference line behind "
                       "'Δ = 0'; the line itself is unchanged",
            footer="shortened to '仅结构诊断，不能改 Tier'; Q, df, I² and "
                   "the cross-zero flag are all retained",
            action="413 re-run once; all four figures regenerated at 300 DPI"),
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
    print("V348 FIGURE REVISION 2 DISCLOSED")
    print("  'Δ = 0' no longer struck through by the zero line")
    print("  footer shortened, all numbers kept")
    print("  4 figures regenerated, all 300 DPI | episodes_run 0")


if __name__ == "__main__":
    main()
