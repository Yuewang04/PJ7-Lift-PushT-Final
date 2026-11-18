#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""751 - v3.58 FINAL GATE. ZERO episodes run by this script.

Consumes the independent audit and every certificate. Unlike v3.57 this IS
a real-episode blind round, so policy_episodes_run is reported as the TRUE
760, never as 0. Asserts the honesty boundary and that no post-hoc change,
seed top-up, re-run or criterion edit happened.
"""
import os
import re
import json
import glob
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
RDIR = os.path.join(ROOT, "results")
V358 = os.path.join(RDIR, "v358")
OUT = os.path.join(V358, "v358_final_gate.json")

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
    "scope": os.path.join(PDIR, "v358_scope_preregistration.json"),
    "train": os.path.join(PDIR, "v358_train_certificate.json"),
    "derivation": os.path.join(PDIR, "v358_runner_derivation.json"),
    "novelty": os.path.join(PDIR, "v358_seed_novelty.json"),
    "prereg": os.path.join(PDIR, "v358_preregistration.json"),
    "dev": os.path.join(PDIR, "v358_dev_screen.json"),
    "verdict": os.path.join(PDIR, "v358_blind_verdict.json"),
    "attribution": os.path.join(PDIR, "v358_failure_attribution.json"),
    "figure": os.path.join(V358, "v358_figure_certificate.json"),
    "docs": os.path.join(V358, "v358_docs_certificate.json"),
    "deck": os.path.join(V358, "v358_deck_certificate.json"),
    "audit": os.path.join(V358, "v358_audit.json"),
}
for k, p in CERTS.items():
    gate("certificate exists: " + k, os.path.isfile(p))
C = {k: J(p) for k, p in CERTS.items() if os.path.isfile(p)}

AU, VD, PR, SC = C["audit"], C["verdict"], C["prereg"], C["scope"]
TRAIN, NOV = C["train"], C["novelty"]
FIG, DOCS, DECK, DEV = C["figure"], C["docs"], C["deck"], C["dev"]
ATT = C["attribution"]
P, CR = VD["primary"], VD["criteria"]

# ---- independent audit ---------------------------------------------------
gate("independent audit all_pass", AU["all_pass"],
     "%d/%d" % (AU["n_ok"], AU["n_checks"]))
gate("audit has >= 100 independent checks", AU["n_checks"] >= 100,
     AU["n_checks"])
gate("audit zero failed checks",
     sum(1 for c in AU["checks"] if not c["pass"]) == 0)
gate("audit recomputed tier == verdict tier",
     AU["recomputed"]["tier"] == CR["tier"])
gate("audit recomputed delta == verdict delta",
     abs(AU["recomputed"]["delta"] - P["delta"]) < 1e-12)
gate("audit independent of verdict scripts",
     "746" in AU["independent_of"] and "747" in AU["independent_of"])

# ---- this round really changed the bearing surface -----------------------
gate("bearing surface POLICY_CLASS / TRAINING_OBJECTIVE",
     SC["bearing_surface"] == "POLICY_CLASS / TRAINING_OBJECTIVE")
gate("explicit user authorisation recorded",
     "authorised_by_user" in SC["authorisation"])
gate("meta certificate sha in scope",
     len(SC["authorisation"]["meta_certificate_sha256"]) == 64)
gate("first trained generative chunk source",
     NOV["orthogonality"]["hit_count"] == 0 and
     "v3.58 is the first" in NOV["orthogonality"]["honest_distinction"])
gate("historical trained nets disclosed, not hidden",
     len(NOV["orthogonality"]["historical_trained_net_files_ALL_DISCLOSED"]) >= 8)

# ---- training ------------------------------------------------------------
gate("real GPU training", TRAIN["device"] == "cuda")
gate("training 0 policy episodes", TRAIN["policy_episodes_run"] == 0)
gate("checkpoint selected by validation loss only",
     TRAIN["architecture_selection_rule"].startswith("Only TRAINING VALIDATION"))
gate("official demos, no privileged state",
     SC["training_data"]["privileged_state_used"] is False)
gate("split by episode", "by EPISODE" in SC["training_data"]["split"])
gate("checkpoint sha == executed file",
     sha(os.path.join(PDIR, "v358_ldp_ckpt.pt")) ==
     TRAIN["checkpoint_sha256"])

# ---- preregistration -----------------------------------------------------
gate("prereg frozen before first blind episode",
     PR["status"] == "FROZEN BEFORE THE FIRST BLIND EPISODE")
gate("prereg 0 episodes by script",
     PR["rule"]["episodes_run_by_this_script"] == 0)
gate("prereg N=300 unchanged", PR["rule"]["primary_endpoint"]["N"] == 300)
gate("prereg C1-C5 verbatim from v3.53",
     PR["rule"]["primary_endpoint"]["criteria"] ==
     J(os.path.join(PDIR, "v353_preregistration.json"))["rule"]
     ["primary_endpoint"]["criteria"])
gate("prereg Tier rule unchanged",
     PR["rule"]["primary_endpoint"]["tier_rule"] ==
     J(os.path.join(PDIR, "v353_preregistration.json"))["rule"]
     ["primary_endpoint"]["tier_rule"])
gate("verdict cites prereg sha",
     VD["preregistration_sha256"] == sha(CERTS["prereg"]))
gate("verdict cites prereg rule sha",
     VD["prereg_rule_sha256"] == PR["rule_sha256"])
gate("76 shards one-batch, no intermediate look",
     PR["rule"]["shard_layout"]["total_shards"] == 76 and
     "ONE batch" in PR["rule"]["shard_layout"]["batch_submission_rule"])
gate("seed overlap 0", NOV["overlap_count"] == 0 and
     NOV["disjoint_by_set"] is True)
gate("CAL permanently excluded", PR["rule"]["CAL"] == "PERMANENTLY EXCLUDED")
gate("DEV descriptive, never pooled", "never pooled" in PR["rule"]["dev"])
gate("no teacher arm in primary", "NO teacher arm" in PR["rule"]["teacher"])

# ---- the unique blind test ----------------------------------------------
gate("primary N=300", P["N"] == 300)
gate("primary paired B1+B2", VD["episodes_in_blind_block"] == 600)
gate("total episodes honest 760", VD["total_episodes_run"] == 760)
gate("verdict 0 episodes by script", VD["episodes_run_by_this_script"] == 0)
gate("Tier rule applied exactly",
     CR["tier"] == ("TIER-1" if CR["n_pass"] == 5 else
                    "TIER-2" if (CR["n_pass"] == 4 and CR["results"]["C2"])
                    else "TIER-3 NEGATIVE (%d/5)" % CR["n_pass"]))
gate("n_pass equals count of criteria",
     CR["n_pass"] == sum(bool(v) for v in CR["results"].values()))
gate("verdict positive and negative both publishable",
     "Published verbatim" in VD["negative_result_policy"])
gate("delta > 0 not treated as significance",
     "NUMERIC DIRECTION ONLY" in VD["honest_boundary"])
gate("p<0.05 with delta<0 is worsening",
     "statistically significant WORSENING" in VD["honest_boundary"])
gate("mechanism activation not a lift",
     "NOT an effect improvement" in VD["mechanism_activation"]["disclosure"])
gate("no pooling / no seed top-up / no rerun",
     VD["study_separation"]["pooling"].startswith("NONE"))
gate("no CAL shard", not glob.glob(os.path.join(PDIR, "v358_CAL_*")))
gate("no B3 / top-up pool", not glob.glob(os.path.join(PDIR, "v358_B3_*")))
SHARD_RE = re.compile(r"v358_(H|DEV|B1|B2)_(OFF510|ON)_s\d+\.json")
_n_shards = len([f for f in glob.glob(os.path.join(PDIR, "v358_*.json"))
                 if SHARD_RE.fullmatch(os.path.basename(f))])
gate("exactly 76 shards on disk", _n_shards == 76, _n_shards)
gate("no post-hoc prereg rewrite",
     PR["rule"]["episodes_run_by_this_script"] == 0 and
     PR["rule"]["primary_endpoint"]["single_run"].startswith("ONE test"))

# ---- dev / descriptive ---------------------------------------------------
gate("dev screen computed after all shards",
     DEV["computed_after_all_76_shards"] is True)
gate("dev screen descriptive only",
     DEV["status"] == "DESCRIPTIVE ONLY - NOT A STOPPING RULE")
gate("dev screen not in primary", "NOT pooled" in DEV["honest_boundary"])
gate("dev screen 0 episodes by script",
     DEV["episodes_run_by_this_script"] == 0)

# ---- delivery ------------------------------------------------------------
gate("7 x 300 DPI figures", FIG["n_figures"] == 7 and FIG["all_300_dpi"])
gate("zero-episode attribution exists, verdict unchanged",
     ATT["verdict_unchanged"] is True and
     ATT["policy_episodes_run_by_this_script"] == 0)
gate("attribution tier/delta/p == published verdict",
     ATT["published_tier"] == CR["tier"] and
     abs(ATT["published_delta"] - P["delta"]) < 1e-12 and
     abs(ATT["published_p"] - P["mcnemar_exact_two_sided_p"]) < 1e-12)
gate("attribution is directional, not underpowered",
     ATT["directional_not_underpowered"]["verdict"] ==
     "DIRECTIONAL NEGATIVE, NOT AN UNDERPOWERED NEAR-MISS")
gate("attribution stratifies activation (dose-response)",
     len(ATT["activation_strata"]) == 3 and
     ATT["activation_strata"][2]["delta"] < -0.3 and
     ATT["activation_outcome_pearson_r"] < -0.2)
gate("attribution honestly says it is NOT a lift",
     "NOT an effect improvement" in ATT["attribution"]["honest_boundary"])
gate("attribution explicitly forbids rerun / reseeding / tuning",
     "re-run the blind test" in ATT["attribution"]["honest_boundary"]
     and "add seeds" in ATT["attribution"]["honest_boundary"])
gate("figure numbers rederived from shards",
     FIG["figure_data_rederived_and_verified"] is True)
gate("docs append-only prefix all pass",
     DOCS["all_prefix_checks_passed"] is True)
gate("docs wording generated from frozen verdict",
     DOCS["wording_generated_from_frozen_verdict"] is True)
gate("docs tier matches verdict", DOCS["verdict_tier"] == CR["tier"])
gate("deck 79 -> 81", DECK["source_slides"] == 79 and
     DECK["output_slides"] == 81)
gate("deck historical XML identical",
     DECK["historical_slide_xml_byte_identical"] is True)
gate("deck svg 0", DECK["svg_placeholders"] == 0)
gate("standalone report exists",
     os.path.isfile(os.path.join(RDIR, "V358_LDP_POLICY_CLASS_REPORT.md")))
gate("round report exists",
     os.path.isfile(os.path.join(V358, "V358_轮次报告.md")))
gate("81-page deck exists",
     os.path.isfile(os.path.join(RDIR, "PJ7_v3_Pre_CAC_v358_81p.pptx")))

# ---- history -------------------------------------------------------------
V353 = J(os.path.join(PDIR, "v353_blind_verdict.json"))
V354 = J(os.path.join(PDIR, "v354_blind_verdict.json"))
V355 = J(os.path.join(PDIR, "v355_blind_verdict.json"))
gate("v3.53 TIER-3 unchanged",
     V353["criteria"]["tier"] == "TIER-3 NEGATIVE (4/5)")
gate("v3.54 TIER-1 unchanged", V354["criteria"]["tier"] == "TIER-1")
gate("v3.54 p unchanged",
     abs(V354["primary"]["mcnemar_exact_two_sided_p"] -
         0.022241389472860112) < 1e-12)
gate("v3.55 TIER-3 unchanged",
     V355["criteria"]["tier"] == "TIER-3 NEGATIVE (4/5)")
gate("frozen main line unchanged",
     "17/20 vs 7/20" in VD["historical_results_untouched"]["frozen_main_line"])

# ---- honesty -------------------------------------------------------------
gate("audit green not a lift", "NOT an effect improvement" in
     AU["honest_boundary"])
gate("deck pages not a lift", "NOT an effect improvement" in
     DECK["honest_boundary"])
gate("scope red lines present", len(SC["red_lines"]) >= 10)
gate("true episode count is NOT disguised as 0",
     VD["total_episodes_run"] == 760)

n_ok = sum(1 for g in G if g["pass"])
out = {
    "certificate": "V358 FINAL GATE",
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "scope_rule_sha256": SC["rule_sha256"],
    "prereg_rule_sha256": PR["rule_sha256"],
    "verdict_tier": CR["tier"],
    "n_gates": len(G), "n_ok": n_ok,
    "ALL_PASS": n_ok == len(G),
    "policy_episodes_run": 760,
    "episodes_run_by_this_script": 0,
    "gates": G,
    "honest_boundary": (
        "Final gate green is NOT an effect improvement. The ONLY effect "
        "claim in this round is the unique pre-registered paired blind "
        "verdict %s (delta %+.4f, p %.8g, C1-C5 %d/5)."
        % (CR["tier"], P["delta"], P["mcnemar_exact_two_sided_p"],
           CR["n_pass"])),
}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, sort_keys=True, ensure_ascii=False)
print("V358 FINAL GATE %d/%d ALL_PASS=%s" % (n_ok, len(G), out["ALL_PASS"]))
print("tier", CR["tier"], "| true policy episodes", out["policy_episodes_run"])
for g in G:
    if not g["pass"]:
        print("  FAIL:", g["name"], "|", g["detail"])
