# METADATA TEXT-DRIFT DISCLOSURE (PJ7)

Status: **DISCOVERED, VERIFIED, DISCLOSED - NOT silently repaired**.

A template-derived descriptive string originating in v3.82 (actuator reliability / intermittent command dropout) says:

> Manipulation check on the RELIABILITY perturbation; NOT a capability claim, NOT a Tier.

It appears in the `experiment_B.interpretation` metadata of published verdicts for: **v382, v383, v384**.
It does NOT appear in: v376, v377, v378, v379, v380, v381.
v3.85 has not yet produced a verdict, so no v3.85 result is affected.

## What this is

A **descriptive metadata text defect only**. The string is written as a leaf value inside `experiment_B` and is never read by any computation (audit verified 0 readers). It does not change any McNemar test, Holm adjustment, Wilson interval, criteria, prediction, A/B verdict, `capability_claim`, `verdict_is_not_a_tier`, `design_sha256`, or temporal-lock ring. All scientific numbers stand exactly as published.

## Why we do not repair it

Published verdict JSONs have their sha256 pinned by `*_packed_verify.json` archives and are re-read by `1074_generic_verify.py`. Editing any byte - even a comment-like description - would invalidate archive verification. This follows the project's existing `PREDICTION_TEMPLATE_DRIFT` precedent from v3.81: **retain verbatim, publish the discrepancy, do not silently correct history**.

## Correct reading

For each affected round, read experiment B against that round's real mechanism (see `true_mechanisms` in the audit JSON), e.g. v3.84 = actuator slew-rate limit, v3.83 = observation frame skip. The verdict labels (`*_GRADIENT_*`, `NO_REPLICATION_*`, etc.) and all statistics remain authoritative.

## Going forward

Newly generated adjudicators must use their own round's mechanism wording. This disclosure and `metadata_drift_audit.json` must be included in every subsequent closure archive.

Audit: **24/24 all_pass=True**, 0 episodes, 0 frozen files modified.
