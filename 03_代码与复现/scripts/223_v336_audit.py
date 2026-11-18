#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""223 - v3.36 PAM ZERO-EPISODE compliance audit.

Reads frozen artefacts only; runs no episode and modifies nothing.
Recomputes every statistic and all FIVE frozen clauses independently.
"""
import glob, hashlib, io, json, math, os, re, zipfile

import numpy as np
from scipy.stats import binom
from PIL import Image

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
OUT = os.path.join(PDIR, "v336_audit.json")
FROZEN_SHA = "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170"
ARM_ORDER = ["PAM_LOW", "PAM_MID", "PAM_HIGH"]
D1 = list(range(58000, 58040))
D2 = list(range(59000, 59040))
B1 = list(range(60000, 60040))
B2 = list(range(61000, 61040))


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
    spec = J(os.path.join(PDIR, "v336_pam_preregistration.json"))
    der = J(os.path.join(PDIR, "v336_runner_derivation.json"))
    bit = J(os.path.join(PDIR, "v336_bit_identity.json"))
    act = J(os.path.join(PDIR, "v336_activation.json"))
    diag = J(os.path.join(PDIR, "v336_judge_conflict_diag.json"))
    sel = J(os.path.join(PDIR, "v336_dev_selection.json"))
    v = J(os.path.join(PDIR, "v336_pam_verdict.json"))
    rep = T(os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md"))
    sta = T(os.path.join(RDIR, "FINAL_STATUS_v321.md"))
    rdm = T(os.path.join(RDIR, "README_v3.md"))

    # ---- A frozen spec ---------------------------------------------------
    body = {k: x for k, x in spec.items() if k != "spec_sha256"}
    self_h = hashlib.sha256(json.dumps(
        body, sort_keys=True, ensure_ascii=False,
        separators=(",", ":")).encode("utf-8")).hexdigest()
    ck("spec content self-hash", self_h == spec["spec_sha256"])
    ck("spec file sha matches verdict",
       sha(os.path.join(PDIR, "v336_pam_preregistration.json"))
       == v["spec_file_sha256"])
    ck("prior v336 evaluation results == 0",
       spec["prior_v336_evaluation_results"] == 0)
    ck("frozen before any evaluation episode",
       spec["frozen_before_any_evaluation_episode"] is True)
    ck("seed novelty parsed and clean",
       spec["seed_novelty"]["clean"] is True
       and spec["seed_novelty"]["overlap"] == []
       and spec["seed_novelty"]["n_historical_declared_seeds"] > 1500)
    ck("CAL seeds permanently excluded",
       spec["blocked_from_evaluation"] == list(range(57000, 57008)))
    ck("C5 dual-judge Pareto pre-registered",
       "C5" in spec["design"]["clauses"]
       and "DUAL-JUDGE PARETO" in spec["design"]["clauses"]["C5"])
    ck("tier ceiling pre-declared, Tier-1 never reopened",
       "TIER-2 PROSPECTIVE SUPPORT" in spec["design"]["clauses"][
           "verdict_map"]["all_four_and_C5_no_cap"]
       and "NEVER" in spec["design"]["clauses"]["tier_note"])
    ck("mandatory publication of negative/boundary result",
       spec["design"]["mandatory_publication"][
           "publish_negative_or_boundary_result"] is True)

    # ---- B runner provenance ---------------------------------------------
    ck("frozen 110 sha unchanged",
       sha(os.path.join(ROOT, "scripts", "110_pusht_lbx.py"))
       == FROZEN_SHA == der["frozen_sha256"])
    ck("derived runner sha matches on disk",
       sha(os.path.join(ROOT, "scripts", "216_pusht_pam.py"))
       == der["derived_sha256"])
    ck("twelve exact substitutions", der["n_substitutions"] == 12)
    ck("frozen file not modified",
       der["honesty"]["frozen_file_modified"] is False)
    ck("no training / privileged state / new observation channel",
       all(der["honesty"][k] is False for k in
           ("training", "privileged_state_read",
            "new_observation_channel", "reward_used_as_training_label")))
    ck("judge unchanged", der["honesty"]["success_judge_unchanged"] is True)
    ck("gate strictly below the judge band",
       der["gate"]["PAM_GATE"] == 0.85
       and "float(c_now) < float(pam_gate)"
       in T(os.path.join(ROOT, "scripts", "216_pusht_pam.py")))
    ck("off-mode bit identity / zero mismatch",
       bit["bit_identity"] is True and bit["mismatch_count"] == 0)
    ck("bit identity compared full cov_curve",
       "cov_curve" in str(bit.get("note", ""))
       and bit["n_compared_fields"] >= 19)
    ck("three dose arms genuinely activated",
       act["activation_is_real"] is True
       and act["all_modes_scored_and_selected_memory"] is True
       and act["all_modes_updated_memory"] is True
       and act["three_arms_have_distinct_memory_signatures"] is True)
    ck("gate-close counter is descriptive, not a hidden clause",
       act["gate_closes_are_descriptive"] is True)

    # ---- C zero-episode judge-conflict attribution -----------------------
    ck("attribution ran zero episodes",
       diag.get("n_episodes_run", 0) == 0
       or diag["honesty"]["no_new_environment_episodes"] is True)
    ck("attribution changed no historical file/number/Tier",
       all(diag["honesty"][k] is False for k in
           ("historical_files_modified", "historical_numbers_modified",
            "historical_tiers_modified")))
    pool = diag["pooled"]
    ck("v3.35 decomposition reproduced",
       pool["net"] == 10 and pool["real_reachability_gains"] == 15
       and pool["boundary_conversions"] == 2
       and pool["dwell_rescues"] == 0)
    ck("official_success drop equals boundary conversions",
       pool["off_official_success"] - pool["asr_official_success"]
       == pool["boundary_conversions"])
    ck("two judges mutually exclusive within one episode",
       diag["judge_mutual_exclusion"]["read_as_text_only"] is True
       and "AT MOST ONE" in diag["judge_mutual_exclusion"]["statement"])

    # ---- D DEV -----------------------------------------------------------
    ck("DEV selector all checks pass", sel["all_checks_pass"] is True)
    ck("DEV selector spec sha matches",
       sel["spec_sha256"] == spec["spec_sha256"])
    ck("chosen arm in frozen ARM_ORDER",
       sel["chosen_arm"] in ARM_ORDER)
    ck("selected arm file agrees",
       T(os.path.join(PDIR, "v336_selected_arm.txt")).strip().split()
       == [sel["chosen_arm"], sel["chosen_mode"]])
    ck("no DEV arm was non-degrading -> hard cap",
       sel["no_nondegrading_arm"] is True
       and sel["blind_verdict_hard_capped_at_tier3"] is True)
    ck("chosen arm is not an implementation placebo",
       sel["selected_arm_is_implementation_placebo"] is False)
    ck("DEV results all 8 files with 40 rows on fresh seeds",
       all(os.path.isfile(os.path.join(PDIR, f)) for f in
           ["v336_%s_%s.json" % (p, a) for p in ("D1", "D2")
            for a in ("OFF_110",) + tuple(ARM_ORDER)])
       and len(glob.glob(os.path.join(PDIR, "v336_D?_*.json"))) == 8)

    # ---- E blind integrity ----------------------------------------------
    bf = sorted(glob.glob(os.path.join(PDIR, "v336_B?_*.json")))
    ck("exactly four blind json files", len(bf) == 4, len(bf))
    ck("no reseeding / no second blind block",
       len(glob.glob(os.path.join(PDIR, "v336_B*.json"))) == 4)
    D = {}
    for k, fn in (("B1_OFF", "v336_B1_OFF_110.json"),
                  ("B1_PAM", "v336_B1_PAM.json"),
                  ("B2_OFF", "v336_B2_OFF_110.json"),
                  ("B2_PAM", "v336_B2_PAM.json")):
        p = os.path.join(PDIR, fn)
        D[k] = J(p)
        want = B1 if k.startswith("B1") else B2
        ck("%s 40 fresh rows / correct seeds" % k,
           len(D[k]["rows"]) == 40
           and sorted(int(r["seed"]) for r in D[k]["rows"]) == want)
        ck("%s correct runner" % k,
           (D[k]["version"] == "v3.21"
            and D[k]["script"] == "scripts/110_pusht_lbx.py")
           if k.endswith("OFF") else
           (D[k]["version"] == "v3.36"
            and D[k]["script"] == "scripts/216_pusht_pam.py"
            and D[k]["config"]["pam_mode"] == sel["chosen_mode"]))
    ck("spec file predates every evaluation result",
       all(os.path.getmtime(os.path.join(PDIR, "v336_pam_preregistration.json"))
           < os.path.getmtime(p) for p in bf))
    ck("stage-2 gate passed in blind log",
       "V336 STAGE2 GATE PASS"
       in T(os.path.join(ROOT, "logs", "v336_blind_run.log")))

    # ---- F independent statistics ---------------------------------------
    bits = lambda d: {int(r["seed"]): bool(r["success"]) for r in d["rows"]}
    g1 = l1 = g2 = l2 = 0
    diffs = []
    off_rows = {}
    for pfx in ("B1", "B2"):
        bo, bp = bits(D[pfx + "_OFF"]), bits(D[pfx + "_PAM"])
        assert set(bo) == set(bp)
        off_rows.update({int(r["seed"]): r
                         for r in D[pfx + "_OFF"]["rows"]})
        dd = []
        for sd in sorted(bo):
            if bp[sd] and not bo[sd]:
                if pfx == "B1":
                    g1 += 1
                else:
                    g2 += 1
            elif bo[sd] and not bp[sd]:
                if pfx == "B1":
                    l1 += 1
                else:
                    l2 += 1
            dd.append(int(bp[sd]) - int(bo[sd]))
        diffs.append(np.asarray(dd, float))
    gained, lost = g1 + g2, l1 + l2
    off_k = sum(bool(r["success"]) for r in D["B1_OFF"]["rows"]) + \
        sum(bool(r["success"]) for r in D["B2_OFF"]["rows"])
    pam_k = sum(bool(r["success"]) for r in D["B1_PAM"]["rows"]) + \
        sum(bool(r["success"]) for r in D["B2_PAM"]["rows"])
    p_mc = mcnemar(gained, lost)
    ci = boot_ci(diffs[0], diffs[1])
    P = v["primary"]
    ck("pooled success counts recomputed",
       (P["off_n_success"], P["pam_n_success"]) == (off_k, pam_k))
    ck("gained/lost/net recomputed",
       (P["n_gained"], P["n_lost"], P["net"])
       == (gained, lost, gained - lost))
    ck("McNemar exact recomputed",
       abs(P["mcnemar_exact_p"] - round(p_mc, 8)) < 1e-7)
    ck("bootstrap CI recomputed",
       all(abs(a - b) < 1e-9 for a, b in
           zip(P["stratified_paired_bootstrap"]["ci95"], ci)))
    ck("Wilson CI recomputed",
       P["off_wilson95"] == wilson(off_k, 80)
       and P["pam_wilson95"] == wilson(pam_k, 80))
    c1 = pam_k >= off_k + 4
    k1 = sum(bool(r["success"]) for r in D["B1_PAM"]["rows"])
    k2 = sum(bool(r["success"]) for r in D["B2_PAM"]["rows"])
    o1 = sum(bool(r["success"]) for r in D["B1_OFF"]["rows"])
    o2 = sum(bool(r["success"]) for r in D["B2_OFF"]["rows"])
    c2 = k1 >= o1 and k2 >= o2
    c3 = (gained - lost) >= 4 and p_mc < 0.05
    c4 = ci[0] > 0
    offo1 = sum(bool(r["official_success"]) for r in D["B1_OFF"]["rows"])
    offo2 = sum(bool(r["official_success"]) for r in D["B2_OFF"]["rows"])
    pamo1 = sum(bool(r["official_success"]) for r in D["B1_PAM"]["rows"])
    pamo2 = sum(bool(r["official_success"]) for r in D["B2_PAM"]["rows"])
    c5 = pamo1 >= offo1 and pamo2 >= offo2
    ck("C1-C5 recomputed",
       all(v["clauses"][k]["pass"] == x
           for k, x in zip(("C1", "C2", "C3", "C4", "C5"),
                           (c1, c2, c3, c4, c5))))
    ck("n_primary_clauses_pass recomputed",
       v["n_primary_clauses_pass"] == int(c1 + c2 + c3 + c4))
    ck("dev hard cap matches frozen rule",
       v["dev_hard_cap"] is True and v["blind_verdict_hard_capped_at_tier3"]
       is True)
    n4 = int(c1 + c2 + c3 + c4)
    cap = bool(pam_k > off_k and not c5)
    if cap:
        want = ("TIER-3 METRIC ARTIFACT ONLY (%d/4)" % n4 if n4 < 4
                else "TIER-3 METRIC ARTIFACT ONLY (4/4)")
    elif n4 == 4 and c5:
        want = "TIER-3 CAPPED (4/4)"
    elif n4 >= 1:
        want = "TIER-3 BOUNDARY (%d/4)" % n4
    else:
        want = "TIER-3 NEGATIVE (0/4)"
    ck("verdict matches frozen map with DEV hard cap",
       v["verdict"] == want, "%s vs %s" % (v["verdict"], want))
    ck("verdict can never be Tier-1",
       "TIER-1" not in v["verdict"])
    ck("official_success safety endpoint recomputed",
       v["safety_endpoint"]["pooled_off"] == offo1 + offo2
       and v["safety_endpoint"]["pooled_pam"] == pamo1 + pamo2
       and v["safety_endpoint"]["c5_pass"] == c5)
    ck("metric-artifact cap matches rule",
       v["metric_artifact_cap_active"] == cap)

    # ---- G pre-registered decomposition / activation ---------------------
    def kind(r):
        if r["official_success"]:
            return "BOUNDARY_CONVERSION"
        if not r["reached_090"]:
            return "REAL_REACHABILITY_GAIN"
        return "DWELL_RESCUE"
    kinds = [kind(off_rows[sd]) for sd in P["gained_seeds"]]
    dec = v["dual_judge_decomposition"]
    ck("gained-seed decomposition recomputed",
       dec["n_real_reachability_gain"]
       == sum(x == "REAL_REACHABILITY_GAIN" for x in kinds)
       and dec["n_boundary_conversion"]
       == sum(x == "BOUNDARY_CONVERSION" for x in kinds)
       and dec["n_dwell_rescue"] == sum(x == "DWELL_RESCUE" for x in kinds))
    ck("blind mechanism genuinely activated",
       v["mechanism_evidence"]["activation_is_real"] is True
       and v["mechanism_evidence"]["blind"]["B1"]["n_updates_total"] > 0
       and v["mechanism_evidence"]["blind"]["B2"]["n_updates_total"] > 0)

    # ---- H documents / reproducibility ----------------------------------
    ck("report has section 10.35", "## 10.35 v3.36 PAM" in rep)
    ck("report has in-place judge-conflict note",
       "[v3.36 判据冲突归因" in rep)
    ck("report overview updated to 10.35", "§10.18–§10.35" in rep)
    ck("report discloses C5 and Tier-2 ceiling",
       "C5" in rep and "TIER-2 PROSPECTIVE SUPPORT" in rep)
    ck("report keeps v3.35 cap wording",
       "TIER-3 METRIC ARTIFACT ONLY (3/4)" in rep)
    ck("FINAL_STATUS section 14", "## 14. v3.36 PAM" in sta)
    ck("README v3.36", "- v3.36 新增" in rdm)
    ck("118 audit deck constant is 47",
       "EXPECTED_SLIDES = 47"
       in T(os.path.join(ROOT, "scripts", "118_final_audit.py")))
    arch = T(os.path.join(ROOT, "make_v321_archive.py"))
    ck("archive docstring mentions PAM", "RFC/ASR/PAM)" in arch)
    ck("archive docstring says 47-page deck",
       "the 47-page deck" in arch)
    ck("archive has v336 log glob", '"logs/v336_' in arch)
    ck("archive has V336_KEYS", "V336_KEYS" in arch)
    ck("archive declares v336 selected arm twice",
       arch.count('"06_pusht/v336_selected_arm.txt",') == 2,
       arch.count('"06_pusht/v336_selected_arm.txt",'))
    ck("root/scripts archive copies identical",
       arch == T(os.path.join(ROOT, "scripts", "make_v321_archive.py")))
    for fn in ("fig_v3_v336_pam.png", "ppt_pam.png"):
        p = os.path.join(RDIR, fn)
        ck("figure exists: " + fn, os.path.isfile(p))
        if os.path.isfile(p):
            dpi = Image.open(p).info.get("dpi", (0, 0))[0]
            ck("figure 300 DPI: " + fn, abs(float(dpi) - 300.0) < 0.5,
               "dpi=%.4f" % float(dpi))
    deck = os.path.join(RDIR, "PJ7_v3_Pre_CAC.pptx")
    if os.path.isfile(deck):
        with zipfile.ZipFile(deck) as z:
            names = z.namelist()
            slides = [n for n in names
                      if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
            ck("deck is 47 pages", len(slides) == 47, len(slides))
            stale = []
            for n in slides:
                for raw in re.findall(r"<a:t>(.*?)</a:t>",
                                      z.read(n).decode("utf-8", "ignore"),
                                      re.S):
                    mm = raw.strip()
                    if not re.fullmatch(r"\d{1,2}\s+/\s+\d{1,2}", mm):
                        continue
                    if int(mm.split("/")[-1].strip()) not in (47,) \
                            and int(mm.split("/")[-1].strip()) >= 30:
                        stale.append((n, mm))
            ck("all slide footers show /47", len(stale) == 0, stale[:3])
            rel = "ppt/slides/_rels/slide46.xml.rels"
            ck("slide46 has image relationship",
               rel in names and "image" in
               z.read(rel).decode("utf-8", "ignore"))
            # R23.16b: the original predicate accepted the SVG fallback
            # emitted when slidep could not resolve assets/ppt_pam.png.
            # The predicate is STRENGTHENED here (never relaxed): the v3.36
            # page must embed a real high-resolution raster PNG.
            svg = []
            for rn in names:
                if not re.fullmatch(
                        r"ppt/slides/_rels/slide\d+\.xml\.rels", rn):
                    continue
                for tgt in re.findall(
                        r'Target="([^"]+)"',
                        z.read(rn).decode("utf-8", "ignore")):
                    if "media/" in tgt and tgt.lower().endswith(".svg"):
                        svg.append((rn, tgt))
            ck("deck has NO SVG image placeholders", len(svg) == 0, svg[:3])
            s46 = (z.read(rel).decode("utf-8", "ignore")
                   if rel in names else "")
            tgt46 = [x for x in re.findall(r'Target="([^"]+)"', s46)
                     if "media/" in x]
            ck("slide46 embeds exactly one raster PNG",
               len(tgt46) == 1 and tgt46[0].lower().endswith(".png"),
               tgt46)
            m46 = ("ppt/slides/" + tgt46[0]) if tgt46 else ""
            ck("slide46 PNG media entry exists in package",
               m46 in names, m46)
            if m46 in names:
                raw46 = z.read(m46)
                ck("slide46 media is a real PNG (magic bytes)",
                   raw46[:8] == b"\x89PNG\r\n\x1a\n",
                   repr(raw46[:8]))
                im46 = Image.open(io.BytesIO(raw46))
                w46, h46 = im46.size
                dpi46 = float(im46.info.get("dpi", (0, 0))[0])
                ck("slide46 figure is high resolution",
                   w46 >= 3000 and h46 >= 1500, "%dx%d" % (w46, h46))
                ck("slide46 figure is 300 DPI",
                   abs(dpi46 - 300.0) < 0.5, "dpi=%.4f" % dpi46)
    else:
        ck("deck exists", False)

    out = dict(
        kind="v3.36 PAM ZERO-EPISODE compliance audit",
        script="scripts/223_v336_audit.py",
        episodes_run_by_this_script=0,
        verdict=v["verdict"],
        selected_arm=sel["chosen_arm"],
        selected_mode=sel["chosen_mode"],
        blind=dict(off=off_k, pam=pam_k, gained=gained, lost=lost,
                   mcnemar_p=p_mc, ci95=ci, c5=c5),
        n_checks=len(CHECKS),
        n_pass=sum(c["ok"] for c in CHECKS),
        checks=CHECKS)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    bad = [c for c in CHECKS if not c["ok"]]
    print("V336 AUDIT %d / %d pass" % (out["n_pass"], out["n_checks"]))
    for c in bad:
        print("  FAIL", c["check"], c["detail"])
    print("wrote", OUT)
    if bad:
        raise SystemExit("V336 AUDIT FAILED")


if __name__ == "__main__":
    main()
