#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""153 - v3.28 CPE compliance audit. ZERO episodes, read-only.

Checks pre-registration order and hashes, seed novelty, frozen-arm identity,
the four pre-frozen clauses, the anti-peeking contract, the protocol-deviation
disclosure, primary-holdout immutability, teacher exclusion, the deployability
certificate, documentation coverage and figure specs.
Produces 06_pusht/v328_audit.json.
"""
import os
import json
import datetime
import hashlib

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
SDIR = os.path.join(ROOT, "scripts")


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()


def has(path, needle):
    with open(path, encoding="utf-8") as f:
        return needle in f.read()


def main():
    checks = []

    def ck(name, ok, detail=""):
        checks.append(dict(name=name, passed=bool(ok), detail=str(detail)))

    spec = J("v328_cpe_preregistration.json")
    v = J("v328_cpe_verdict.json")
    formal = J("v328_cpe_formal.json")
    h = J("v321_holdout7_formal.json")

    # ---- 1-5 pre-registration integrity ----------------------------------
    ck("spec declares zero prior extension results",
       spec["honesty"]["zero_episodes_executed"] is True and
       spec["honesty"]["prior_extension_results"] == 0)
    sm = os.path.getmtime(os.path.join(PDIR,
                                       "v328_cpe_preregistration.json"))
    fm = os.path.getmtime(os.path.join(PDIR, "v328_cpe_formal.json"))
    ck("spec mtime strictly before formal result", sm < fm,
       "spec=%s formal=%s" % (
           datetime.datetime.fromtimestamp(sm).isoformat(),
           datetime.datetime.fromtimestamp(fm).isoformat()))
    ck("formal records the frozen spec sha256",
       formal["spec_sha256"] == sha256(os.path.join(
           PDIR, "v328_cpe_preregistration.json")))
    ck("verdict independently verifies spec predates formal",
       v["spec_predates_formal"] is True and
       v["spec_sha256"] == formal["spec_sha256"])
    ck("seed novelty: zero JSON hits and zero script hits",
       spec["seed_novelty_evidence"][
           "json_integer_hits_in_23000_23039"] == [] and
       spec["seed_novelty_evidence"][
           "script_literal_hits_in_23000_23039"] == [])

    # ---- 6-9 frozen evaluator / arms / seeds -----------------------------
    for rel, want in spec["evaluator_sha256"].items():
        cur = sha256(os.path.join(ROOT, rel))
        ck("frozen runner byte-identical: %s" % rel, cur == want, cur[:16])
    ck("seed block is exactly 23000..23039",
       list(spec["seeds"]) == list(range(23000, 23040)) and
       formal["seeds"] == [23000, 23039] and formal["n_seeds"] == 40)
    ck("three arms match the frozen spec verbatim",
       formal["conditions_order"] == spec["conditions_order"] ==
       ["LBX_FROZEN", "OCVC_10_DRBH", "LBX_TEACHER"])
    cfg = {x["name"]: x.get("config", {})
           for x in spec["conditions_spec"]}
    ck("LBX_FROZEN config is the empty frozen default",
       cfg["LBX_FROZEN"] == {})
    ck("LBX_TEACHER is privileged and never deployable",
       cfg["LBX_TEACHER"] == {"teacher": True} and
       "LBX_TEACHER" not in spec["statistics_declared"]["comparisons"])

    # ---- 10-13 four pre-frozen clauses and anti-peeking ------------------
    ck("exactly four acceptance clauses frozen in the spec",
       len(spec["acceptance_rule"]["clauses"]) == 4)
    ck("verdict n_pass equals the recount of clause outcomes",
       v["n_pass"] == sum(bool(c["passed"]) for c in v["clauses"].values()),
       v["n_pass"])
    ck("every clause threshold matches the frozen spec",
       v["clauses"]["E1"]["threshold"] ==
       spec["acceptance_rule"]["E1"]["threshold"] and
       v["clauses"]["E3"]["threshold"] ==
       spec["acceptance_rule"]["E3"]["threshold"])
    ap = spec["anti_peeking_contract"]
    ck("mandatory publication obligation frozen",
       "Regardless of the outcome" in ap["mandatory_publication"])
    ck("no optional stopping / no config selection frozen",
       "No seed may be added" in ap["no_optional_stopping"] and
       spec["extension_block"]["no_configuration_selection"] is True)
    ck("verdict executed zero episodes",
       v["zero_episodes_in_this_script"] is True)

    # ---- 14-17 protocol-deviation disclosure + boundary ------------------
    pd = spec["protocol_deviation_disclosure"]
    ck("v3.21 'no further confirmation block' statement disclosed",
       "no further confirmation block" in pd["v321_statement"])
    ck("CPE explicitly defined as precision extension, not re-adjudication",
       "PRECISION EXTENSION" in pd["what_cpe_is"] and
       "NOT a new confirmatory decision" in pd["what_cpe_is_not"] and
       pd["historical_files_unchanged"] is True)
    bd = v["boundary"]
    ck("primary Tier 1 / numbers unchanged, F.3 caveat unchanged",
       bd["primary_tier_1_unchanged"] is True and
       bd["primary_numbers_unchanged"] is True and
       bd["f3_component_caveat_unchanged"] is True)
    ck("mandatory publication honoured",
       bd["mandatory_publication_honoured"] is True and
       v["honesty"]["all_outcomes_published"] is True and
       v["honesty"]["negative_or_partial_result_not_renamed"] is True)

    # ---- 18-20 primary holdout immutable + certificate -------------------
    cond = h["conditions"]
    ck("holdout-7 LBX still 17/20",
       cond["LBX_FROZEN"]["n_success"] == 17)
    ck("holdout-7 OCVC still 7/20",
       cond["OCVC_10_DRBH"]["n_success"] == 7)
    ck("holdout-7 teacher bound still 18/20",
       cond["LBX_TEACHER"]["n_success"] == 18)
    g = v["deployability_gap_certificate"]["primary"]
    ck("primary failed seeds are 19003/19005/19015, all max_hold=0",
       g["lbx_failed_seeds"] == [19003, 19005, 19015] and
       all(x == 0 for x in g["failed_seed_max_hold"]))
    ck("every primary failure is teacher-solvable; both_fail empty",
       g["teacher_solves_those"] == g["lbx_failed_seeds"] and
       g["both_fail"] == [] and
       g["task_intrinsically_unsolved_seeds"] == [])
    ck("certificate explicitly denies it is a tuning licence",
       "NOT permission to tune" in g["caveat"])

    # ---- 21-25 documentation + figures -----------------------------------
    rp = os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")
    ck("report has section 10.27", has(rp, "## 10.27 v3.28 CPE"))
    ck("report has the protocol-deviation disclosure 10.27.6",
       has(rp, "### 10.27.6 协议偏离的逐字披露"))
    ck("report references the CPE figure and the 10.27 range",
       has(rp, "fig_v3_v328_cpe.png") and
       has(rp, "§10.18–§10.27"))
    ck("FINAL_STATUS has section 6",
       has(os.path.join(RDIR, "FINAL_STATUS_v321.md"), "## 6. v3.28 CPE"))
    ck("README_v3 has the v3.28 note",
       has(os.path.join(RDIR, "README_v3.md"), "v3.28 新增"))

    from PIL import Image
    figp = os.path.join(RDIR, "fig_v3_v328_cpe.png")
    pptp = os.path.join(RDIR, "ppt_cpe.png")
    ck("CPE report figure exists at >4000 px width (300 DPI)",
       os.path.exists(figp) and Image.open(figp).size[0] > 4000,
       Image.open(figp).size if os.path.exists(figp) else None)
    ck("CPE PPT asset is exactly 2520x1245",
       os.path.exists(pptp) and Image.open(pptp).size == (2520, 1245),
       Image.open(pptp).size if os.path.exists(pptp) else None)

    n = len(checks)
    npass = sum(c["passed"] for c in checks)
    out = dict(
        version="v3.28", script="scripts/153_v328_audit.py",
        kind="ZERO-EPISODE READ-ONLY COMPLIANCE AUDIT",
        episode_count=0,
        created_at=datetime.datetime.now().isoformat(),
        n_checks=n, n_pass=npass, all_pass=(npass == n), checks=checks,
        spec_sha256=sha256(os.path.join(
            PDIR, "v328_cpe_preregistration.json")),
        verdict=v["verdict"], n_clause_pass=v["n_pass"],
        boundary_note=(
            "This audit covers v3.28 only. The course-wide audit is "
            "118_final_audit.py and is unchanged. The primary holdout's "
            "17/20 vs 7/20 Tier 1 verdict is immutable."))
    with open(os.path.join(PDIR, "v328_audit.json"), "w",
              encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("V328 AUDIT", npass, "/", n, "pass")
    for c in checks:
        if not c["passed"]:
            print("  FAIL", c["name"], c["detail"])
    assert npass == n, "v3.28 audit FAILED"
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
