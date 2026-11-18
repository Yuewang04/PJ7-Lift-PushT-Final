#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""246b - Stage-2 gate.  Zero episodes; refuses to open the blind test.

Unlike v3.36's 218 --check (a freeze-time condition that becomes false as
soon as DEV results exist), this gate checks the conditions that MUST hold
AT STAGE 2, including the full prospective temporal ordering.
"""
import glob
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SPEC = os.path.join(PDIR, "v337_rpr_preregistration.json")
SEL = os.path.join(PDIR, "v337_dev_selection.json")
ARMF = os.path.join(PDIR, "v337_selected_arm.txt")
OUT = os.path.join(PDIR, "v337_stage2_gate.json")
CHECKS = []


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def ck(name, cond, detail=""):
    CHECKS.append(dict(check=name, ok=bool(cond), detail=str(detail)))


def main():
    spec = J(SPEC)
    body = dict(spec)
    body.pop("content_self_sha256", None)
    calc = hashlib.sha256(
        json.dumps(body, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8")).hexdigest()
    ck("spec self-hash valid", calc == spec["content_self_sha256"], calc[:16])
    ck("spec declared frozen before any v337 episode",
       spec["frozen_before_any_v337_episode"] is True
       and spec["prior_v337_evaluation_results"] == 0)
    ck("seed novelty clean", spec["seed_novelty"]["clean"] is True
       and spec["seed_novelty"]["intersection"] == [])

    djson = sorted(glob.glob(os.path.join(PDIR, "v337_D?_*.json")))
    ck("8 Stage-1 DEV JSONs present", len(djson) == 8, len(djson))
    bjson = sorted(glob.glob(os.path.join(PDIR, "v337_B?_*.json")))
    ck("NO prior v337 blind result", len(bjson) == 0, len(bjson))

    mt = os.path.getmtime(SPEC)
    late = [os.path.basename(p) for p in djson
            if os.path.getmtime(p) <= mt]
    ck("spec mtime precedes ALL 8 DEV results", not late, late)
    ck("highest verdict ceiling is TIER-2 and never replaces Tier 1",
       spec["verdict_rule"]["highest_possible"]
       == "TIER-2 PROSPECTIVE SUPPORT (5/5)"
       and spec["verdict_rule"]["never_replaces_tier1"] is True)
    ck("C5 dual-judge Pareto present",
       "DUAL-JUDGE PARETO" in spec["acceptance_clauses"]["C5"])

    sel = J(SEL)
    ck("DEV selection checks all pass",
       sel["n_pass"] == sel["n_checks"],
       "%d/%d" % (sel["n_pass"], sel["n_checks"]))
    line = open(ARMF, encoding="utf-8").read().split()
    ck("selected arm file agrees",
       line == [sel["chosen_arm"], sel["chosen_mode"]], line)
    ck("selected arm is a declared dose arm",
       sel["chosen_mode"] in ("low", "mid", "high"))

    bit = J(os.path.join(PDIR, "v337_bit_identity.json"))
    act = J(os.path.join(PDIR, "v337_activation.json"))
    ck("off-mode bit identity", bit["bit_identity"] is True,
       "mismatch %d" % bit["mismatch_count"])
    ck("mechanism activation is real, not placebo",
       act["activation_is_real"] is True)
    dev = J(os.path.join(PDIR, "v337_calibration_deviation.json"))
    ck("calibration deviation published with 0 DEV/blind at correction",
       dev["n_v337_dev_results_at_correction"] == 0
       and dev["n_v337_blind_results_at_correction"] == 0)
    ck("preregistration sha unchanged by deviation",
       dev["honesty"]["preregistration_not_edited"] is True,
       sha(SPEC))

    n_pass = sum(c["ok"] for c in CHECKS)
    out = dict(kind="v3.37 STAGE-2 GATE", script="scripts/246b_v337_stage2_gate.py",
               episodes_run_by_this_script=0,
               spec_sha256=sha(SPEC),
               n_checks=len(CHECKS), n_pass=n_pass,
               blind_prior=len(bjson), dev_json=len(djson),
               arm=line, checks=CHECKS,
               gate_pass=(n_pass == len(CHECKS)))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("V337 STAGE2 GATE %d / %d pass | sha=%s blind_prior=%d dev_json=%d arm=%s"
          % (n_pass, len(CHECKS), out["spec_sha256"][:16],
             len(bjson), len(djson), line[0] if line else "?"))
    for c in CHECKS:
        if not c["ok"]:
            print("  FAIL", c["check"], c["detail"])
    return 0 if out["gate_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
