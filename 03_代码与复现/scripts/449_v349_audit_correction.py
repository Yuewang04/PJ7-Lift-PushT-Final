#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""449 - v3.49 independent-audit correction disclosure.  ZERO episodes.

442 rev0 returned `V349 AUDIT 145/150 all_pass False` with exactly FIVE
failures.  Both root causes are AUDIT-SCRIPT defects, not scientific ones;
this was established by a read-only fact check BEFORE any fix:

  (1) "signal held fixed from v3.48" -- 442 hard-coded the literal
      `"HELD FIXED"`.  The frozen pre-registration field actually reads
      "d_t = clip(c_vis_t - cv0, -D_CLIP, +D_CLIP) with D_CLIP=40.0 ...
       This is byte-for-byte the same residual v3.48 used."
      Same fact, different words.  Fixed to check the semantic content
      (D_CLIP=40.0 AND the byte-for-byte statement / HELD FIXED).

  (2) four x "PNG dpi >= 300" -- PNG pHYs stores 300 dpi as 299.9994
      (integer pixels/metre rounding).  441 / prep / 443 all use a 0.5 or
      1.0 tolerance; 442 rev0 alone used a strict `>= 300.0`.  Fixed to
      `abs(dpi - 300.0) < 0.5`, matching the rest of the chain.

CRITICAL: rev0's FIFTH independent recomputation from the 16 raw blind
shards matched the published verdict exactly (G 8, L 13, delta -0.0625,
p 0.38331032, CI [-0.167437, 0.060714], TIER-3 NEGATIVE (1/5)).  No
statistic, criterion, Tier, seed, constant or blind result changed.

Evidence chain is APPEND-ONLY: rev0 is moved verbatim to
06_pusht/v349_audit_rev0.json.  The CORRECTED 442 is then run EXACTLY ONCE
by finish_v349_all.py stage 2 (this script deliberately does NOT run it,
so there is only one canonical post-fix audit execution).
"""
import os
import json
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
AUD = os.path.join(PDIR, "v349_audit.json")
REV0 = os.path.join(PDIR, "v349_audit_rev0.json")
OUT = os.path.join(PDIR, "v349_audit_correction.json")
SRC = os.path.join(ROOT, "scripts/442_v349_audit.py")
V = os.path.join(PDIR, "v349_verdict.json")

EXPECTED_FAILURES = {
    "signal held fixed from v3.48",
    "PNG dpi >= 300: fig_v3_v349_ibc.png",
    "PNG dpi >= 300: fig_v3_v349_meta.png",
    "PNG dpi >= 300: ppt_v349a.png",
    "PNG dpi >= 300: ppt_v349b.png",
}


def main():
    assert not os.path.isfile(OUT), "correction certificate already written"
    assert os.path.isfile(AUD) and not os.path.isfile(REV0)
    raw = open(AUD, "rb").read()
    rev0 = json.loads(raw.decode("utf-8"))
    assert rev0["all_pass"] is False
    failed = {c["check"] for c in rev0["checks"] if not c["passed"]}
    assert failed == EXPECTED_FAILURES, sorted(failed)
    assert rev0["n_checks"] == 150 and rev0["n_pass"] == 145

    verdict = json.load(open(V, encoding="utf-8"))
    pr, cr = verdict["primary"], verdict["criteria"]
    r5 = rev0["fifth_independent_recompute"]
    assert r5["n_gained"] == pr["n_gained"] == 8
    assert r5["n_lost"] == pr["n_lost"] == 13
    assert abs(r5["delta"] - pr["delta"]) < 1e-9
    assert abs(r5["p"] - pr["mcnemar_exact_two_sided_p"]) < 1e-7
    assert r5["published"]["tier"] == cr["tier"]

    src = open(SRC, encoding="utf-8").read()
    assert "byte-for-byte the same residual" in src, \
        "corrected signal check not deployed"
    assert "abs(float(dpi[0]) - 300.0) < 0.5" in src, \
        "corrected DPI check not deployed"

    os.replace(AUD, REV0)  # verbatim move, append-only evidence chain
    assert hashlib.sha256(open(REV0, "rb").read()).hexdigest() == \
        hashlib.sha256(raw).hexdigest(), "rev0 not verbatim"
    assert not os.path.isfile(AUD), "canonical audit slot must be free"

    doc = dict(
        certificate="v3.49 independent-audit correction disclosure",
        created_utc=datetime.datetime.utcnow().isoformat() + "Z",
        episodes_run=0,
        episodes_run_by_this_script=0,
        revision="442 rev0 (145/150) -> 442 rev1 (to be run once by "
                 "finish_v349_all.py stage 2)",
        rev0_result="V349 AUDIT 145/150 all_pass False",
        rev0_failed_checks=sorted(failed),
        rev0_certificate_sha256=hashlib.sha256(raw).hexdigest(),
        rev0_preserved_verbatim_at="06_pusht/v349_audit_rev0.json",
        root_causes=[
            "literal 'HELD FIXED' hard-coded although the frozen field says "
            "'byte-for-byte the same residual v3.48 used' with D_CLIP=40.0",
            "PNG pHYs encodes 300 dpi as 299.9994; strict >= 300.0 rejected "
            "figures that every other checker accepts within 0.5 tolerance"],
        fixes=[
            "check D_CLIP=40.0 AND (byte-for-byte statement or HELD FIXED)",
            "use abs(dpi - 300.0) < 0.5, same tolerance as 441/prep/443"],
        corrected_source_sha256=hashlib.sha256(
            open(SRC, "rb").read()).hexdigest(),
        fifth_recompute_from_raw_shards_unchanged=dict(
            n_gained=r5["n_gained"], n_lost=r5["n_lost"],
            delta=r5["delta"], p=r5["p"], ci=r5["ci"],
            tier=r5["published"]["tier"]),
        published_verdict_read_only=dict(
            off_success=pr["off_success"], on_success=pr["on_success"],
            delta=pr["delta"], p=pr["mcnemar_exact_two_sided_p"],
            ci95=pr["delta_ci_95"], criteria=cr["results"],
            n_pass=cr["n_pass"], tier=cr["tier"]),
        statistics_unchanged=True, criteria_unchanged=True,
        tier_unchanged=True, preregistration_unchanged=True,
        blind_test_re_run=False,
        canonical_audit_execution="finish_v349_all.py stage 2 (exactly once)",
        honest_boundary=(
            "审计脚本修 bug 不等于结果变好，审计全绿也不等于效果提升。"
            "Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升；本轮 Δ 为负、"
            "C2 未通过，仍为 TIER-3 负面裁决。"),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V349 AUDIT CORRECTION DISCLOSURE ===")
    print("rev0 145/150 preserved verbatim ->", os.path.basename(REV0))
    print("5 failures = 1 literal-string mismatch + 4 PNG dpi rounding")
    print("fifth recompute from raw shards UNCHANGED:",
          r5["n_gained"], r5["n_lost"], r5["delta"], r5["p"],
          r5["published"]["tier"])
    print("corrected 442 will run exactly once in finish stage 2")
    print("no episode / no blind re-run / no Tier change | ->", OUT)


if __name__ == "__main__":
    main()
