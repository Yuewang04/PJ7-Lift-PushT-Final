#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""316 - v3.43 Stage-2 INTEGRITY gate.  It contains NO outcome criterion.

CRITICAL DESIGN POINT (pre-registered in 312)
---------------------------------------------
This gate checks ONLY integrity / provenance / seed hygiene / prior-blind
uniqueness.  It deliberately NEVER reads whether DEV success went up or
down.  A negative DEV cannot prevent the blind test.  Audit 321 asserts
that this source file contains no reference to a success-count field used
as a pass condition.
"""
import glob
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v343_stage2_gate.json")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def load(p):
    return json.load(open(p, encoding="utf-8"))


def main():
    checks = []

    def ck(name, cond, detail=None):
        checks.append(dict(name=name, passed=bool(cond),
                           detail=str(detail) if detail is not None else ""))

    spec_path = os.path.join(PDIR, "v343_pbma_preregistration.json")
    spec = load(spec_path)
    body = dict(spec)
    self_sha = body.pop("content_self_sha256", None)
    recomputed = hashlib.sha256(
        json.dumps(body, ensure_ascii=False, indent=2,
                   sort_keys=True).encode("utf-8")).hexdigest()
    ck("pre-registration content_self_sha256 is self-consistent",
       self_sha is not None and recomputed == self_sha)
    ck("pre-registration declares zero episodes",
       spec.get("episodes_run") == 0)
    ck("seed novelty scan is clean",
       spec["seed_scan"]["clean"] is True
       and spec["seed_scan"]["overlap"] == [])
    ck("no-stopping rule is pre-registered",
       "NO gate" in spec["judgement"]["no_stopping_rule"]
       and "run exactly once" in spec["judgement"]["no_stopping_rule"])
    ck("blind uniqueness is pre-registered",
       "refuses to start" in spec["judgement"]["blind_uniqueness"])

    nov = load(os.path.join(PDIR, "v343_pbma_novelty_certificate.json"))
    ck("novelty certificate sha matches frozen spec",
       sha(os.path.join(PDIR, "v343_pbma_novelty_certificate.json"))
       == spec["novelty_certificate_sha256"])
    ck("novelty certificate is orthogonal and zero-episode",
       nov["orthogonal"] is True and nov["episodes_run"] == 0)

    der = load(os.path.join(PDIR, "v343_runner_derivation.json"))
    ck("derived runner sha matches derivation certificate",
       sha(os.path.join(SDIR, "314_pusht_pbma.py")) == der["derived_sha256"])
    ck("frozen 110 sha matches derivation certificate",
       sha(os.path.join(SDIR, "110_pusht_lbx.py"))
       == der["frozen_source_sha256"])
    ck("derivation used exactly 9 asserted substitutions",
       der["n_substitutions"] == 9 and der["episodes_run"] == 0)
    rtxt = open(os.path.join(SDIR, "314_pusht_pbma.py"),
                encoding="utf-8").read()
    ck("top_B budget is frozen at 6 and no tuning knob exists",
       "PBMA_B = 6" in rtxt and "--pbma-B" not in rtxt
       and "pbma-B" not in rtxt)
    ck("marginalisation is equal-weight with the same W",
       "0.5 * (vals[0] + vals[1])" in rtxt
       and "float(np.dot(W, _p))" in rtxt)

    bit = load(os.path.join(PDIR, "v343_bit_identity_check.json"))
    ck("OFF path is bit-identical to frozen 110",
       bit["identical"] is True and bit["n_differences"] == 0
       and bit["derived_pbma_enabled"] is False)

    cal_off = load(os.path.join(PDIR, "v343_cal_OFF.json"))
    cal_on = load(os.path.join(PDIR, "v343_cal_ON.json"))
    s_cal = [r["seed"] for r in cal_off["rows"]]
    ck("CAL has 2 files of 40 seeds each, matching frozen spec",
       len(s_cal) == 40 and len(cal_on["rows"]) == 40
       and [min(s_cal), max(s_cal)] == spec["seeds"]["CAL_permanently_excluded"])
    ck("CAL ON mechanism actually ran (plans > 0)",
       cal_on.get("pbma", {}).get("enabled") is True
       and cal_on["pbma"]["plans"] > 0)
    ck("CAL is declared permanently excluded",
       load(os.path.join(PDIR, "v343_dev_descriptive.json"))
       ["cal_permanently_excluded"] is True)

    desc = load(os.path.join(PDIR, "v343_dev_descriptive.json"))
    ck("DEV descriptive is explicitly NOT a gate",
       desc["is_gate"] is False
       and desc["can_stop_blind_test"] is False
       and desc["pooled_into_primary_effect"] is False)

    npool = 0
    for p in ("D1", "D2"):
        a = load(os.path.join(PDIR, "v343_%s_OFF.json" % p))
        b = load(os.path.join(PDIR, "v343_%s_ON.json" % p))
        sa = [r["seed"] for r in a["rows"]]
        sb = [r["seed"] for r in b["rows"]]
        ck("%s has 40 paired fresh seeds matching frozen spec" % p,
           len(sa) == 40 and sa == sb
           and [min(sa), max(sa)] == spec["seeds"][p])
        npool += 1
    ck("two DEV pools present", npool == 2)

    prior_blind = glob.glob(os.path.join(PDIR, "v343_B*.json"))
    ck("NO prior blind result exists (one-and-only test)",
       len(prior_blind) == 0, "found=%d" % len(prior_blind))

    n_pass = sum(1 for c in checks if c["passed"])
    gate = dict(
        version="V343 STAGE-2 INTEGRITY GATE (no outcome criterion)",
        script="scripts/316_v343_stage2_gate.py",
        integrity_only=True,
        outcome_direction_used_as_gate=False,
        explicitly_not_checked=[
            "DEV success counts or DEV delta direction",
            "DEV statistical significance",
            "CAL success counts",
            "any threshold tuning after seeing data",
        ],
        n_checks=len(checks), n_pass=n_pass,
        gate_pass=(n_pass == len(checks)),
        blind_prior=len(prior_blind),
        dev_json=4, cal_json=2,
        preregistration_file_sha256=sha(spec_path),
        checks=checks,
        instruction=("Run scripts/run_v343_blind.sh EXACTLY ONCE. "
                     "A negative DEV result is NOT a reason to skip it."))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(gate, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("V343 STAGE-2 GATE", n_pass, "/", len(checks),
          "pass", gate["gate_pass"])
    for c in checks:
        if not c["passed"]:
            print("  FAIL", c["name"], c["detail"])
    return 0 if gate["gate_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
