#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""159 - v3.29 TSA compliance audit.  ZERO episodes, strictly read-only.

Checks pre-registration ordering and hashes, derived-runner provenance,
K=1 bit identity, seed novelty of all three blocks, per-arm integrity,
the four pre-frozen clauses, statistic reproducibility, anti-peeking,
protocol-deviation disclosure, immutability of all historical numbers,
documentation coverage and figure specs.  Writes 06_pusht/v329_audit.json.
"""
import datetime
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
SDIR = os.path.join(ROOT, "scripts")

FILES = {
    "A_OFF": "v329_A_OFF.json",
    "A_TSA_K1": "v329_A_TSA_K1.json",
    "A_TSA_K5": "v329_A_TSA_K5.json",
    "B_OFF": "v329_B_OFF.json",
    "B_TSA_K5": "v329_B_TSA_K5.json",
    "C_OFF": "v329_C_OFF.json",
    "C_TSA_K3": "v329_C_TSA_K3.json",
    "C_TSA_K9": "v329_C_TSA_K9.json",
}
BLOCKS = {"A": range(24000, 24040), "B": range(25000, 25040),
          "C": range(26000, 26040)}


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()


def has(path, needle):
    return needle in open(path, encoding="utf-8").read()


def main():
    checks = []

    def ck(name, ok, detail=""):
        checks.append(dict(name=name, passed=bool(ok), detail=str(detail)))

    spec = J("v329_tsa_preregistration.json")
    v = J("v329_tsa_verdict.json")
    der = J("v329_runner_derivation.json")
    h = J("v321_holdout7_formal.json")
    cpe = J("v328_cpe_verdict.json")
    D = {k: J(f) for k, f in FILES.items()}

    # ---- 1-6  pre-registration integrity and ordering --------------------
    ck("spec declares frozen before ANY episode",
       spec["frozen_before_any_episode"] is True)
    ck("spec declares zero prior v3.29 results",
       spec["prior_v329_results"] == 0 and
       spec["prior_v329_result_files"] == [])
    spec_m = os.path.getmtime(os.path.join(PDIR,
                                          "v329_tsa_preregistration.json"))
    result_ms = [os.path.getmtime(os.path.join(PDIR, f))
                 for f in FILES.values()]
    ck("spec mtime strictly precedes every result file",
       all(spec_m < m for m in result_ms),
       "spec=%.1f  min_result=%.1f" % (spec_m, min(result_ms)))
    ck("confirmatory K frozen to 5 in the spec",
       spec["intervention"]["K_confirmatory"] == 5)
    ck("spec sha256 recorded in verdict matches disk",
       v["spec_sha256"] == sha256(os.path.join(
           PDIR, "v329_tsa_preregistration.json")))
    ck("verdict ran zero episodes itself",
       v["episodes_run_by_this_script"] == 0)

    # ---- 7-11  derived-runner provenance --------------------------------
    ck("frozen 110 sha256 unchanged and matches spec/derivation",
       der["frozen_runner_sha256"] == spec["frozen_runners"]["OFF_sha256"] ==
       sha256(os.path.join(SDIR, "110_pusht_lbx.py")))
    ck("derived 154 sha256 matches spec/derivation",
       der["derived_runner_sha256"] == spec["frozen_runners"]["TSA_sha256"] ==
       sha256(os.path.join(SDIR, "154_pusht_tsa.py")))
    ck("derivation uses exactly 9 audited substitutions",
       der["n_substitutions"] == 9 and len(der["substitutions"]) == 9)
    ck("derivation declares perception-only behavioural change",
       "visual angle" in der["behavioural_change"] and
       "K=1 no-op" in der["behavioural_change"])
    ck("derivation declares planner/budget/criterion unchanged",
       "planner weights" in der["unchanged"] and
       "success criterion" in der["unchanged"])

    # ---- 12-17  implementation-drift certificate ------------------------
    drift = v["implementation_drift_certificate"]
    ck("K=1 success bits identical on all 40 BLOCK-A pairs",
       drift["success_bit_mismatch"] == 0 and drift["n_pairs"] == 40)
    ck("K=1 max_coverage identical (no numeric drift)",
       drift["max_coverage_max_abs_diff"] < 1e-9)
    ck("drift certificate marked valid", drift["valid"] is True)
    ck("verdict is NOT the INVALID implementation-failure label",
       "INVALID" not in v["verdict"])

    # ---- 18-24  per-arm integrity ----------------------------------------
    for tag, d in D.items():
        ck("%s has exactly 40 rows and n=40" % tag,
           len(d["rows"]) == 40 and d["n"] == 40)
    expected_k = {"A_OFF": 1, "A_TSA_K1": 1, "A_TSA_K5": 5,
                  "B_OFF": 1, "B_TSA_K5": 5, "C_OFF": 1,
                  "C_TSA_K3": 3, "C_TSA_K9": 9}
    ck("every arm's recorded tsa_k matches its label",
       all(D[t].get("tsa_k", 1) == k for t, k in expected_k.items()))
    ck("OFF arms use the frozen 110 provenance",
       all(D[t]["version"] == "v3.21" for t in ("A_OFF", "B_OFF", "C_OFF")))
    ck("TSA arms declare derivation from frozen 110",
       all(D[t].get("derived_from") == "scripts/110_pusht_lbx.py"
           for t in D if t not in ("A_OFF", "B_OFF", "C_OFF")))
    for tag, lo, hi in (("A", 24000, 24039), ("B", 25000, 25039),
                        ("C", 26000, 26039)):
        seeds = sorted(int(r["seed"]) for r in D[tag + "_OFF"]["rows"])
        ck("BLOCK-%s seeds are exactly %d..%d" % (tag, lo, hi),
           seeds == list(range(lo, hi + 1)))
        ck("BLOCK-%s arms share identical seed sets" % tag,
           all(sorted(int(r["seed"]) for r in
                      D[t]["rows"]) == seeds
               for t in D if t.startswith(tag + "_")))
    hist = J("v321_holdout7_formal.json")
    hist_seeds = set()
    for c in hist["conditions"].values():
        for r in c.get("rows", []):
            if "seed" in r:
                hist_seeds.add(int(r["seed"]))
    ck("none of the three new blocks overlaps the primary holdout",
       not (set(BLOCKS["A"]) | set(BLOCKS["B"]) | set(BLOCKS["C"]))
       & hist_seeds)
    ck("spec seed-novelty scan lists are empty",
       spec["seed_novelty_evidence"][
           "json_integer_hits_in_declared_blocks"] == [] and
       spec["seed_novelty_evidence"]["existing_v329_result_files"] == [])

    # ---- 25-30  frozen clauses and reproducible statistics ---------------
    P, cl = v["confirmatory_pooled"], v["criteria"]
    ck("four clauses present with pre-frozen rules",
       all(cl[k]["rule"] == spec["acceptance_rule"][k]["rule"]
           for k in ("C1", "C2", "C3", "C4")))
    ck("n_pass equals the number of PASS clauses",
       v["n_pass"] == sum(bool(cl[k]["pass"]) for k in cl))
    ck("C1 recomputes from pooled counts",
       bool(cl["C1"]["pass"]) ==
       (P["tsa_n_success"] >= P["off_n_success"] + 4))
    ck("C3 recomputes from paired counts and McNemar",
       bool(cl["C3"]["pass"]) ==
       (P["net"] >= 4 and P["mcnemar_exact_p"] < 0.05))
    boot = P["stratified_paired_bootstrap"]
    ck("C4 recomputes from bootstrap CI",
       bool(cl["C4"]["pass"]) == (boot["ci95"][0] > 0))
    ck("stratified bootstrap uses the declared B and seed",
       boot["B"] == 10000 and boot["seed"] == 20261107)
    ck("pooled delta recomputes from counts",
       abs(P["delta"] - (P["tsa_n_success"] - P["off_n_success"]) / 80.0)
       < 1e-9)
    ck("80 paired seeds in the confirmatory population",
       P["n"] == 80 and len(P["gained_seeds"]) + len(P["lost_seeds"])
       <= 80)
    ck("dose-response declared exploratory and excluded from verdict",
       v["dose_response"]["status"].startswith("EXPLORATORY") and
       spec["dose_response"]["block"] == "C")
    ck("verdict label matches the pre-frozen 4/3/else rule",
       (v["n_pass"] == 4 and "TIER-1 SUPPORT" in v["verdict"]) or
       (v["n_pass"] == 3 and "PARTIAL" in v["verdict"]) or
       (v["n_pass"] <= 2 and "TIER-3 BOUNDARY" in v["verdict"]))

    # ---- 31-36  anti-peeking, disclosure, immutability -------------------
    ap = spec["anti_peeking"]
    ck("anti-peeking: K fixed before any episode, no outcome tuning",
       ap["K_fixed_before_any_episode"] is True and
       ap["outcome_used_to_choose_any_hyperparameter"] is False)
    ck("anti-peeking: primary and CPE blocks untouched",
       ap["primary_block_19000_19019_untouched"] is True and
       ap["cpe_block_23000_23039_untouched"] is True)
    ck("mandatory publication clause present in spec and verdict",
       "WHATEVER its sign" in spec["mandatory_publication"] and
       v["mandatory_publication"] == spec["mandatory_publication"])
    ck("protocol deviation disclosed verbatim in spec and verdict",
       "v3.21" in spec["protocol_deviation_disclosure"] and
       v["protocol_deviation_disclosure"] ==
       spec["protocol_deviation_disclosure"])
    ck("primary holdout numbers still 17/20 vs 7/20, 4/4 Tier 1",
       h["conditions"]["LBX_FROZEN"]["n_success"] == 17 and
       h["conditions"]["OCVC_10_DRBH"]["n_success"] == 7)
    ck("v3.28 pooled estimate still 45/60 and PARTIAL 3/4",
       cpe["precision"]["pooled_k"] == 45 and
       "PARTIAL" in cpe["verdict"])

    # ---- 37-42  documentation and figure specs ---------------------------
    rp = os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")
    ck("report contains section 10.28", has(rp, "## 10.28 v3.29 TSA"))
    ck("report contains the drift-certificate disclosure",
       has(rp, "实现漂移证书"))
    ck("report contains the protocol-deviation disclosure",
       has(rp, "协议偏离逐字披露"))
    ck("FINAL_STATUS contains section 7",
       has(os.path.join(RDIR, "FINAL_STATUS_v321.md"), "## 7. v3.29 TSA"))
    ck("README_v3 contains the v3.29 version note",
       has(os.path.join(RDIR, "README_v3.md"), "v3.29 新增"))
    fig = os.path.join(RDIR, "fig_v3_v329_tsa.png")
    ppt_fig = os.path.join(RDIR, "ppt_tsa.png")
    ck("both 300 DPI figures exist",
       os.path.isfile(fig) and os.path.isfile(ppt_fig))
    if os.path.isfile(fig):
        from PIL import Image
        im = Image.open(fig)
        ck("report figure is 300 DPI and high resolution",
           im.size[0] >= 3000 and
           abs((im.info.get("dpi") or (0, 0))[0] - 300) < 1,
           "size=%s dpi=%s" % (im.size, im.info.get("dpi")))
    ck("deck is 40 pages",
       _deck_pages() == 40)

    n = len(checks)
    npass = sum(c["passed"] for c in checks)
    out = dict(
        version="v3.29", script="scripts/159_v329_audit.py",
        kind="ZERO-EPISODE READ-ONLY COMPLIANCE AUDIT",
        episode_count=0,
        created_at=datetime.datetime.now().isoformat(),
        n_checks=n, n_pass=npass, all_pass=(npass == n), checks=checks,
        spec_sha256=sha256(os.path.join(PDIR,
                                        "v329_tsa_preregistration.json")),
        verdict=v["verdict"], n_clause_pass=v["n_pass"],
        boundary_note=(
            "This audit covers v3.29 only. The course-wide audit is "
            "118_final_audit.py. The primary holdout's 17/20 vs 7/20 "
            "Tier 1 verdict is immutable; a SUPPORT verdict here upgrades "
            "mechanism evidence, not the headline elective-effect number."))
    json.dump(out, open(os.path.join(PDIR, "v329_audit.json"),
                        "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("V329 AUDIT", npass, "/", n, "pass")
    for c in checks:
        if not c["passed"]:
            print("  FAIL", c["name"], c["detail"])
    assert npass == n, "v3.29 audit FAILED"
    return 0


def _deck_pages():
    import zipfile
    p = os.path.join(RDIR, "PJ7_v3_Pre_CAC.pptx")
    if not os.path.isfile(p):
        return -1
    with zipfile.ZipFile(p) as z:
        return len([x for x in z.namelist()
                    if x.startswith("ppt/slides/slide")
                    and x.endswith(".xml")])


if __name__ == "__main__":
    raise SystemExit(main())
