#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""394 - v3.47 AUDIT-IMPLEMENTATION INCIDENT disclosure + correction. ZERO episodes.

The first full-chain run of 392_v347_audit.py reported

    V347 AUDIT 93/96 all_pass False

with exactly three failed checks:

  1. a0 byte hash reproduces
  2. honest boundary: compliance is not a result
  3. deck contains the honest Δ-sign boundary

This script records, BEFORE any corrected audit is run, the exact failing
state and the adjudication of each failure.  All three are defects in the
AUDIT SCRIPT / its TEXT-EXTRACTION REGEX, not in the science and not in the
deck:

  1. 381_v347_fit_prior.py stores a0_sha256 = sha256(unrounded float64 array
     bytes) but writes a0 into the JSON rounded to 8 decimals.  The audit
     hashed the ROUNDED JSON vector, which can never reproduce that hash.
     The corrected check RE-DERIVES a0 from the 80 raw TRAIN rows
     (mean -> normalise -> round8) and verifies BOTH the published round8
     vector element-wise AND the published unrounded-array sha256.  This is
     STRICTER (a genuine independent recomputation), not a relaxation.

  2. The verdict's honest_boundary is
       "Delta sign is NOT a verdict: Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升.
        Meta-analysis is descriptive and cannot change any Tier."
     The audit searched only for the English phrase
     "NOT an effect improvement", which this verdict does not use.  The
     corrected check requires the FULL semantic boundary verbatim (or the
     equivalent English phrase).  No commitment was missing.

  3. slidep emits BOTH <a:t> and <a:t xml:space="preserve"> runs.  The audit's
     regex "<a:t>(.*?)</a:t>" silently skipped 74 preserve-runs on slide 62
     alone, so the extracted text looked truncated.  The deck XML was ALWAYS
     complete: 181 tags / 181 runs on slide 62, with
     "Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升" present verbatim.  The corrected
     extraction uses "<a:t\\b[^>]*>(.*?)</a:t>" AND asserts tag/run count
     equality, which makes the spin-phrase check STRICTER.  THE DECK IS NOT
     REBUILT AND NOT MODIFIED; its md5 stays
     a028a4310492caeab6f18ca784f5f9e0.

HARD RED LINES (asserted below, never relaxed):
  - ZERO episodes are run by this script.
  - The published verdict, pre-registration, C1-C5, Tier rule, statistic,
    seed pools, a0, derived runner, blind result files and honesty policy
    are all UNCHANGED and byte-verified against their frozen hashes.
  - A 100% green audit, a matching archive md5, mechanism activation, the
    five-round meta-analysis and a correct pre-blind forecast are ALL NOT an
    effect improvement.  The published Tier remains TIER-3 NEGATIVE (4/5).

