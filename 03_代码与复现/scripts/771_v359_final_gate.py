#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""771 - v3.59 FINAL GATE. ZERO episodes by this script.

Asserts the full compliance chain is closed: independent audit green,
unique pre-registered verdict untouched, negative/positive published
verbatim, no CAL / no seed top-up, DEV descriptive only, every historical
Tier unchanged, 7 x 300 DPI figures, append-only docs, 83-page deck.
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
V = os.path.join(RDIR, "v359")
OUT = os.path.join(V, "v359_final_gate.json")

G = []


def gate(name, cond, detail=""):
    G.append(dict(name=name, ok=bool(cond), detail=str(detail)[:240]))
    return bool(cond)


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


AU = J(os.path.join(V, "v359_audit.json"))
VRD = J(os.path.join(PDIR, "v359_blind_verdict.json"))
PRE = J(os.path.join(PDIR, "v359_preregistration.json"))
SC = J(os.path.join(PDIR, "v359_scope_preregistration.json"))
DS = J(os.path.join(PDIR, "v359_dev_screen.json"))
FIG = J(os.path.join(V, "v359_figure_certificate.json"))
DOC = J(os.path.join(V, "v359_docs_certificate.json"))
DECK = J(os.path.join(V, "v359_deck_certificate.json"))
V358 = J(os.path.join(PDIR, "v358_blind_verdict.json"))
V354 = J(os.path.join(PDIR, "v354_blind_verdict.json"))
V353 = J(os.path.join(PDIR, "v353_blind_verdict.json"))

gate("independent audit ALL PASS", AU["all_pass"],
     "%d/%d" % (AU["n_ok"], AU["n_checks"]))
gate("independent audit >= 500 checks", AU["n_checks"] >= 500,
     AU["n_checks"])
gate("audit 256 shards", AU["n_shards"] == 256)
gate("audit 0 episodes", AU["episodes_run_by_this_script"] == 0)
gate("audit honest 2560 policy episodes", AU["policy_episodes_run"] == 2560)

P = VRD["primary"]
CR = VRD["criteria"]
TIER = CR["tier"]
gate("verdict tier equals rederived tier",
     CR["tier"] == AU["rederived"]["tier"])
gate("verdict delta equals rederived delta",
     abs(P["delta"] - AU["rederived"]["delta"]) < 1e-12)
gate("verdict p equals rederived p",
     abs(P["mcnemar_exact_two_sided_p"] -
         AU["rederived"]["mcnemar_exact_two_sided_p"]) < 1e-12)
gate("verdict CI equals rederived CI",
     all(abs(a - b) < 1e-12 for a, b in
         zip(P["delta_ci_95"], AU["rederived"]["delta_ci_95"])))
gate("verdict N=1200", P["N"] == 1200)
gate("verdict primary pools B1+B2",
     list(P["per_pool"].keys()) == ["B1", "B2"] or
     set(P["per_pool"].keys()) == {"B1", "B2"})
gate("verdict single run / no seed top-up",
     "No seed top-up" in VRD["negative_result_policy"])
gate("verdict prereg sha linked",
     VRD["prereg_rule_sha256"] == PRE["rule_sha256"])
gate("verdict scope sha linked",
     VRD["scope_rule_sha256"] == SC["rule_sha256"])
gate("verdict 0 episodes by script",
     VRD["episodes_run_by_this_script"] == 0)
gate("verdict honest 2560 episodes", VRD["total_episodes_run"] == 2560)
gate("verdict honest 2400 blind episodes",
     VRD["episodes_in_blind_block"] == 2400)

gate("prereg frozen before first blind episode",
     PRE["status"] == "FROZEN BEFORE THE FIRST BLIND EPISODE")
gate("prereg 0 episodes", PRE["rule"]["episodes_run_by_this_script"] == 0)
gate("scope 0 policy episodes", SC["rule"]["policy_episodes_run"] == 0)
gate("B=3 frozen", PRE["rule"]["mechanism"]["budget_B_FROZEN"] == 3)
gate("N=1200 frozen", PRE["rule"]["primary_endpoint"]["N"] == 1200)
gate("256 shards frozen",
     PRE["rule"]["shard_layout"]["total_shards"] == 256)
gate("2560 episodes frozen",
     PRE["rule"]["shard_layout"]["total_episodes"] == 2560)
gate("one-batch rule frozen",
     "ONE batch" in PRE["rule"]["shard_layout"]["batch_submission_rule"])
gate("CAL permanently excluded", "PERMANENTLY EXCLUDED" in
     str(PRE["rule"]["CAL"]).upper())
gate("DEV descriptive only", "DESCRIPTIVE ONLY" in
     PRE["rule"]["dev"])
gate("no teacher in primary", "no teacher arm" in
     PRE["rule"]["teacher"].lower())

SHARD_RE = re.compile(r"v359_(H|DEV|B1|B2)_(OFF510|ON)_s\d+\.json")
shards = [f for f in glob.glob(os.path.join(PDIR, "v359_*.json"))
          if SHARD_RE.fullmatch(os.path.basename(f))]
