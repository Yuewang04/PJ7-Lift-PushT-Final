#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""447 - v3.49 finalize-certificate correction disclosure.  ZERO episodes.

441 rev0 had a PYTHON NAME-SHADOWING defect: the loop
    `for p in (CON, SUB):`
overwrote the numeric p-value bound earlier in main(), so the delivered
certificate 06_pusht/v349_finalize.json recorded
    "p": "/personal/wy/13_PJ7_Lift_ACT/05_report/SUBMISSION_CHECKLIST.md"
instead of the McNemar p-value.  The same shadowed value also appeared in
the script's console print.

This did NOT touch the report / status / README text, the verdict, the
Tier, the criteria, the statistics, the seeds or the pre-registration.  It
is a certificate-field defect found by reading the actual 441 output.

Fix (441 rev1): rename the loop variable to `doc_path`.  Re-running 441 is
idempotent -- the document markers already exist so no document is
rewritten; only the certificate is regenerated.

Evidence chain is APPEND-ONLY: rev0 certificate is copied verbatim to
06_pusht/v349_finalize_rev0.json before the corrected run.  No episode,
no blind re-run, no Tier or criterion change.
"""
import os
import sys
import json
import hashlib
import datetime
import subprocess

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
FIN = os.path.join(PDIR, "v349_finalize.json")
REV0 = os.path.join(PDIR, "v349_finalize_rev0.json")
OUT = os.path.join(PDIR, "v349_finalize_correction.json")
SRC = os.path.join(ROOT, "scripts/441_v349_finalize.py")
V = os.path.join(PDIR, "v349_verdict.json")


def main():
    assert not os.path.isfile(OUT), "correction certificate already written"
    assert os.path.isfile(FIN) and os.path.isfile(V)
    rev0_bytes = open(FIN, "rb").read()
    rev0 = json.loads(rev0_bytes.decode("utf-8"))
    assert isinstance(rev0.get("p"), str), \
        "rev0 p was expected to be the defective path string"
    assert "SUBMISSION_CHECKLIST" in rev0["p"] or \
        "CONTRIBUTION" in rev0["p"], rev0["p"]
    with open(REV0, "wb") as f:
        f.write(rev0_bytes)
    assert hashlib.sha256(open(REV0, "rb").read()).hexdigest() == \
        hashlib.sha256(rev0_bytes).hexdigest(), "rev0 copy not verbatim"

    src = open(SRC, encoding="utf-8").read()
    assert "for doc_path in (CON, SUB):" in src, \
        "corrected 441 rev1 not deployed"

    subprocess.check_call([sys.executable, SRC])

    rev1 = json.load(open(FIN, encoding="utf-8"))
    verdict = json.load(open(V, encoding="utf-8"))
    p_true = verdict["primary"]["mcnemar_exact_two_sided_p"]
    assert isinstance(rev1["p"], (int, float)), type(rev1["p"])
    assert abs(rev1["p"] - p_true) < 1e-12, (rev1["p"], p_true)
    assert rev1["verdict"] == verdict["criteria"]["tier"]
    assert rev1["delta"] == verdict["primary"]["delta"]
    assert rev1["document_sha256"] == rev0["document_sha256"], \
        "documents changed during certificate correction"
    assert rev1["deck_pages_read"] == 63
    assert rev1["episodes_run"] == 0

    doc = dict(
        certificate="v3.49 finalize-certificate correction disclosure",
        created_utc=datetime.datetime.utcnow().isoformat() + "Z",
        episodes_run=0,
        episodes_run_by_this_script=0,
        revision="441 rev0 -> 441 rev1 (loop variable p -> doc_path)",
        defect=("python name shadowing: `for p in (CON, SUB)` overwrote "
                "the numeric p-value; finalize certificate recorded a file "
                "path in its `p` field and printed it"),
        rev0_p_value_recorded=rev0["p"],
        rev0_certificate_sha256=hashlib.sha256(rev0_bytes).hexdigest(),
        rev0_preserved_verbatim_at="06_pusht/v349_finalize_rev0.json",
        fix="rename loop variable to doc_path; idempotent resume regenerates "
            "only the certificate, documents are NOT rewritten",
        documents_unchanged=True,
        document_sha256=rev1["document_sha256"],
        numbers_unchanged=True, criteria_unchanged=True,
        tier_unchanged=True, preregistration_unchanged=True,
        blind_test_re_run=False,
        corrected_p_value=rev1["p"],
        published_verdict_read_only=dict(
            off_success=verdict["primary"]["off_success"],
            on_success=verdict["primary"]["on_success"],
            delta=verdict["primary"]["delta"], p=p_true,
            criteria=verdict["criteria"]["results"],
            tier=verdict["criteria"]["tier"]),
        rev1_certificate_sha256=hashlib.sha256(
            open(FIN, "rb").read()).hexdigest(),
        honest_boundary=(
            "修正证书字段不等于结果变好。Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ "
            "效果提升；本轮 Δ 为负、C2 未通过，仍为 TIER-3 负面裁决。"),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V349 FINALIZE CORRECTION ===")
    print("rev0 p was a PATH (name shadowing), preserved verbatim")
    print("rev1 p = %.8f | documents sha unchanged | verdict %s"
          % (rev1["p"], verdict["criteria"]["tier"]))
    print("no episode / no blind re-run / no Tier change | ->", OUT)


if __name__ == "__main__":
    main()
