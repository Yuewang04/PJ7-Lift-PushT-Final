#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""374 - v3.46 AUDIT-IMPLEMENTATION CORRECTION DISCLOSURE.  ZERO episodes.

WHAT HAPPENED
  The FIRST run of 371_v346_audit.py (stage 6 of the delivery chain)
  reported 67/70 all_pass False and stopped the chain before 118 / archive
  / 372.  Three DELIVERY-integrity checks failed.  All three were traced to
  bugs in the NEWLY WRITTEN audit script itself, NOT to any evidence defect:

  1. "historical numbers preserved in report"
     The audit looked for the literal "教师 90%", but the report uses
     Markdown inline code: "教师 `90%`".  The other four phrases were
     present.  Fix: normalize backticks before the (unchanged) five-phrase
     check -- semantically identical, still requires every phrase.

  2. "deck footers use /61 on >= 59 slides"
     The audit used the substring "/61", but every footer is formatted
     "10 / 61" WITH spaces.  Only ONE slide matched the substring; the
     real deck has 60 footers, all with denominator 61.  Fix: use the
     same strict regex as deck_check(), requiring a real "NN / 61"
     footer -- this is STRICTER, not weaker.

  3. "deck embeds >= 55 image assets"
     The "55" was a guessed threshold that matched neither deck:
       v3.45 59-page deck (read from pj7_v321_final.tgz) = 51 PNG assets
       v3.46 61-page deck                               = 53 PNG assets
     i.e. exactly +2 for the two new image pages, NO image was lost.
     Fix: require >= 51 AND add a NEW check that pages 60/61 each embed
     one 300 DPI PNG.  Net number of checks increases; nothing is relaxed
     on the scientific side.

  372_v346_final_gate.py had the SAME two deck-check bugs, corrected in
  the same way (its run had not happened yet).

WHAT WAS NOT CHANGED (hard-asserted below)
  v346_verdict.json / v346_tbf_preregistration.json bytes, published
  OFF/ON counts, delta, p, 95% CI, C1-C5, Tier, statistics, seed pools,
  blind paired rows, historical numbers, confirmation set.  NO scientific
  criterion, NO Tier rule, NO threshold on any EFFECT criterion was
  edited.  This is a delivery-integrity implementation fix, disclosed
  BEFORE the corrected audit is re-run and BEFORE the final archive.

ORDER ON THE RESUMED CHAIN (--skip-written --from 6)
  374 -> 371 -> 118 -> archive #1 -> 372 -> archive #2 -> final md5.
  373 / 368 / 369 already ran and are deliberately NOT re-run.
