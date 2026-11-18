#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""738 - v3.57 ZERO-EPISODE FINAL GATE.

Consumes the independent audit and every certificate; asserts the full
delivery chain, the honesty boundary, and the absence of any episode,
blind preregistration, blind shard, seed consumption or new runner.
"""
import os
import json
import glob
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
RDIR = os.path.join(ROOT, "results")
V357 = os.path.join(RDIR, "v357")
OUT = os.path.join(V357, "v357_final_gate.json")

G = []


def gate(name, cond, detail=""):
    G.append({"name": name, "pass": bool(cond),
              "detail": str(detail)[:300]})
    return bool(cond)


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


CERTS = {
    "scope": os.path.join(PDIR, "v357_scope_preregistration.json"),
    "orthogonality": os.path.join(PDIR, "v357_orthogonality.json"),
    "dataset": os.path.join(PDIR, "v357_idm_dataset.json"),
    "premise": os.path.join(PDIR, "v357_premise_measurement.json"),
    "negative_release": os.path.join(PDIR, "v357_negative_release.json"),
    "figure": os.path.join(V357, "v357_figure_certificate.json"),
    "docs": os.path.join(V357, "v357_docs_certificate.json"),
    "deck": os.path.join(V357, "v357_deck_certificate.json"),
    "audit": os.path.join(V357, "v357_audit.json"),
}
for k, p in CERTS.items():
    gate("certificate exists: " + k, os.path.isfile(p))
C = {k: J(p) for k, p in CERTS.items() if os.path.isfile(p)}

AU = C["audit"]
gate("independent audit all_pass", AU["all_pass"],
     "%d/%d" % (AU["n_ok"], AU["n_checks"]))
gate("audit has >=100 independent checks", AU["n_checks"] >= 100,
     AU["n_checks"])
n_fail = sum(1 for c in AU["checks"] if not c["pass"])
gate("audit reports zero failures", n_fail == 0, n_fail)
gate("audit independently recomputed Q1/Q2",
     "q2_permutation_p" in AU["independent_recomputation"])
gate("audit 0 policy episodes", AU["policy_episodes_run"] == 0)

RULE = C["scope"]["rule_sha256"]
for k in ("scope", "orthogonality", "dataset", "premise", "audit"):
    gate("rule sha consistent: " + k,
         C[k].get("rule_sha256", C[k].get("scope_rule_sha256")) == RULE,
         RULE[:16])
gate("figure certificate bound to the same verdict arrays",
     C["figure"]["measurement_arrays_sha256"] ==
     C["premise"]["measurement_arrays_sha256"])

gate("scope frozen before any statistic",
     C["scope"]["status"] ==
     "FROZEN BEFORE ANY v3.57 STATISTIC WAS COMPUTED")
gate("scope 0 authorised episodes",
     C["scope"]["policy_episodes_authorized_by_this_scope"] == 0)
gate("scope failure rule frozen",
     "no post-hoc gate change" in
     C["scope"]["premise_gates"]["failure_rule"])

for k, key in (("orthogonality", "orthogonal"),):
    gate(k + " " + key, C[k][key] is True)
gate("orthogonality 0 mechanism hits",
     C["orthogonality"]["n_planner_cost_idm_residual_hits"] == 0)
gate("dataset present on disk",
     os.path.isfile(os.path.join(PDIR, "v357_idm_dataset.npz")))
gate("dataset sha matches certificate",
     sha(os.path.join(PDIR, "v357_idm_dataset.npz")) ==
     C["dataset"]["dataset_sha256"])
gate("dataset 0 policy episodes",
     C["dataset"]["policy_episodes_run"] == 0)

PR, NEG = C["premise"], C["negative_release"]
gate("premise decision string",
     PR["decision"] ==
     "PREMISE_FAILED_ZERO_EPISODE_NEGATIVE_NO_BLIND_TEST")
gate("Q1 PASS / Q2 FAIL",
     PR["Q1_idm_validity"]["pass_"] is True
     and PR["Q2_residual_informativeness"]["pass_"] is False)
gate("premise 0 policy episodes", PR["policy_episodes_run"] == 0)
gate("direction A closed", NEG["direction_A_closed"] is True)
gate("blind test NOT opened", NEG["blind_test_opened"] is False)
gate("seeds consumed 0", NEG["seeds_consumed"] == 0)
gate("negative release 0 policy episodes",
     NEG["policy_episodes_run"] == 0)
gate("negative release no new Tier",
     "NO new Tier" in NEG["honesty_boundary"])
gate("negative release records failure policy",
     len(NEG["what_was_NOT_done"]) >= 7)

for p in (os.path.join(PDIR, "v357_preregistration.json"),
          os.path.join(PDIR, "v357_seed_novelty.json"),
          os.path.join(PDIR, "v357_blind_verdict.json"),
          os.path.join(PDIR, "v357_runner_derivation.json"),
          os.path.join(PDIR, "v357_off_equivalence.json"),
          os.path.join(PDIR, "v357_mechanism.json"),
          os.path.join(SDIR, "512_pusht_iac.py")):
    gate("PASS branch absent: " + os.path.basename(p),
         not os.path.isfile(p))
gate("no blind shard artifacts",
     len(glob.glob(os.path.join(PDIR, "v357_B*_s*.json"))) == 0)
gate("no v357 CAL artifacts",
     len(glob.glob(os.path.join(PDIR, "v357_CAL*"))) == 0)

FG, DC, DK = C["figure"], C["docs"], C["deck"]
gate("6 figures at 300 DPI",
     FG["n_figures"] == 6 and all(f["dpi"] == [300, 300]
                                  for f in FG["figures"]))
gate("figure arrays verified against verdict",
     FG["figure_data_rederived_and_verified"] is True)
gate("figure scientific changes NONE", FG["scientific_changes"] == "NONE")
gate("figure 0 policy episodes", FG["policy_episodes_run"] == 0)
gate("docs append-only prefixes all pass",
     DC["all_prefix_checks_passed"] is True)
gate("docs append count 3", len(DC["append_only"]) == 3)
gate("docs 0 policy episodes", DC["episodes_run_by_this_script"] == 0)
gate("deck 77 -> 79",
     DK["source_slides"] == 77 and DK["output_slides"] == 79)
gate("deck historical XML byte-identical",
     DK["historical_slide_xml_byte_identical"] is True)
gate("deck no footer backfill",
     DK["historical_footers_backfilled"] is False)
gate("deck svg placeholders 0", DK["svg_placeholders"] == 0)
gate("79-page deck on disk",
     os.path.isfile(os.path.join(
         RDIR, "PJ7_v3_Pre_CAC_v357_79p.pptx")))

DIAG = os.path.join(RDIR, "V357_ACID_TRANSFER_NEGATIVE_DIAGNOSIS.md")
gate("diagnosis report exists", os.path.isfile(DIAG))
diag = open(DIAG, encoding="utf-8").read() if os.path.isfile(DIAG) else ""
for token in ["零 episode 负面发布", "不开盲测", "没有提分", "TIER-1",
              "TIER-3 NEGATIVE (4/5)", "CAL", "teacher gain",
              "Δ > 0", "p < 0.05", "92.7", "94.0", "exact-SFC",
              "没做什么", "待检验假设", "不新增 Tier"]:
    gate("diagnosis boundary: " + token, token in diag)

for tag, fn, tier in (("v353", "v353_blind_verdict.json",
                       "TIER-3 NEGATIVE (4/5)"),
                      ("v354", "v354_blind_verdict.json", "TIER-1"),
                      ("v355", "v355_blind_verdict.json",
                       "TIER-3 NEGATIVE (4/5)")):
    gate("history untouched: " + tag,
         J(os.path.join(PDIR, fn))["criteria"]["tier"] == tier)

gate("frozen 110 unchanged",
     sha(os.path.join(SDIR, "110_pusht_lbx.py")) ==
     "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170")
gate("no new success-rate field anywhere in premise",
     "off_success" not in PR and "on_success" not in PR)
gate("honesty: no delta/p/Tier produced",
     "delta" not in PR and "tier" not in PR)

n_ok = sum(1 for g in G if g["pass"])
out = {
    "certificate": "V357 ZERO-EPISODE FINAL GATE",
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "scope_rule_sha256": RULE,
    "n_gates": len(G), "n_ok": n_ok,
    "ALL_PASS": n_ok == len(G),
    "gates": G,
    "chain_fix_disclosure": (
        "First audit run was 145/153; six failures came from 735 using "
        "TEXT mode on CRLF documents (newline-normalised byte counts) and "
        "two from audit literal-key mismatches. Fixed BEFORE this gate: "
        "restored the three documents from the local pre-append "
        "authoritative bytes, re-appended ONCE in binary UTF-8, aligned "
        "three audit literals. scientific_changes = NONE."),
    "policy_episodes_run": 0,
    "episodes_run_by_this_script": 0,
    "blind_test_opened": False,
    "seeds_consumed": 0,
    "honest_boundary": (
        "Final gate green is NOT an effect improvement. v3.57 is a "
        "zero-episode negative release; no new Tier, delta, p value, "
        "success rate or deployable lift was produced."),
}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, sort_keys=True, ensure_ascii=False)

print("V357 FINAL GATE %d/%d ALL PASS=%s" % (n_ok, len(G), out["ALL_PASS"]))
for g in G:
    if not g["pass"]:
        print("  FAIL:", g["name"], "|", g["detail"])
