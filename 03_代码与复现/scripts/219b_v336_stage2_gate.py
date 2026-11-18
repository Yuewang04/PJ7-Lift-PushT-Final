#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""219b - v3.36 STAGE-2 gate (zero episodes, read-only).

Why this exists: `218 --check` also asserts `not prior_results()`, which is
a FREEZE-TIME condition ("no v336_D*/v336_B* results existed when the spec
was frozen").  After Stage-1 DEV legitimately produced 8 v336_D*.json files,
re-running that freeze-time check at Stage 2 always fails.  The failed
launch (logs/v336_blind_guard_reject*.log) ran ZERO blind episodes.

This gate is STRICTER about what matters at Stage 2 and does NOT amend the
frozen spec, any clause, any seed, any arm rule or any statistic:
  - spec content self-hash recomputed and matched
  - freeze-time claims still true (prior=0, novelty clean, frozen-before-eval)
  - runner bit-identity / activation flags from the frozen spec
  - NO prior v336 BLIND result may exist (no re-seeding / no second look)
  - Stage-1 DEV selection exists, all checks pass, arm is one of three
  - selected arm file agrees with the zero-episode selector
"""
import glob, hashlib, json, os, sys

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SPEC = os.path.join(PDIR, "v336_pam_preregistration.json")
SEL = os.path.join(PDIR, "v336_dev_selection.json")
ARMF = os.path.join(PDIR, "v336_selected_arm.txt")


def J(p):
    return json.load(open(p, encoding="utf-8"))


def sha_text(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def main():
    d = J(SPEC)
    body = {k: v for k, v in d.items() if k != "spec_sha256"}
    h = sha_text(json.dumps(body, sort_keys=True, ensure_ascii=False,
                            separators=(",", ":")))
    blind_prior = sorted(glob.glob(os.path.join(PDIR, "v336_B*.json")))
    dev_json = sorted(glob.glob(os.path.join(PDIR, "v336_D*.json")))
    sel = J(SEL)
    arm_line = open(ARMF, encoding="utf-8").read().strip().split()
    checks = [
        ("spec content self-hash", h == d["spec_sha256"]),
        ("freeze-time prior results == 0",
         d["prior_v336_evaluation_results"] == 0),
        ("seed novelty clean", d["seed_novelty"]["clean"] is True),
        ("frozen before any evaluation episode",
         d["frozen_before_any_evaluation_episode"] is True),
        ("runner off-mode bit identity",
         d["runner"]["off_mode_bit_identity"] is True),
        ("runner activation is real",
         d["runner"]["activation_is_real"] is True),
        ("NO prior v336 BLIND result", len(blind_prior) == 0),
        ("Stage-1 DEV results present", len(dev_json) == 8),
        ("DEV selector all checks pass", sel["all_checks_pass"] is True),
        ("DEV selector spec sha matches", sel["spec_sha256"] ==
         d["spec_sha256"]),
        ("selected arm is one of three",
         sel["chosen_arm"] in ("PAM_LOW", "PAM_MID", "PAM_HIGH")),
        ("selected arm file agrees",
         arm_line == [sel["chosen_arm"], sel["chosen_mode"]]),
        ("C5 clause is present in frozen spec",
         "C5" in d["design"]["clauses"]),
    ]
    for k, ok in checks:
        print(("OK  " if ok else "FAIL"), k)
    ok = all(v for _, v in checks)
    print("V336 STAGE2 GATE %s | sha=%s blind_prior=%d dev_json=%d arm=%s"
          % ("PASS" if ok else "FAIL", h[:12], len(blind_prior),
             len(dev_json), sel["chosen_arm"]))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