"""
import datetime
import hashlib
import html
import io
import json
import os
import re
import zipfile

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v346_audit_correction.json")
FROZEN_VERDICT_SHA256 = (
    "2b6b10454ee6466bd686bbe3f4b3a3fb9fc70081ac656b190e26bd6523a597dc")
FROZEN_PREREG_SHA256 = (
    "276bd062386fc9f08867459758994f21733fafbba9449d4ba6d597047267069b")
FAILED_NAMES = (
    "historical numbers preserved in report",
    "deck footers use /61 on >= 59 slides",
    "deck embeds >= 55 image assets",
)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def main():
    vp = os.path.join(PDIR, "v346_verdict.json")
    pp = os.path.join(PDIR, "v346_tbf_preregistration.json")
    assert sha(vp) == FROZEN_VERDICT_SHA256, "verdict bytes changed"
    assert sha(pp) == FROZEN_PREREG_SHA256, "prereg bytes changed"
    V = J("v346_verdict.json")
    P, CR = V["primary"], V["criteria"]
    assert CR["tier"] == "TIER-3 NEGATIVE (2/5)" and CR["n_pass"] == 2
    assert P["delta"] == 0.025 and P["off_success"] == 55 \
        and P["on_success"] == 57 and P["N"] == 80
    assert P["mcnemar_exact_two_sided_p"] == 0.86005007
    assert P["delta_ci_95"] == [-0.122051, 0.167248]
    assert V["episodes_run_by_this_script"] == 0

    # ---- the failing audit really existed, with exactly 3 failures ----
    au = J("v346_audit.json")
    assert au["all_pass"] is False and au["episodes_run"] == 0
    failed = [c["check"] for c in au["checks"] if not c["passed"]]
    assert sorted(failed) == sorted(FAILED_NAMES), failed
    assert len(failed) == 3

    # ---- factual deck state: no evidence defect ----
    deck = os.path.join(ROOT, "05_report", "PJ7_v3_Pre_CAC.pptx")
    z = zipfile.ZipFile(deck)
    ns = [n for n in z.namelist()
          if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
    imgs = [n for n in z.namelist()
            if re.fullmatch(r"ppt/slides/media/image\d+\.png", n)]
    foot = 0
    for n in ns:
        ts = [html.unescape(s) for s in re.findall(
            r"<a:t>(.*?)</a:t>",
            z.read(n).decode("utf-8", "ignore"), re.S)]
        if any(re.fullmatch(r"\d{1,2}\s+/\s+61", s.strip()) for s in ts):
            foot += 1
    from PIL import Image
    new_pages = {}
    for pg in (60, 61):
        rel = "ppt/slides/_rels/slide%d.xml.rels" % pg
        tgt = [t for t in re.findall(
            r'Target="([^"]+)"',
            z.read(rel).decode("utf-8", "ignore")) if "media/" in t]
        assert len(tgt) == 1 and tgt[0].lower().endswith(".png"), tgt
        im = Image.open(io.BytesIO(z.read("ppt/slides/" + tgt[0])))
        new_pages["slide%d" % pg] = dict(
            size=list(im.size),
            dpi=float(im.info.get("dpi", (0, 0))[0]))
        assert im.size[0] >= 3000
        assert abs(new_pages["slide%d" % pg]["dpi"] - 300.0) < 0.5
    deck_facts = dict(slides=len(ns), footers_nn_over_61=foot,
                      png_assets=len(imgs), new_pages=new_pages,
                      v345_png_assets=51,
                      note="61-page deck = 51 old PNG + 2 new image pages; "
                           "no image lost")
    assert deck_facts["slides"] == 61 and foot >= 59 and len(imgs) == 53

    # ---- report: all five historical phrases ARE present ----
    rep = open(os.path.join(ROOT, "05_report",
                            "PJ7_FINAL_REPORT_v321.md"),
               encoding="utf-8").read()
    plain = rep.replace("`", "")
    phrases = ("45/60 = 75%", "17/20", "p=0.012939",
               "Tier 1", "教师 90%")
    assert all(s in plain for s in phrases)
    assert "教师 90%" not in rep, "raw literal absent only due to backticks"

    # ---- corrected audit / gate scripts carry the STRICTER checks ----
    a371 = open(os.path.join(SDIR, "371_v346_audit.py"),
                encoding="utf-8").read()
    a372 = open(os.path.join(SDIR, "372_v346_final_gate.py"),
                encoding="utf-8").read()
    for name, t in (("371", a371), ("372", a372)):
        assert 're.fullmatch(r"\\d{1,2}\\s+/\\s+61"' in t, \
            name + " missing strict footer regex"
        assert 'if any("/61" in s for s in ts)' not in t, \
            name + " still has the buggy substring footer check"
        assert ">= 51 image assets" in t, name + " image threshold not fixed"
        assert "pages 60/61 each embed one 300 DPI PNG" in t, \
            name + " missing new strict 300 DPI page check"
    assert 'rep.replace("`", "")' in a371, "371 backtick normalization missing"

    out = dict(
        version="v3.46",
        kind="AUDIT_IMPLEMENTATION_CORRECTION_DISCLOSURE",
        created_utc=datetime.datetime.now(
            datetime.timezone.utc).isoformat(),
        episodes_run=0,
        script="scripts/374_v346_audit_correction.py",
        first_audit=dict(n_pass=au["n_pass"], n_checks=au["n_checks"],
                         all_pass=False, failed_checks=failed),
        failed_check_count=3,
        root_causes=[
            "literal '教师 90%' vs Markdown inline code '教师 `90%`' -> "
            "normalize backticks; the five required phrases are unchanged",
            "substring '/61' vs real footer '10 / 61' (spaces) -> strict "
            "regex fullmatch on 'NN / 61' (stricter, not weaker)",
            "guessed '>= 55' PNG assets matched neither deck: v3.45 had "
            "51, v3.46 has 53 (+2 new pages) -> require >= 51 AND add a "
            "new check that pages 60/61 each embed one 300 DPI PNG",
        ],
        corrected_scripts=["scripts/371_v346_audit.py",
                           "scripts/372_v346_final_gate.py"],
        deck_facts=deck_facts,
        report_historical_phrases=list(phrases),
        published_tier=CR["tier"],
        published_delta=P["delta"],
        published_mcnemar_p=P["mcnemar_exact_two_sided_p"],
        published_ci95=P["delta_ci_95"],
        published_criteria=CR["results"],
        frozen_verdict_sha256=FROZEN_VERDICT_SHA256,
        frozen_preregistration_sha256=FROZEN_PREREG_SHA256,
        unchanged=dict(
            verdict_bytes=True, preregistration_bytes=True,
            criteria_C1_C5=True, tier_rule=True, tier=True,
            statistics=True, seed_pools=True, blind_paired_rows=True,
            historical_numbers=True, confirmation_set_untouched=True,
            no_seed_appended=True, no_blind_test_reused=True),
        honest_boundary=(
            "This corrects DELIVERY-INTEGRITY audit implementation bugs "
            "only. It changes no published result: the verdict remains "
            "TIER-3 NEGATIVE (2/5), delta +0.0250, p 0.86005007, 95% CI "
            "crossing 0. There is NO effect improvement. A green audit / "
            "matching md5 / high mechanism activation are NOT an effect "
            "improvement."),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("V346 AUDIT CORRECTION OK | first audit %d/%d | failed %d | "
          "deck %d slides / %d footers / %d PNGs | tier %s" %
          (au["n_pass"], au["n_checks"], len(failed),
           len(ns), foot, len(imgs), CR["tier"]))
    print("episodes_run: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