Idempotent: if the certificate already exists, this script RE-VALIDATES it
(self-sha + scientific anchors) and exits 0 without rewriting, so it is safe
at the head of a resumed delivery chain.
"""
import datetime
import glob
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
RDIR = os.path.join(ROOT, "05_report")
OUT = os.path.join(PDIR, "v347_audit_correction.json")
FROZEN_SHA = "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170"
DECK_MD5_EXPECTED = "a028a4310492caeab6f18ca784f5f9e0"

FAILED_EXPECTED = [
    "a0 byte hash reproduces",
    "honest boundary: compliance is not a result",
    "deck contains the honest Δ-sign boundary",
]


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def canon_sha(d):
    b = dict(d)
    b.pop("content_self_sha256", None)
    return hashlib.sha256(json.dumps(
        b, ensure_ascii=False, sort_keys=True,
        separators=(",", ":")).encode("utf-8")).hexdigest()


# ---------------------------------------------------- scientific anchors --
spec = J("v347_cep_preregistration.json")
V = J("v347_verdict.json")
pri = J("v347_cep_prior.json")
der = J("v347_runner_derivation.json")

sbody = dict(spec)
sbody.pop("content_self_sha256", None)
assert hashlib.sha256(json.dumps(
    sbody, ensure_ascii=False, sort_keys=True,
    separators=(",", ":")).encode("utf-8")).hexdigest() == \
    spec["content_self_sha256"], "pre-registration self-sha changed"
assert spec["episodes_run"] == 0
assert V["preregistration_file_sha256"] == \
    sha(os.path.join(PDIR, "v347_cep_preregistration.json"))
assert der["frozen_runner_sha256"] == FROZEN_SHA
assert sha(os.path.join(SDIR, "380_pusht_cep.py")) == \
    der["derived_runner_sha256"], "derived runner bytes changed"
assert V["episodes_run_by_this_script"] == 0
assert V["criteria"]["tier"] == "TIER-3 NEGATIVE (4/5)"
assert V["criteria"]["results"] == {
    "C1": True, "C2": False, "C3": True, "C4": True, "C5": True}
assert V["primary"]["N"] == 80
assert V["primary"]["off_success"] == 57
assert V["primary"]["on_success"] == 58
assert V["primary"]["delta"] == 0.0125
assert V["primary"]["mcnemar_exact_two_sided_p"] == 1.0
assert V["primary"]["delta_ci_95"] == [-0.055291, 0.070177]
assert spec["statistical_protocol"]["alpha"] == 0.05
assert spec["statistical_protocol"]["cal_permanently_excluded"] is True
assert spec["statistical_protocol"]["dev_is_descriptive_only"] is True
assert spec["statistical_protocol"]["n_blind_tests"] == 1
assert spec["criteria"]["n_checks"] == 5
assert "TIER-3 NEGATIVE" in spec["criteria"]["tier_rule"]
assert spec["seed_novelty"]["overlap"] == []
assert pri["train_outcomes_used_for_fitting"] is False
assert pri["frozen_before_any_cal_dev_blind_episode"] is True
assert len(glob.glob(os.path.join(PDIR, "v347_B?_*.json"))) == 4, \
    "blind result files changed (no seed append allowed)"
deck_md5 = md5(os.path.join(RDIR, "PJ7_v3_Pre_CAC.pptx"))
assert deck_md5 == DECK_MD5_EXPECTED, \
    "deck was rebuilt/modified; the incident is an audit bug, not a deck bug"

anchors = dict(
    pre_registration_file_sha256=sha(
        os.path.join(PDIR, "v347_cep_preregistration.json")),
    verdict_file_sha256=sha(os.path.join(PDIR, "v347_verdict.json")),
    derived_runner_file_sha256=sha(os.path.join(SDIR, "380_pusht_cep.py")),
    deck_file_md5=deck_md5,
    published_tier=V["criteria"]["tier"],
    published_delta=V["primary"]["delta"],
    published_mcnemar_p=V["primary"]["mcnemar_exact_two_sided_p"],
    published_ci95=V["primary"]["delta_ci_95"],
)


def revalidate(cert):
    assert cert.get("kind") == "V347_AUDIT_IMPLEMENTATION_CORRECTION"
    assert cert.get("episodes_run") == 0
    assert canon_sha(cert) == cert.get("content_self_sha256"), \
        "existing correction certificate self-sha mismatch"
    for k, v in anchors.items():
        # a corrected re-run of 392 changes v347_audit.json only; the frozen
        # verdict / prereg / runner / deck anchors MUST still match.
        assert cert["scientific_anchors"].get(k) == v, \
            ("scientific anchor changed", k)
    assert cert.get("scientific_anchors_unchanged") is True


# ------------------------------------------------------------- main --------
if os.path.isfile(OUT):
    existing = J("v347_audit_correction.json")
    revalidate(existing)
    print("=== V347 AUDIT CORRECTION ===")
    print("V347 AUDIT CORRECTION already present and re-validated "
          "(self-sha + scientific anchors unchanged)")
    print("episodes_run_by_this_script: 0")
    raise SystemExit(0)

# Fresh: the FAILING audit must still be on disk, unmodified.
failing = J("v347_audit.json")
assert failing.get("all_pass") is False, \
    "expected the 93/96 failing audit; refusing to fabricate an incident"
assert failing.get("n_pass") == 93 and failing.get("n_checks") == 96
failed_now = sorted(c["check"] for c in failing["checks"]
                    if not c["passed"])
assert failed_now == sorted(FAILED_EXPECTED), \
    ("unexpected failing check set", failed_now)
assert failing.get("episodes_run") == 0

cert = dict(
    version="v3.47",
    kind="V347_AUDIT_IMPLEMENTATION_CORRECTION",
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    episodes_run=0,
    episodes_run_by_this_script=0,
    script="scripts/394_v347_audit_correction.py",
    disclosure_timing=("BEFORE the corrected 392 audit is run; the failing "
                       "93/96 audit file is hashed below and left untouched "
                       "until 392 rewrites it"),
    failing_audit_file="06_pusht/v347_audit.json",
    failing_audit_sha256=sha(os.path.join(PDIR, "v347_audit.json")),
    failing_audit_n_pass=93,
    failing_audit_n_checks=96,
    failing_audit_all_pass=False,
    failed_checks=FAILED_EXPECTED,
    adjudication=[
        dict(
            check="a0 byte hash reproduces",
            classification="AUDIT-SCRIPT IMPLEMENTATION BUG",
            root_cause=("381_v347_fit_prior.py hashes the UNROUNDED float64 "
                        "array but writes a0 rounded to 8 decimals into the "
                        "JSON; hashing that rounded JSON vector can never "
                        "reproduce a0_sha256."),
            correction=("Re-derive a0 from the 80 raw TRAIN rows "
                        "(mean -> normalise -> round8); verify BOTH the "
                        "published round8 vector element-wise AND the "
                        "published unrounded-array sha256."),
            stricter_than_before=True,
            science_changed=False,
            deck_changed=False),
        dict(
            check="honest boundary: compliance is not a result",
            classification="AUDIT-SCRIPT IMPLEMENTATION BUG",
            root_cause=("The audit searched for the English phrase "
                        "'NOT an effect improvement'; the v3.47 verdict "
                        "states its boundary in Chinese+English: "
                        "'Delta sign is NOT a verdict: Δ 为正 ≠ 显著性 ≠ "
                        "Tier-1/2 ≠ 效果提升. Meta-analysis is descriptive "
                        "and cannot change any Tier.'"),
            correction=("Require the FULL semantic boundary verbatim "
                        "(NOT a verdict + Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ "
                        "效果提升 + cannot change any Tier), or the "
                        "equivalent English phrase."),
            stricter_than_before=True,
            science_changed=False,
            deck_changed=False),
        dict(
            check="deck contains the honest Δ-sign boundary",
            classification="AUDIT TEXT-EXTRACTION REGEX BUG (NOT A DECK DEFECT)",
            root_cause=("slidep emits both <a:t> and "
                        "<a:t xml:space=\"preserve\"> runs. The regex "
                        "'<a:t>(.*?)</a:t>' skipped 74 preserve-runs on "
                        "slide 62 alone, so the extracted text looked "
                        "truncated. The deck XML was ALWAYS complete: 181 "
                        "tags / 181 runs on slide 62, and the sentence "
                        "'Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升' is present "
                        "verbatim."),
            correction=("Use '<a:t\\b[^>]*>(.*?)</a:t>' and ASSERT "
                        "tag/run count equality. This makes the spin-phrase "
                        "check STRICTER because every run is now inspected."),
            stricter_than_before=True,
            science_changed=False,
            deck_changed=False,
            deck_md5_unchanged=DECK_MD5_EXPECTED),
    ],
    deck_rebuilt=False,
    deck_md5_unchanged=DECK_MD5_EXPECTED,
    scripts_modified=[
        "scripts/392_v347_audit.py",
        "scripts/393_v347_final_gate.py",
        "scripts/finish_v347_all.py",
        "scripts/394_v347_audit_correction.py",
    ],
    scientific_anchors=anchors,
    scientific_anchors_unchanged=True,
    unchanged=dict(
        C1_C5=True, tier_rule=True, statistic=True, seed_pools=True,
        a0=True, derived_runner=True, blind_result_files=True,
        verdict=True, pre_registration=True, honesty_policy=True),
    honest_boundary=(
        "This correction fixes AUDIT IMPLEMENTATION only. A 100% green audit, "
        "a matching archive md5, mechanism activation, a satisfying post-hoc "
        "attribution, the five-round meta-analysis and a correct pre-blind "
        "forecast are ALL NOT an effect improvement. The published Tier "
        "remains TIER-3 NEGATIVE (4/5): Δ +0.0125 is a numerical direction "
        "only, p=1.00000000, 95% CI crosses zero, C2 is False. Compliance is "
        "not a result."),
)
cert["content_self_sha256"] = canon_sha(cert)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(cert, f, ensure_ascii=False, indent=2, sort_keys=True)

# Re-read and verify byte-level reproducibility of the self-sha.
assert canon_sha(J("v347_audit_correction.json")) == \
    cert["content_self_sha256"]
print("=== V347 AUDIT CORRECTION ===")
print("V347 AUDIT CORRECTION 93/96 incident disclosed | 3 failed checks "
      "adjudicated as AUDIT-SCRIPT / EXTRACTION bugs")
print("deck rebuilt: False | deck md5", DECK_MD5_EXPECTED)
print("scientific anchors unchanged: True | published tier",
      cert["scientific_anchors"]["published_tier"])
print("wrote", OUT, "| episodes run: 0")
