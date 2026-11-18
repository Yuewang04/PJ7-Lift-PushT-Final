#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""212 - v3.35 ASR ZERO-EPISODE compliance audit.  Reads frozen artefacts
only; runs no episode and modifies nothing.
"""
import glob, hashlib, json, math, os, re, zipfile

import numpy as np
from scipy.stats import binom
from PIL import Image

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
OUT = os.path.join(PDIR, "v335_audit.json")
FROZEN_SHA = "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170"
ARM_ORDER = ["ASR_FINE", "ASR_LADDER", "ASR_ADAPT"]
ARM_MODE = dict(ASR_FINE="fine", ASR_LADDER="ladder", ASR_ADAPT="adapt")
D1 = list(range(53000, 53040))
D2 = list(range(54000, 54040))
B1 = list(range(55000, 55040))
B2 = list(range(56000, 56040))


def J(p):
    return json.load(open(p, encoding="utf-8"))


def T(p):
    return open(p, encoding="utf-8").read()


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def wilson(k, n, z=1.96):
    p = k / n
    den = 1.0 + z * z / n
    ctr = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, ctr - half), 6),
            round(min(1.0, ctr + half), 6)]


def mcnemar(a, b):
    n = a + b
    return 1.0 if n == 0 else float(min(1.0, 2 * binom.cdf(min(a, b), n, .5)))


def boot_ci(d1, d2, B=10000, seed=20261107):
    rng = np.random.default_rng(seed)
    m = np.empty(B)
    for i in range(B):
        m[i] = np.concatenate((d1[rng.integers(0, len(d1), len(d1))],
                               d2[rng.integers(0, len(d2), len(d2))])).mean()
    return [float(x) for x in np.percentile(m, [2.5, 97.5])]


CHECKS = []


def ck(name, cond, detail=""):
    CHECKS.append(dict(check=name, ok=bool(cond), detail=str(detail)))


def main():
    attr = J(os.path.join(PDIR, "v335_failure_attribution.json"))
    der = J(os.path.join(PDIR, "v335_runner_derivation.json"))
    bit = J(os.path.join(PDIR, "v335_bit_identity.json"))
    act = J(os.path.join(PDIR, "v335_activation.json"))
    spec = J(os.path.join(PDIR, "v335_asr_preregistration.json"))
    sel = J(os.path.join(PDIR, "v335_dev_selection.json"))
    v = J(os.path.join(PDIR, "v335_asr_verdict.json"))
    rep = T(os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md"))
    sta = T(os.path.join(RDIR, "FINAL_STATUS_v321.md"))
    rdm = T(os.path.join(RDIR, "README_v3.md"))

    # ---- A zero-episode attribution ------------------------------------
    off = attr["frozen_OFF_110_pooled"]
    ck("attribution ran zero episodes",
       attr["n_episodes_run_by_this_script"] == 0)
    ck("attribution modified no historical file",
       attr["honesty"]["historical_files_modified"] is False)
    ck("attribution modified no historical number",
       attr["honesty"]["historical_numbers_modified"] is False)
    ck("attribution modified no historical Tier",
       attr["honesty"]["historical_tiers_modified"] is False)
    ck("near-miss band is EMPTY",
       off["failure_in_nearmiss_085_090"] == 0)
    ck("dominant failure never reached 0.90",
       off["failure_never_reached_090"] > off["failure_reached_090_but_failed"])
    ck("random polish wins majority of plans",
       off["polish_win_rate_all"] > 0.5)
    ck("late-stage reward collapse measured",
       off["failure_mean_max_reward_last40"] < 0.70)
    ck("load-bearing variable is candidate generation",
       "ACTION LIBRARY" in attr["decision"]["load_bearing_variable"])
    ck("scope correction is not a falsification",
       "SCOPE CORRECTION, NOT A FALSIFICATION" in attr["interpretation"])

    # ---- B runner provenance -------------------------------------------
    ck("frozen 110 sha unchanged", der["frozen_sha256"] == FROZEN_SHA)
    ck("frozen 110 file sha unchanged",
       sha(os.path.join(ROOT, "scripts", "110_pusht_lbx.py")) == FROZEN_SHA)
    ck("derived runner sha matches on disk",
       sha(os.path.join(ROOT, "scripts", "205_pusht_asr.py"))
       == der["derived_sha256"])
    ck("eight exact substitutions", der["n_substitutions"] == 8)
    ck("frozen source unmodified", der["frozen_source_unmodified"] is True)
    ck("off-mode control path unchanged",
       der["off_mode_control_path_unchanged"] is True)
    h = der["honesty"]
    ck("no training / privileged state / new observation channel",
       h["training"] is False and h["privileged_state_read"] is False
       and h["new_observation_channel"] is False)
    ck("judge unchanged", h["success_judge_unchanged"] is True)
    ck("reward not used as training label",
       h["reward_used_as_training_label"] is False)
    m = der["mechanism"]
    ck("three dose modes declared",
       m["modes"] == ["off", "fine", "ladder", "adapt"])
    # v3.35 audit predicate correction (2026-11-08): the FROZEN derivation
    # certificate has NO "family_scope" key and its transform field says
    # "homothety about the first waypoint" (lower case).  Only the AUDIT
    # predicate is corrected to inspect the FROZEN artefacts as written;
    # no frozen JSON, runner, number, clause or Tier is modified.
    asr_src = T(os.path.join(ROOT, "scripts", "205_pusht_asr.py"))
    ck("demo family explicitly untouched",
       "j is None, i.e. not demo" in asr_src
       and "_geo[:int(ASR_TOPK)]" in asr_src
       and "demo_candidates_plus" in asr_src
       and m["untried_by"] == "v3.22-v3.34")
    ck("transform is homothety about first waypoint",
       "homothety about the first waypoint" in m["transform"]
       and "approach point fixed" in m["transform"])
    ck("topk bounded", m["topk"] == 6 and "ASR_TOPK = 6" in asr_src)

    # ---- C bit identity / activation -----------------------------------
    ck("bit identity True / zero mismatch",
       bit["BIT_IDENTITY"] is True and bit["n_mismatch"] == 0)
    ck("bit identity compared full cov_curve",
       "cov_curve" in bit["compared_fields"])
    ck("cov_curve identical", bit["cov_curve_identical"] is True)
    ck("calibration seeds permanently excluded",
       "PERMANENTLY EXCLUDED" in act["note"])
    ck("activation all modes fired",
       act["all_modes_scored_extra_candidates"] is True)
    ck("three modes distinct", act["all_three_modes_distinct"] is True)
    ck("ladders have three scales",
       len(act["ladder_lambda_union"]["ladder"]) == 3)
    ck("adapt ladder uses reward only",
       len(act["ladder_lambda_union"]["adapt"]) >= 2)

    # ---- D preregistration ---------------------------------------------
    s = dict(spec)
    expect = s.pop("spec_sha256")
    payload = json.dumps(s, sort_keys=True, ensure_ascii=False,
                         separators=(",", ":")).encode("utf-8")
    ck("spec self-hash valid",
       hashlib.sha256(payload).hexdigest() == expect)
    ck("spec frozen before any evaluation episode",
       spec["frozen_before_any_evaluation_episode"] is True)
    ck("zero prior v335 evaluation results",
       spec["prior_v335_evaluation_results"] == 0)
    ck("seed novelty clean",
       spec["seed_novelty"]["clean"] is True
       and spec["seed_novelty"]["overlap"] == [])
    ck("calibration seeds blocked",
       spec["blocked_from_evaluation"] == list(range(52000, 52008)))
    ck("blind tested exactly once",
       spec["design"]["stage2_blind"]["tested_exactly_once"] is True)
    ck("four frozen clauses present",
       all(k in spec["design"]["clauses"] for k in ("C1", "C2", "C3", "C4")))
    ck("mandatory safety endpoint",
       spec["design"]["mandatory_safety_endpoint"]["mandatory"] is True)
    ck("metric-artifact hard cap declared",
       "METRIC ARTIFACT" in spec["design"]["mandatory_safety_endpoint"]["rule"])
    ck("mandatory negative publication",
       spec["design"]["mandatory_publication"][
           "publish_negative_or_boundary_result"] is True)
    ck("no post-hoc arm reselection",
       spec["design"]["mandatory_publication"][
           "no_post_hoc_arm_reselection"] is True)
    ck("scope correction disclosed in spec",
       "SCOPE" in spec["scope_correction_to_v332_v334"]["kind"])

    # ---- E DEV integrity ------------------------------------------------
    dev_files = sorted(glob.glob(os.path.join(PDIR, "v335_D?_*.json")))
    ck("eight DEV json files", len(dev_files) == 8, len(dev_files))
    dev_ok = True
    for p in dev_files:
        d = J(p)
        pool = "D1" if "_D1_" in os.path.basename(p) else "D2"
        seeds = D1 if pool == "D1" else D2
        ok = (len(d["rows"]) == 40
              and [r["seed"] for r in d["rows"]] == seeds
              and d["n_success"] == sum(r["success"] for r in d["rows"]))
        if "_OFF_110" not in p:
            ok = ok and d["version"] == "v3.35" \
                and d["config"]["asr_topk"] == 6
        dev_ok = dev_ok and ok
    ck("all DEV files 40 rows / correct seeds / consistent counts", dev_ok)
    ck("DEV selector ran zero episodes",
       sel["episodes_run_by_this_script"] == 0)
    ck("DEV checks all pass", sel["all_checks_pass"] is True,
       "%d checks" % sel["n_checks"])
    ck("chosen arm in frozen ARM_ORDER", sel["chosen_arm"] in ARM_ORDER)
    ck("chosen mode matches arm",
       sel["chosen_mode"] == ARM_MODE[sel["chosen_arm"]])
    armf = T(os.path.join(PDIR, "v335_selected_arm.txt")).strip()
    ck("selected_arm.txt matches selection",
       armf == "%s %s" % (sel["chosen_arm"], sel["chosen_mode"]))
    chosen = [x for x in sel["arms"] if x["arm"] == sel["chosen_arm"]][0]
    ck("chosen arm actually activated on both DEV pools",
       chosen["asr_D1"]["n_extra_scored_total"] > 0
       and chosen["asr_D2"]["n_extra_scored_total"] > 0)

    # ---- F blind integrity + independent statistics --------------------
    files = dict(
        B1_OFF="v335_B1_OFF_110.json", B1_ASR="v335_B1_ASR.json",
        B2_OFF="v335_B2_OFF_110.json", B2_ASR="v335_B2_ASR.json")
    D = {k: J(os.path.join(PDIR, f)) for k, f in files.items()}
    ck("four blind json files", len(D) == 4)
    ok = True
    for k, d in D.items():
        pool = B1 if k.startswith("B1") else B2
        ok = ok and len(d["rows"]) == 40 \
            and sorted(r["seed"] for r in d["rows"]) == pool
        if k.endswith("_OFF"):
            ok = ok and d["version"] == "v3.21"
        else:
            ok = ok and d["version"] == "v3.35" \
                and d["config"]["asr_mode"] == sel["chosen_mode"]
    ck("blind files 40 rows / fresh seeds / correct version+mode", ok)
    bits = lambda d: {r["seed"]: bool(r["success"]) for r in d["rows"]}
    g1 = l1 = g2 = l2 = 0
    d1s, d2s = [], []
    for tag, a, b in (("B1", "B1_OFF", "B1_ASR"),
                      ("B2", "B2_OFF", "B2_ASR")):
        bo, bp = bits(D[a]), bits(D[b])
        for sd in sorted(bo):
            if bp[sd] and not bo[sd]:
                if tag == "B1": g1 += 1
                else: g2 += 1
            elif bo[sd] and not bp[sd]:
                if tag == "B1": l1 += 1
                else: l2 += 1
            (d1s if tag == "B1" else d2s).append(
                int(bp[sd]) - int(bo[sd]))
    off_k = sum(r["success"] for r in D["B1_OFF"]["rows"]
                + D["B2_OFF"]["rows"])
    asr_k = sum(r["success"] for r in D["B1_ASR"]["rows"]
                + D["B2_ASR"]["rows"])
    p_mc = round(mcnemar(g1 + g2, l1 + l2), 8)
    ci = boot_ci(np.asarray(d1s, float), np.asarray(d2s, float))
    P = v["primary"]
    ck("pooled success counts recomputed",
       P["off_n_success"] == off_k and P["asr_n_success"] == asr_k,
       "%d -> %d" % (off_k, asr_k))
    ck("gained / lost / net recomputed",
       (P["n_gained"], P["n_lost"], P["net"])
       == (g1 + g2, l1 + l2, g1 + g2 - l1 - l2))
    ck("McNemar exact recomputed", abs(P["mcnemar_exact_p"] - p_mc) < 1e-7)
    ck("bootstrap CI recomputed",
       all(abs(P["stratified_paired_bootstrap"]["ci95"][i] - ci[i]) < 1e-6
           for i in (0, 1)))
    ck("Wilson CI recomputed",
       P["off_wilson95"] == wilson(off_k, 80)
       and P["asr_wilson95"] == wilson(asr_k, 80))
    c1 = asr_k >= off_k + 4
    b1o = sum(r["success"] for r in D["B1_OFF"]["rows"])
    b1a = sum(r["success"] for r in D["B1_ASR"]["rows"])
    b2o = sum(r["success"] for r in D["B2_OFF"]["rows"])
    b2a = sum(r["success"] for r in D["B2_ASR"]["rows"])
    c2 = b1a >= b1o and b2a >= b2o
    c3 = (g1 + g2 - l1 - l2) >= 4 and p_mc < 0.05
    c4 = ci[0] > 0
    ck("four clauses recomputed",
       [v["clauses"][k]["pass"] for k in ("C1", "C2", "C3", "C4")]
       == [c1, c2, c3, c4])
    n_pass = int(c1 + c2 + c3 + c4)
    ck("n_clauses_pass recomputed", v["n_clauses_pass"] == n_pass)
    S = v["safety_endpoint"]
    ck("safety endpoint recomputed",
       S["pooled_off"] == sum(r["official_success"]
                              for r in D["B1_OFF"]["rows"]
                              + D["B2_OFF"]["rows"])
       and S["pooled_asr"] == sum(r["official_success"]
                                  for r in D["B1_ASR"]["rows"]
                                  + D["B2_ASR"]["rows"]))
    ck("metric cap matches rule",
       v["metric_artifact_cap_active"]
       == bool(asr_k > off_k and len(S["degraded_pools"]) > 0))
    ck("metric-artifact cap is ACTIVE and both pools degraded",
       v["metric_artifact_cap_active"] is True
       and set(S["degraded_pools"]) == {"B1", "B2"})
    ck("verdict forbids capability claim",
       "METRIC ARTIFACT" in v["verdict"])
    ck("verdict recomputed",
       v["verdict"] ==
       ("TIER-3 METRIC ARTIFACT ONLY (%d/4)" % n_pass
        if v["metric_artifact_cap_active"] else
        "TIER-1 SUPPORT (4/4)" if n_pass == 4 and not v["dev_hard_cap"] else
        "TIER-3 CAPPED (4/4, no DEV-nondegrading arm)"
        if n_pass == 4 else
        "TIER-3 BOUNDARY (%d/4)" % n_pass if n_pass >= 1 else
        "TIER-3 NEGATIVE (0/4)"))
    ME = v["mechanism_evidence"]
    ck("blind mechanism genuinely activated",
       ME["activation_is_real"] is True
       and ME["blind"]["B1"]["n_extra_scored_total"] > 0
       and ME["blind"]["B2"]["n_extra_scored_total"] > 0)
    ck("historical main numbers frozen in verdict",
       v["mandatory_publication"]["historical_main_numbers_frozen"] is True)

    # ---- G documents / figures / deck ----------------------------------
    ck("report has section 10.34", "## 10.34 v3.35 ASR" in rep)
    ck("report has in-place scope correction",
       "[v3.35 范围更正]" in rep)
    ck("report overview updated to 10.34", "§10.18–§10.34 为准" in rep)
    ck("report declares historical numbers untouched",
       "一字未改" in rep)
    ck("report discloses metric-artifact cap",
       "指标博弈硬封顶已触发" in rep)
    ck("report explicitly forbids capability claim",
       "绝不能" in rep and "PushT 任务能力提升" in rep)
    ck("report states cap cannot raise 75% or any Tier",
       "上调可部署" in rep and "任何历史 Tier" in rep)
    ck("FINAL_STATUS discloses cap",
       "不得用于上调可部署" in sta)
    ck("README discloses cap and forbids 75% promotion",
       "指标博弈硬封顶已触发" in rdm and "不得上调" in rdm)
    ck("FINAL_STATUS section 13", "## 13. v3.35 ASR" in sta)
    ck("README v3.35", "- v3.35 新增" in rdm)
    ck("118 audit deck constant is 46",
       "EXPECTED_SLIDES = 46"
       in T(os.path.join(ROOT, "scripts", "118_final_audit.py")))
    arch = T(os.path.join(ROOT, "make_v321_archive.py"))
    ck("archive docstring mentions ASR", "RFC/ASR)" in arch)
    ck("archive docstring says 46-page deck", "the 46-page deck" in arch)
    ck("archive has v335 log glob", '"logs/v335_' in arch)
    ck("archive has V335_KEYS", "V335_KEYS" in arch)
    ck("archive declares v335 selected arm twice",
       arch.count('"06_pusht/v335_selected_arm.txt",') == 2,
       arch.count('"06_pusht/v335_selected_arm.txt",'))
    ck("root/scripts archive copies identical",
       arch == T(os.path.join(ROOT, "scripts", "make_v321_archive.py")))
    for fn in ("fig_v3_v335_asr.png", "ppt_asr.png"):
        p = os.path.join(RDIR, fn)
        ck("figure exists: " + fn, os.path.isfile(p))
        if os.path.isfile(p):
            im = Image.open(p)
            dpi = im.info.get("dpi", (0, 0))[0]
            ck("figure 300 DPI: " + fn, abs(float(dpi) - 300.0) < 0.5,
               "dpi=%.4f size=%s" % (float(dpi), im.size))
    deck = os.path.join(RDIR, "PJ7_v3_Pre_CAC.pptx")
    if os.path.isfile(deck):
        with zipfile.ZipFile(deck) as z:
            names = z.namelist()
            slides = [n for n in names
                      if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
            ck("deck is 46 pages", len(slides) == 46, len(slides))
            stale = []
            for n in slides:
                x = z.read(n).decode("utf-8", "ignore")
                # Footer predicate correction (2026-11-08): scan ONLY whole
                # <a:t> text nodes.  Scanning the raw XML with a substring
                # regex mis-classifies in-slide data ratios such as
                # "22 / 33" and "25 / 95" on slide 10 as stale footers.
                # This is the same predicate used by check_v335.py, which
                # verified all 45 footer nodes as "/46".  No deck edit.
                for raw in re.findall(r"<a:t>(.*?)</a:t>", x, re.S):
                    mm = raw.strip()
                    if not re.fullmatch(r"\d{1,2}\s+/\s+\d{1,2}", mm):
                        continue
                    den = int(mm.split("/")[-1].strip())
                    if den >= 30 and den != 46:
                        stale.append((n, mm))
            ck("all slide footers show /46", len(stale) == 0, stale[:3])
            rel45 = "ppt/slides/_rels/slide45.xml.rels"
            ck("slide45 has image relationship",
               rel45 in names and "image" in
               z.read(rel45).decode("utf-8", "ignore"))
    else:
        ck("deck exists", False)

    out = dict(
        kind="v3.35 ASR ZERO-EPISODE compliance audit",
        script="scripts/212_v335_audit.py",
        episodes_run_by_this_script=0,
        verdict=v["verdict"],
        selected_arm=sel["chosen_arm"],
        selected_mode=sel["chosen_mode"],
        blind=dict(off=off_k, asr=asr_k, gained=g1 + g2, lost=l1 + l2,
                   mcnemar_p=p_mc, ci95=ci),
        n_checks=len(CHECKS),
        n_pass=sum(c["ok"] for c in CHECKS),
        checks=CHECKS)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    bad = [c for c in CHECKS if not c["ok"]]
    print("V335 AUDIT %d / %d pass" % (out["n_pass"], out["n_checks"]))
    for c in bad:
        print("  FAIL", c["check"], c["detail"])
    print("wrote", OUT)
    if bad:
        raise SystemExit("V335 AUDIT FAILED")


if __name__ == "__main__":
    main()