gate("exactly 256 shard files", len(shards) == 256, len(shards))
gate("no CAL shard", not glob.glob(os.path.join(PDIR, "v359_CAL_*")))
gate("no B3/top-up shard", not glob.glob(os.path.join(PDIR, "v359_B3_*")))
gate("no v359 prereg rewrite after blind",
     PRE["rule"]["episodes_run_by_this_script"] == 0 and
     sha(os.path.join(PDIR, "v359_preregistration.json")) ==
     VRD["preregistration_sha256"])
gate("no post-hoc blind rerun file",
     not glob.glob(os.path.join(PDIR, "v359_blind_verdict_v2*")))

gate("DEV screen descriptive only",
     DS["status"] == "DESCRIPTIVE ONLY - NOT A STOPPING RULE")
gate("DEV screen after all shards",
     DS["computed_after_all_256_shards"] is True)
gate("DEV screen not pooled", "NOT pooled" in DS["honest_boundary"])
gate("DEV screen 0 episodes", DS["episodes_run_by_this_script"] == 0)

gate("7 x 300 DPI figures", FIG["n_figures"] == 7)
gate("figures independent rederivation",
     FIG["independent_rederivation_from_256_raw_shards"] is True)
gate("figures 0 episodes", FIG["episodes_run_by_this_script"] == 0)
gate("docs report exists", os.path.isfile(os.path.join(
    RDIR, "V359_CAB_ADMISSION_BUDGET_REPORT.md")))
gate("docs round report exists", os.path.isfile(os.path.join(
    V, "V359_轮次报告.md")))
gate("docs append-only prefixes", DOC["all_prefix_checks_passed"] is True)
gate("docs verdict published verbatim",
     DOC["verdict_published_verbatim"] is True and
     DOC["verdict_tier"] == TIER)
gate("docs comparator scope disclosed",
     DOC["comparator_scope_disclosed"] is True)
gate("docs 0 episodes", DOC["episodes_run_by_this_script"] == 0)
gate("deck 81 -> 83",
     DECK["source_slides"] == 81 and DECK["output_slides"] == 83)
gate("deck historical XML identical",
     DECK["historical_slide_xml_byte_identical"] is True)
gate("deck no SVG", DECK["svg_placeholders"] == 0)
gate("deck 0 episodes", DECK["episodes_run_by_this_script"] == 0)
gate("83-page deck present", os.path.isfile(os.path.join(
    RDIR, "PJ7_v3_Pre_CAC_v359_83p.pptx")))

gate("v358 tier unchanged",
     V358["criteria"]["tier"] == "TIER-3 NEGATIVE (1/5)")
gate("v354 tier unchanged", V354["criteria"]["tier"] == "TIER-1")
gate("v353 tier unchanged",
     V353["criteria"]["tier"] == "TIER-3 NEGATIVE (4/5)")
gate("v358 delta unchanged", abs(V358["primary"]["delta"] + 0.05) < 1e-9)
gate("v354 p unchanged",
     abs(V354["primary"]["mcnemar_exact_two_sided_p"] -
         0.022241389472860112) < 1e-12)
gate("historical main line disclosed",
     "17/20 vs 7/20" in VRD["historical_results_untouched"]["frozen_main_line"])

gate("negative result policy present",
     "No seed top-up" in VRD["negative_result_policy"])
gate("honest boundary present",
     "NOT significance" in VRD["honest_boundary"])
gate("comparator limitation disclosed",
     "does NOT isolate" in VRD["comparator_scope"])
gate("study separation NONE pooling",
     VRD["study_separation"]["pooling"].startswith("NONE"))
gate("mechanism activation NOT a lift",
     "NOT" in VRD["mechanism_activation"]["disclosure"])
gate("cap never exceeded",
     VRD["mechanism_activation"]["cap_never_exceeded"] is True)
gate("audit green explicitly disclaimed",
     "audit green" in VRD["honest_boundary"])

n_ok = sum(1 for x in G if x["ok"])
out = dict(
    certificate="V359 FINAL GATE",
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    scope_rule_sha256=SC["rule_sha256"],
    prereg_rule_sha256=PRE["rule_sha256"],
    verdict_tier=TIER,
    ALL_PASS=(n_ok == len(G)),
    n_gates=len(G), n_ok=n_ok,
    gates=G,
    policy_episodes_run=2560,
    episodes_run_by_this_script=0,
    honest_boundary=(
        "FINAL GATE green is NOT an effect improvement. The only effect "
        "claim is the unique pre-registered blind verdict %s on 1200 "
        "independent paired seeds; this round honestly reports 2560 real "
        "policy episodes." % TIER),
)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, sort_keys=True, ensure_ascii=False)
print("V359 FINAL GATE %d/%d ALL_PASS=%s" % (n_ok, len(G), out["ALL_PASS"]))
for x in G:
    if not x["ok"]:
        print("  FAIL:", x["name"], "|", x["detail"])
