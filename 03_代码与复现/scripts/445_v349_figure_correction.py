#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""445 - v3.49 figure-correction disclosure.  ZERO episodes.

After the FIRST visual review of the four 300 DPI figures (440 rev0), two
wording issues were found.  Neither changed a number, a criterion, the Tier,
the pre-registration, the prediction or the attribution verdict -- both are
purely about preventing a READER from mis-reading a GENERIC honesty string
as THIS round's verdict.

  rev0 defect 1: the ppt_v349b / fig1 Panel D line
      "预测命中 = True（预测错了如实发布，不是提分）"
  could be mis-read as "the prediction was wrong" even though the frozen
  pre-blind prediction HIT.  Fixed to a CONDITIONAL string: when the
  prediction hits it now reads "预测正确 ≠ 效果提升"; when it misses it
  reads "预测错了如实发布".

  rev0 defect 2: the generic HARM boundary
      "p<0.05 且 Δ<0 = 统计显著变差 ..."
  was printed in red bold on the v3.49 verdict page, although THIS round
  has p=0.38331032 and C2 = False.  Fixed to prefix "本轮 C2 未通过；"
  whenever p >= 0.05, so the boundary cannot be mistaken for this round's
  verdict.  The unchanged boundary (v3.48's significant WORSENING) is still
  printed on the seven-round meta figure as a general rule.

This script is READ-ONLY with respect to all scientific certificates.  It
verifies the corrected source, the four regenerated 300 DPI figures, and
records the published verdict verbatim.  It does NOT re-run any episode,
does NOT re-run the blind test, and does NOT change any Tier or criterion.
"""
import os
import json
import glob
import hashlib
import datetime
from PIL import Image

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
SRC = os.path.join(ROOT, "scripts/440_v349_figure.py")
OUT = os.path.join(PDIR, "v349_figure_correction.json")
FIGS = ["fig_v3_v349_ibc.png", "fig_v3_v349_meta.png",
        "ppt_v349a.png", "ppt_v349b.png"]


def main():
    assert not os.path.isfile(OUT), "correction certificate already written"
    V = json.load(open(os.path.join(PDIR, "v349_verdict.json"),
                       encoding="utf-8"))
    pr, cr = V["primary"], V["criteria"]
    src = open(SRC, encoding="utf-8").read()
    assert "pred_line =" in src and "harm_line =" in src, \
        "corrected 440 source not deployed"
    assert "本轮 C2 未通过" in src, "conditional HARM prefix missing"
    assert "预测正确 ≠ 效果提升" in src, "conditional prediction text missing"
    assert "pred_line_short" in src, "ppt_v349b not corrected"

    figcheck = {}
    for f in FIGS:
        p = os.path.join(RDIR, f)
        assert os.path.isfile(p), "missing figure " + f
        im = Image.open(p)
        dpi = float(im.info.get("dpi", (0, 0))[0])
        assert abs(dpi - 300.0) < 0.5, (f, dpi)
        assert im.size[0] >= 3000, (f, im.size)
        assert os.path.getsize(p) > 60000, f
        figcheck[f] = dict(size=list(im.size), dpi=dpi,
                           bytes=os.path.getsize(p),
                           sha256=hashlib.sha256(
                               open(p, "rb").read()).hexdigest())

    # The published verdict is READ ONLY: record it verbatim, never edit it.
    published = dict(
        off_success=pr["off_success"], on_success=pr["on_success"],
        delta=pr["delta"], p=pr["mcnemar_exact_two_sided_p"],
        ci95=pr["delta_ci_95"], ci_crosses_zero=pr["ci_crosses_zero"],
        criteria=cr["results"], n_pass=cr["n_pass"], tier=cr["tier"],
        prediction_hit=V["prediction_check"]["prediction_hit"],
        attribution_hit=V["attribution_check"]["attribution_hit"])
    assert published["tier"].startswith("TIER-3")
    assert published["delta"] < 0, "narrative must not be spun"

    doc = dict(
        certificate="v3.49 IBC figure-correction disclosure (rev1)",
        created_utc=datetime.datetime.utcnow().isoformat() + "Z",
        episodes_run=0,
        episodes_run_by_this_script=0,
        revision="440 rev0 -> 440 rev1; 4 figures regenerated; "
                 "no blind re-run, no seed top-up, no criterion or Tier change",
        defects_found_by_manual_visual_review=[
            "prediction-hit page printed a generic 'predicted wrong' phrase",
            "generic significant-HARM boundary printed without noting this "
            "round has C2 = False and p >= 0.05"],
        fixes=[
            "conditional prediction string: hit -> '预测正确 ≠ 效果提升', "
            "miss -> '预测错了如实发布'",
            "conditional HARM string: p >= 0.05 -> prefix '本轮 C2 未通过；'; "
            "general boundary retained on the meta figure"],
        numbers_unchanged=True,
        criteria_unchanged=True,
        tier_unchanged=True,
        preregistration_unchanged=True,
        prediction_unchanged=True,
        attribution_verdict_unchanged=True,
        blind_test_re_run=False,
        published_verdict_read_only=published,
        verdict_certificate_sha256=hashlib.sha256(
            open(os.path.join(PDIR, "v349_verdict.json"),
                 "rb").read()).hexdigest(),
        corrected_source_sha256=hashlib.sha256(
            open(SRC, "rb").read()).hexdigest(),
        figures=figcheck,
        honest_boundary=(
            "Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升；"
            "p<0.05 且 Δ<0 = 统计显著变差，同样 ≠ 效果提升；"
            "本轮 Δ 为负且 C2 未通过，仍是 TIER-3 负面裁决，"
            "不是效果提升。图面措辞修正不等于结果变好。"),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V349 FIGURE CORRECTION (rev1) ===")
    print("2 wording defects disclosed | 4 figures regenerated & verified "
          "at 300 DPI")
    print("verdict READ ONLY: OFF %d/80 -> ON %d/80 | Δ %+.4f | p %.8f | "
          "%s" % (pr["off_success"], pr["on_success"], pr["delta"],
                  pr["mcnemar_exact_two_sided_p"], cr["tier"]))
    print("no blind re-run | no Tier/criterion change | episodes_run 0")
    print("->", OUT)


if __name__ == "__main__":
    main()
