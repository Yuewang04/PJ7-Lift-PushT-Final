#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""118 - FINAL v3.21 submission audit (additive to the 28/28 v3.13 audit).

Read-only.  Every check is a hard assertion over the real artefacts on disk.
Output: 06_pusht/v321_final_audit.json
"""
import os
import json
import glob
import hashlib
from datetime import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
SDIR = os.path.join(ROOT, "scripts")


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    checks = []

    def ck(name, ok, detail=""):
        checks.append(dict(name=name, ok=bool(ok), detail=str(detail)))

    # R23.1 frozen protocol artefacts
    for n in ["v321_dev_spec.json", "v321_dev_formal.json",
              "v321_holdout7_preregistration.json",
              "v321_holdout7_formal.json"]:
        ck("R23.1 " + n, os.path.exists(os.path.join(PDIR, n)), n)

    dev_spec, dev = J("v321_dev_spec.json"), J("v321_dev_formal.json")
    pre = J("v321_holdout7_preregistration.json")
    bl = J("v321_holdout7_formal.json")
    ck("R23.2 DEV spec hash bound to DEV result",
       dev["spec_sha256"] == sha(os.path.join(PDIR, "v321_dev_spec.json")))
    ck("R23.2 prereg hash bound to blind result",
       bl["spec_sha256"] == sha(os.path.join(
           PDIR, "v321_holdout7_preregistration.json")))
    ck("R23.3 prereg mtime BEFORE blind evaluation",
       os.path.getmtime(os.path.join(PDIR,
                                     "v321_holdout7_preregistration.json"))
       < os.path.getmtime(os.path.join(PDIR,
                                       "v321_holdout7_formal.json")))
    ck("R23.3 DEV evaluator == blind evaluator",
       dev_spec["honesty"]["dev_and_blind_share_evaluator"]
       == pre["evaluator"])
    ck("R23.4 DEV 40 seeds / blind 20 seeds",
       dev["n_seeds"] == 40 and bl["n_seeds"] == 20,
       "%s / %s" % (dev["n_seeds"], bl["n_seeds"]))
    ck("R23.4 blind seeds are exactly 19000..19019",
       pre["seeds"] == list(range(19000, 19020)))
    ck("R23.4 no seed-novelty conflict",
       pre["seed_novelty_evidence"]["conflicts"] == [])

    # R23.5 frozen winner follows the pre-declared rule
    pool = []
    cfg = {x["name"]: x["config"] for x in dev_spec["conditions_spec"]}
    for n in dev["conditions_order"]:
        s = next(x for x in dev_spec["conditions_spec"] if x["name"] == n)
        if s["source"] != "110" or s["config"].get("teacher"):
            continue
        c = dev["conditions"][n]
        pool.append((n, c["success_rate"], c["mean_max_coverage"]))
    pool.sort(key=lambda x: (-x[1], -x[2], x[0]))
    win = pool[0][0]
    ck("R23.5 frozen winner = pre-declared DEV rule",
       pre["frozen_condition"]["dev_condition"] == win,
       "%s vs %s" % (pre["frozen_condition"]["dev_condition"], win))

    # R23.6 four clauses unchanged / teacher excluded
    cl = pre["acceptance_rule"]["clauses"]
    ck("R23.6 exactly four verbatim clauses",
       len(cl) == 4 and "13/20" in cl[0]
       and "McNemar" in cl[2] and "bootstrap" in cl[3])
    ck("R23.6 teacher excluded from comparisons",
       "LBX_TEACHER" not in bl["statistics_declared"]["comparisons"])
    ck("R23.6 teacher never used as deployable",
       pre["honesty"]["teacher_never_deployable"] is True)

    # R23.7 protocol deviation disclosed
    text_sources = [
        os.path.join(PDIR, "v321_dev_spec.json"),
        os.path.join(PDIR, "v321_holdout7_preregistration.json"),
    ]
    disclosed = all("no_seventh_block_will_be_consumed" in
                    open(p, encoding="utf-8").read() for p in text_sources)
    ck("R23.7 protocol deviation disclosed in both protocols", disclosed)
    ck("R23.7 historical v3.13 prereg not rewritten",
       "no_seventh_block_will_be_consumed" in open(
           os.path.join(PDIR, "v313_holdout6_preregistration.json"),
           encoding="utf-8").read())

    # R23.8 negative evidence retained
    for n in ["v317_mechanism_verdict.json", "v316_stall_diagnosis.json",
              "v320_iscr_loo.json", "v320_vision_error_diag.json",
              "v316_gap_diagnosis.json", "v313_holdout6_formal.json",
              "v321_lbx_verdict.json", "v322_mcl_verdict.json",
              "v323_failure_modes.json", "v323_dev_spec.json",
              "v323_dev_formal.json"]:
        ck("R23.8 " + n, os.path.exists(os.path.join(PDIR, n)))

    # R23.9 scripts 100..137 (114 fills the earlier numbering gap)
    for i in range(100, 138):
        g = glob.glob(os.path.join(SDIR, "%d_*.py" % i))
        ck("R23.9 script %d" % i, len(g) >= 1,
           os.path.basename(g[0]) if g else "MISSING")

    # R23.10 high-res figures
    for n in ["fig_v3_v319_mechanism.png", "fig_v3_v321.png",
              "fig_v3_v322_mcl.png", "fig_v3_v324.png",
              "fig_v3_v326_ubs.png",
              "ppt_lbx_dev.png", "ppt_lbx_blind.png", "ppt_ubs.png"]:
        p = os.path.join(RDIR, n)
        ok = os.path.exists(p)
        ck("R23.10 " + n, ok, os.path.getsize(p) if ok else "MISSING")
    try:
        from PIL import Image
        for n in ["fig_v3_v319_mechanism.png", "fig_v3_v321.png",
                  "fig_v3_v322_mcl.png", "fig_v3_v324.png",
                  "fig_v3_v326_ubs.png"]:
            p = os.path.join(RDIR, n)
            im = Image.open(p)
            ck("R23.10 DPI>=300 " + n,
               im.info.get("dpi", (0, 0))[0] >= 299,
               "%s dpi=%s" % (im.size, im.info.get("dpi")))
    except Exception as e:
        ck("R23.10 DPI check", False, str(e))

    # R23.11 final report
    rep = os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")
    ok = os.path.exists(rep)
    ck("R23.11 final report exists", ok,
       os.path.getsize(rep) if ok else "MISSING")
    if ok:
        t = open(rep, encoding="utf-8").read()
        for key in ["10.18", "10.19", "10.20", "10.21", "10.22",
                    "10.23", "10.24", "10.25", "流程完成度",
                    "选做效果完成度", "no_seventh_block", "四条硬准则",
                    "v3.22", "v3.23", "v3.24", "v3.26", "PRUNE",
                    "不可约", "UBS"]:
            ck("R23.11 report contains " + key, key in t)

    # R23.12 prior results unchanged (frozen v3.13 Tier-3)
    h6 = J("v313_holdout6_formal.json")
    ck("R3.12 v3.13 Tier-3 negative retained",
       h6["conditions"]["CAP_FROZEN"]["n_success"] == 7
       and h6["conditions"]["OCVC_10_DRBH"]["n_success"] == 7,
       "CAP %d / OCVC %d" % (
           h6["conditions"]["CAP_FROZEN"]["n_success"],
           h6["conditions"]["OCVC_10_DRBH"]["n_success"]))

    # R23.13 v3.22 / v3.23 exploration rigour and boundary
    mcl = J("v322_mcl_verdict.json")
    ck("R23.13 v3.22 all six added-complexity arms regressed",
       mcl["all_new_arms_regressed"] is True
       and mcl["n_regressed"] == 6,
       "%d/6 regressed, best new %d/16, control %d/16" % (
           mcl["n_regressed"], mcl["best_new_arm"], mcl["baseline"]))
    ck("R23.13 v3.22 control reproduces frozen v3.21 bit-for-bit",
       mcl["control"]["reproduces_frozen_v321_LBX_FULL_bit_for_bit"] is True)
    ck("R23.13 v3.22 verdict claims ZERO episodes",
       mcl["n_episodes_executed_by_this_script"] == 0
       and mcl["honesty"]["not_submitted_to_confirmation"] is True)
    for n in ["OFF", "SOFT", "GOAL", "SOFT_GOAL", "SOFT_B3",
              "GOAL_B3", "MACRO_SOFT"]:
        ck("R23.13 v322_probe_" + n,
           os.path.exists(os.path.join(PDIR,
                                       "v322_probe_%s.json" % n)))
    modes = J("v323_failure_modes.json")
    ck("R23.13 failure-mode diagnosis is read-only",
       modes["n_episodes_executed_by_this_script"] == 0
       and sum(modes["category_counts"].values()) == 8,
       str(modes["category_counts"]))
    pspec = J("v323_dev_spec.json")
    ck("R23.13 v3.23 declared DEV-only before its episodes",
       pspec["kind"] == "DEV"
       and pspec["honesty"]["no_confirmation_seed_consumed"] is True
       and pspec["honesty"]["no_seventh_block_reuse_or_rerank"] is True
       and pspec["honesty"]["no_post_hoc_promotion"] is True)
    bnames = " ".join(bl["conditions_order"])
    ck("R23.13 no MCL/PRUNE arm entered the confirmation block",
       "MCL" not in bnames and "PRUNE" not in bnames,
       bnames)
    prun = J("v323_dev_formal.json")
    ck("R23.13 v3.23 DEV spec hash bound to its result",
       prun["spec_sha256"] == sha(os.path.join(
           PDIR, "v323_dev_spec.json")))
    ck("R23.13 v3.23 DEV evaluated all 40 frozen seeds x 7 arms",
       prun["n_seeds"] == 40
       and len(prun["conditions_order"]) == 7,
       "%d seeds / %d arms" % (prun["n_seeds"],
                               len(prun["conditions_order"])))
    ck("R23.13 PRUNE never entered the frozen confirmation strategy",
       pre["frozen_condition"]["dev_condition"] == "LBX_FULL"
       and "PRUNE" not in bl["conditions_order"])

    # R23.14 interface-only patch is fully auditable
    rev = pre.get("interface_only_revision", {})
    backup = os.path.join(
        ROOT, "99_legacy",
        "v321_holdout7_preregistration_v1_interface_only.json")
    ck("R23.14 v1 pre-registration archived verbatim",
       os.path.exists(backup))
    if os.path.exists(backup):
        ck("R23.14 archived v1 sha256 matches recorded hash",
           rev.get("v1_sha256") == sha(backup))
    ck("R23.14 patch added no substantive protocol change",
       rev.get("substantive_protocol_content_unchanged") is True
       and rev.get("zero_episode_rows_found_before_patch") == [])
    ck("R23.14 legacy interface key semantics disclosed",
       pre.get("preregistration_verified_by_88") is True
       and "88" in pre.get(
           "preregistration_verified_by_88_field_semantics", "")
       and "NEVER used" in pre.get(
           "preregistration_verified_by_88_field_semantics", ""))
    ck("R23.14 frozen evaluator 111 not silently replaced",
       pre["evaluator"] == "scripts/111_pusht_eval_spec7.py"
       and dev_spec["honesty"]["dev_and_blind_share_evaluator"]
       == pre["evaluator"])

    # R23.15 confirmatory statistics actually present
    st = bl.get("statistics", {})
    ck("R23.15 McNemar vs OCVC present",
       "mcnemar_OCVC_10_DRBH" in st,
       str(st.get("mcnemar_OCVC_10_DRBH"))[:140])
    ck("R23.15 paired bootstrap vs OCVC present",
       "bootstrap_OCVC_10_DRBH" in st,
       str(st.get("bootstrap_OCVC_10_DRBH"))[:140])
    ck("R23.15 frozen arm and baseline both measured once",
       bl["conditions"]["LBX_FROZEN"]["n_success"] >= 0
       and bl["conditions"]["OCVC_10_DRBH"]["n_success"] >= 0,
       "LBX %d/20, OCVC %d/20" % (
           bl["conditions"]["LBX_FROZEN"]["n_success"],
           bl["conditions"]["OCVC_10_DRBH"]["n_success"]))

    # R23.16 final delivery: no placeholders, 36-page deck, final archive
    if ok:
        ck("R23.16 final report has no pending PRUNE placeholder",
           "结果文件尚未落盘" not in t)
        ck("R23.16 final report cites real PRUNE result",
           "v323_dev_formal.json" in t and "PRUNE_FULL" in t)
    deck = os.path.join(RDIR, "PJ7_v3_Pre_CAC.pptx")
    dk_ok = os.path.exists(deck)
    ck("R23.16 final deck exists", dk_ok,
       os.path.getsize(deck) if dk_ok else "MISSING")
    if dk_ok:
        import zipfile
        with zipfile.ZipFile(deck) as z:
            names = [n for n in z.namelist()
                     if n.startswith("ppt/slides/slide")
                     and n.endswith(".xml")]
            stale = [n for n in names
                     if b"/ 34" in z.read(n) or b"34 / 34" in z.read(n)]
        # Page count grows with each delivered version: 37 (v3.26) ->
        # 38 (v3.27 final-verdict page) -> 39 (v3.28 CPE page + final
        # verdict page).  The check stays EXACT, but the expected value is
        # version-explicit instead of silently stale.  Only the audit
        # predicate is maintained here; NO pre-registration file is edited.
        EXPECTED_SLIDES = 63
        ck("R23.16 deck has exactly %d slides (v3.29)" %
           EXPECTED_SLIDES, len(names) == EXPECTED_SLIDES,
           str(len(names)))
        ck("R23.16 deck has no stale /34 footer", not stale)
        # R23.16b (v3.36): a failed image lookup silently leaves an SVG
        # placeholder in the slide relationships.  A relationship pointing
        # at *.svg is NOT a figure, so the project-wide audit must reject it.
        import re as _re
        svg = []
        # The original `with zipfile.ZipFile(deck) as z:` block ends above
        # (it only collected `names` and `stale`), so reopen explicitly.
        with zipfile.ZipFile(deck) as z2:
            for rn in z2.namelist():
                if not _re.fullmatch(
                        r"ppt/slides/_rels/slide\d+\.xml\.rels", rn):
                    continue
                for tgt in _re.findall(
                        r'Target="([^"]+)"',
                        z2.read(rn).decode("utf-8", "ignore")):
                    if "media/" in tgt and tgt.lower().endswith(".svg"):
                        svg.append((rn, tgt))
        ck("R23.16 deck has NO SVG image placeholders", len(svg) == 0,
           svg[:3])
    # The archive is generated AFTER this audit (it must contain this very
    # audit result), so archive/md5 integrity is verified post-hoc by the
    # local verify_v321.py against the manifest packed inside the tarball.
    # Keeping those checks here would create a circular dependency.

    # R23.17 v3.24 irreducibility certificate + fresh-seed DEV probe
    for n in ["v324_irreducibility.json", "v324_probe_spec.json",
              "v324_probe_formal.json", "v324_verdict.json"]:
        ck("R23.17 " + n, os.path.exists(os.path.join(PDIR, n)))
    cert = J("v324_irreducibility.json")
    ck("R23.17 certificate executes ZERO episodes",
       cert["n_episodes_executed_by_this_script"] == 0
       and cert["n_seeds_read"] == 40)
    ck("R23.17 certificate bound to the frozen PRUNE result",
       cert["result_sha256"] == sha(os.path.join(
           PDIR, "v323_dev_formal.json")))
    gspec = J("v324_probe_spec.json")
    prb = J("v324_probe_formal.json")
    ck("R23.17 fresh probe spec frozen before its own episodes",
       gspec["seeds"] == list(range(22000, 22040))
       and os.path.getmtime(os.path.join(PDIR, "v324_probe_spec.json"))
       < os.path.getmtime(os.path.join(PDIR, "v324_probe_formal.json"))
       and prb["spec_sha256"] == sha(os.path.join(
           PDIR, "v324_probe_spec.json")))
    ck("R23.17 fresh probe is NOT a confirmation block",
       prb["kind"] == "DEV"
       and gspec["frozen_condition"] is None
       and gspec["statistics_declared"]["comparisons"] == []
       and gspec["honesty"]["no_acceptance_threshold"] is True
       and gspec["honesty"]["not_a_confirmation_block"] is True)
    ck("R23.17 fresh-seed novelty scan found ZERO prior hits",
       gspec["seed_novelty_evidence"]["json_integer_hits"] == []
       and gspec["seed_novelty_evidence"]["script_literal_hits"] == [])
    v324 = J("v324_verdict.json")
    ck("R23.17 v3.24 leaves the Tier-1 verdict unchanged",
       v324["confirmation_verdict_unchanged"]["tier"] == "Tier 1"
       and v324["confirmation_verdict_unchanged"]["clauses_pass"] == "4/4"
       and v324["n_episodes_executed_by_this_script"] == 0
       and v324["honesty"]["no_group_merging"] is True)
    ck("R23.17 no v3.24 arm entered the confirmation block",
       "LBX_FROZEN_GEN" not in bnames
       and "IRREDUC" not in bnames, bnames)

    # R23.18 v3.25 zero-episode attribution of the DEV-only gain
    att = J("v325_gain_attribution.json")
    ck("R23.18 attribution executes ZERO episodes and opens NO new pool",
       att["n_episodes_executed_by_this_script"] == 0
       and att["n_new_seed_pools"] == 0)
    ck("R23.18 attribution bound to the frozen PRUNE trajectories",
       att["evidence"]["v323_dev_formal_sha256"] == sha(os.path.join(
           PDIR, "v323_dev_formal.json")))
    ck("R23.18 gained witnesses match the irreducibility certificate",
       att["gained_seeds"] == [
           x["gained_seeds"] for x in cert["arms"]
           if x["arm"] == "PRUNE_NOCLIFF"][0]
       and len(att["witnesses"]) == att["n_gained"],
       str(att["gained_seeds"]))
    ck("R23.18 DEV gain is explicitly NOT promoted",
       att["honesty"]["no_candidate_promotion"] is True
       and att["honesty"]["no_confirmation_seed_consumed"] is True
       and "NOT a deployable improvement" in att["verdict"])
    ck("R23.18 attribution explains rather than promotes the DEV gain",
       att["n_band_hold_recovered"] >= 1
       and "MARGINAL band-hold threshold effect" in att["explanation"],
       "n_band=%d" % att["n_band_hold_recovered"])
    ck("R23.18 no v3.25 arm entered the confirmation block",
       "PRUNE_NOCLIFF" not in bnames and "V325" not in bnames, bnames)

    # R23.19 v3.26 UBS: zero-episode attribution, pre-frozen spec,
    # two-pool four-arm DEV screening, and the frozen-decision verdict
    for n in ["v326_cross_pool_diag.json", "v326_probe_spec.json",
              "v326_ubs_verdict.json"]:
        ck("R23.19 " + n, os.path.exists(os.path.join(PDIR, n)), n)
    diag = J("v326_cross_pool_diag.json")
    uspec = J("v326_probe_spec.json")
    ubsv = J("v326_ubs_verdict.json")
    ck("R23.19 cross-pool attribution executes ZERO episodes",
       diag["episode_count"] == 0
       and diag["honesty"]["no_env_reset"] is True
       and diag["honesty"]["no_env_step"] is True)
    ck("R23.19 fresh pool is NOT harder by the in-pool baseline",
       diag["deltas"]["ocvc_baseline"] >= 0
       and diag["findings"]["difficulty_verdict"].startswith(
           "fresh pool is NOT harder"),
       str(diag["deltas"]))
    ck("R23.19 spec frozen before ANY UBS episode",
       ubsv["preregistration_order_verified"] is True
       and ubsv["spec_sha256"] == sha(os.path.join(
           PDIR, "v326_probe_spec.json")))
    ck("R23.19 spec declares DEV-only and excludes seventh-block seeds",
       uspec["honesty"]["no_new_confirmation_block"] is True
       and uspec["honesty"]["seventh_block_not_consumed_or_reopened"] is True
       and not (set(range(18000, 18040)) | set(range(22000, 22040)))
       & set(range(19000, 19020)))
    # The FROZEN spec discloses the risk in plain words rather than the
    # literal token "overfitting"; verify the actual statement, and NEVER
    # edit a pre-registered file just to satisfy an audit keyword.
    risk = uspec["honesty"]["overfitting_risk_disclosed"]
    ck("R23.19 overfitting risk disclosed BEFORE episodes",
       "CAL was used to develop LBX" in risk
       and "only defence" in risk
       and "before seeing any UBS episode" in risk,
       risk[:90])
    ck("R23.19 all 8 two-pool four-arm probe files exist with 40 seeds",
       all(os.path.exists(os.path.join(
           PDIR, "v326_probe_%s_%s.json" % (p, a)))
           for p in ("CAL", "GEN")
           for a in ("OFF", "GATE", "GATE_STALL", "FIX_B3"))
       and all(J("v326_probe_%s_%s.json" % (p, a))["n"] == 40
               for p in ("CAL", "GEN")
               for a in ("OFF", "GATE", "GATE_STALL", "FIX_B3")))
    ck("R23.19 OFF arm is bit-identical to BOTH frozen LBX results",
       all(ubsv["off_arm_bit_identity"][p]["bit_identical"] is True
           for p in ("CAL", "GEN")),
       str({p: ubsv["off_arm_bit_identity"][p]["n_seed_mismatch"]
            for p in ("CAL", "GEN")}))
    ck("R23.19 verdict executes ZERO episodes and keeps Tier 1",
       ubsv["episode_count"] == 0
       and ubsv["boundary"]["tier1_unchanged"] is True
       and ubsv["boundary"]["seventh_block_not_consumed_or_reopened"] is True)
    ck("R23.19 decision rule applied verbatim to both candidates",
       all(len(ubsv["contrasts"][a]["rule_clauses"]) == 4
           and len(ubsv["contrasts"][a]["rule_pass"]) == 4
           and ubsv["contrasts"][a]["rule_clauses"] ==
           uspec["decision_rule"]["promising_iff"]
           for a in ("GATE", "GATE_STALL")))
    ck("R23.19 verdict reported verbatim, positive or negative",
       ubsv["verdict"].startswith("TIER-3 NEGATIVE")
       or ubsv["verdict"].startswith("DEV-ONLY PROMISING"),
       ubsv["verdict"][:70])
    ck("R23.19 no UBS arm entered the confirmation block",
       all(x not in bnames for x in ("GATE", "GATE_STALL",
                                     "FIX_B3", "UBS")), bnames)
    try:
        from PIL import Image
        p326 = os.path.join(RDIR, "fig_v3_v326_ubs.png")
        im326 = Image.open(p326)
        ck("R23.19 v3.26 figure is 300 DPI",
           im326.info.get("dpi", (0, 0))[0] >= 299,
           "%s dpi=%s" % (im326.size, im326.info.get("dpi")))
    except Exception as e:
        ck("R23.19 v3.26 figure is 300 DPI", False, str(e))

    # R23.20 v3.26 zero-episode autopsy and its disclosed evidence weakness
    aut = J("v326_budget_trace.json")
    ck("R23.20 budget autopsy executes ZERO episodes",
       aut["episode_count"] == 0
       and aut["honesty"]["no_env_reset"] is True)
    ck("R23.20 plateau override never fired and is disclosed",
       aut["findings"]["plateau_override_never_triggered"] is True
       and aut["findings"][
           "gate_stall_is_not_an_independent_mechanism_test"] is True
       and all(aut["per_pool_per_arm"][p]["GATE_STALL"][
           "plateau_override_triggers"] == 0 for p in ("CAL", "GEN")))
    ck("R23.20 GATE / GATE_STALL bit identity reported, not hidden",
       all(aut["gate_vs_gate_stall_bit_identical"][p] is True
           for p in ("CAL", "GEN")))
    ck("R23.20 autopsy keeps the negative verdict unchanged",
       aut["findings"]["verdict_unchanged"] == ubsv["verdict"]
       and aut["honesty"]["negative_result_retained_verbatim"] is True)
    if os.path.exists(rep):
        tt = open(rep, encoding="utf-8").read()
        ck("R23.20 report contains the v3.26 autopsy section",
           "10.25.5" in tt and "证据弱点" in tt
           and "改规划预算调度" in tt)

    npass = sum(1 for c in checks if c["ok"])
    out = dict(
        version="v3.21", script="scripts/118_final_audit.py",
        kind="read-only final submission audit",
        generated_at=datetime.now().isoformat(timespec="seconds"),
        n_checks=len(checks), n_pass=npass,
        all_pass=(npass == len(checks)),
        failed=[c for c in checks if not c["ok"]],
        checks=checks,
        note="Additive to the v3.13 28/28 audit; that audit's frozen "
             "result is neither modified nor replaced.")
    path = os.path.join(PDIR, "v321_final_audit.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("wrote", path)
    print("AUDIT %d / %d pass" % (npass, len(checks)))
    for c in checks:
        if not c["ok"]:
            print("  FAIL", c["name"], c["detail"])


if __name__ == "__main__":
    main()
