#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""446 - v3.49 figure revision 2 disclosure.  ZERO episodes.

Second manual visual review (following 445 rev1) found a LAYOUT defect in
panel B of fig_v3_v349_ibc.png: the right-aligned count label "26 轮" at
x=0.96 was partly covered by the 0.90-wide grey bar (bar ended at x=0.93),
so the "2" was illegible against the grey fill.

Fix (440 rev2 only): shorten the bar multiplier 0.90 -> 0.80 (bar now ends
at x=0.83) and give every count label a white bbox.  All four figures were
regenerated.  No number, criterion, Tier, seed, pre-registration, prediction
or attribution verdict changed.  No episode, no blind re-run.

445 rev1 certificate is retained verbatim (append-only evidence chain).
"""
import os
import json
import hashlib
import datetime
from PIL import Image

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
SRC = os.path.join(ROOT, "scripts/440_v349_figure.py")
OUT = os.path.join(PDIR, "v349_figure_revision2.json")
FIGS = ["fig_v3_v349_ibc.png", "fig_v3_v349_meta.png",
        "ppt_v349a.png", "ppt_v349b.png"]


def main():
    assert not os.path.isfile(OUT), "revision2 certificate already written"
    assert os.path.isfile(os.path.join(PDIR, "v349_figure_correction.json")), \
        "rev1 disclosure must exist first"
    V = json.load(open(os.path.join(PDIR, "v349_verdict.json"),
                       encoding="utf-8"))
    pr, cr = V["primary"], V["criteria"]
    src = open(SRC, encoding="utf-8").read()
    assert "0.80 * n / 26.0" in src, "rev2 bar fix not deployed"
    assert 'facecolor="white", edgecolor="none", pad=0.6' in src, \
        "rev2 label bbox not deployed"
    assert "本轮 C2 未通过" in src, "rev1 fixes must be preserved"

    figs = {}
    for f in FIGS:
        p = os.path.join(RDIR, f)
        im = Image.open(p)
        dpi = float(im.info.get("dpi", (0, 0))[0])
        assert abs(dpi - 300.0) < 0.5 and im.size[0] >= 3000, (f, dpi)
        figs[f] = dict(size=list(im.size), dpi=dpi,
                       sha256=hashlib.sha256(
                           open(p, "rb").read()).hexdigest())

    doc = dict(
        certificate="v3.49 IBC figure revision 2 (layout) disclosure",
        created_utc=datetime.datetime.utcnow().isoformat() + "Z",
        episodes_run=0,
        episodes_run_by_this_script=0,
        revision="440 rev1 -> 440 rev2; 4 figures regenerated",
        defect_found_by_manual_visual_review=(
            "panel B: right-aligned '26 轮' count label partly covered by "
            "the 0.90-wide grey bar; '2' illegible on grey fill"),
        fix=("bar multiplier 0.90 -> 0.80; white bbox behind all count "
             "labels; rev1 conditional honesty strings preserved"),
        rev1_certificate_retained_verbatim=True,
        numbers_unchanged=True, criteria_unchanged=True, tier_unchanged=True,
        preregistration_unchanged=True, blind_test_re_run=False,
        published_verdict_read_only=dict(
            off_success=pr["off_success"], on_success=pr["on_success"],
            delta=pr["delta"], p=pr["mcnemar_exact_two_sided_p"],
            ci95=pr["delta_ci_95"], criteria=cr["results"],
            n_pass=cr["n_pass"], tier=cr["tier"]),
        verdict_certificate_sha256=hashlib.sha256(
            open(os.path.join(PDIR, "v349_verdict.json"),
                 "rb").read()).hexdigest(),
        corrected_source_sha256=hashlib.sha256(
            open(SRC, "rb").read()).hexdigest(),
        figures=figs,
        honest_boundary=(
            "图面排版修正不等于结果变好。Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ "
            "效果提升；本轮 Δ 为负且 C2 未通过，仍是 TIER-3 负面裁决。"),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V349 FIGURE REVISION 2 (LAYOUT) ===")
    print("panel B count-label overlap fixed | 4 figures regenerated "
          "at 300 DPI")
    print("rev1 certificate retained | verdict READ ONLY:", cr["tier"],
          "| Δ %+.4f | p %.8f" % (pr["delta"],
                                  pr["mcnemar_exact_two_sided_p"]))
    print("no episode / no blind re-run / no Tier change | ->", OUT)


if __name__ == "__main__":
    main()
