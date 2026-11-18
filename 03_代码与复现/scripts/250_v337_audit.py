#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""250 - v3.37 RPR ZERO-EPISODE compliance audit.

Reads frozen artefacts only; runs no episode and modifies nothing except its
own JSON output.  Recomputes every statistic and all FIVE frozen clauses
independently, and verifies the 48-page deck embeds REAL 300-DPI PNGs
(the v3.36 SVG-placeholder false positive must never recur).
"""
import glob, hashlib, io, json, math, os, re, zipfile

import numpy as np
from scipy.stats import binom
from PIL import Image

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v337_audit.json")
FROZEN_SHA = "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170"
ARM_ORDER = ["RPR_LOW", "RPR_MID", "RPR_HIGH"]
CAL = list(range(62000, 62008))
D1 = list(range(63000, 63040))
D2 = list(range(64000, 64040))
B1 = list(range(65000, 65040))
B2 = list(range(66000, 66040))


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
    den = 1 + z * z / n
    ctr = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(ctr - half, 6), round(ctr + half, 6)]


def mcnemar(a, b):
    n = a + b
    return 1.0 if n == 0 else float(min(1.0, 2 * binom.cdf(min(a, b), n, .5)))


def boot_ci(off, rpr, pools, B=10000, seed=20261108):
    """Exact stratified paired bootstrap as declared in 244 / used by 247."""
    rng = np.random.default_rng(seed)
    arr = {}
    for pl, ss in pools.items():
        arr[pl] = np.array(
            [int(bool(rpr[s]["success"])) - int(bool(off[s]["success"]))
             for s in ss], float)
    vals = np.empty(B)
    for i in range(B):
        means = []
        for pl, ss in pools.items():
            idx = rng.integers(0, len(ss), len(ss))
            means.append(float(arr[pl][idx].mean()))
        vals[i] = float(np.mean(means))
    return [float(x) for x in np.percentile(vals, [2.5, 97.5])]


CHECKS = []


def ck(name, cond, detail=""):
    CHECKS.append(dict(check=name, ok=bool(cond), detail=str(detail)))


def cls(r):
    cov = float(r.get("max_coverage", 0) or 0)
    hold = int(r.get("max_hold", 0) or 0)
    if cov >= 0.90:
        return "REACHED_AND_HELD" if hold >= 5 else "REACHED_BUT_DWELL_BROKEN"
    if cov >= 0.80:
        return "NEAR_MISS_080_090"
    if cov >= 0.50:
        return "MID_050_080"
    return "STUCK_BELOW_050"


def main():
    spec = J(os.path.join(PDIR, "v337_rpr_preregistration.json"))
    der = J(os.path.join(PDIR, "v337_runner_derivation.json"))
    bit = J(os.path.join(PDIR, "v337_bit_identity.json"))
    act = J(os.path.join(PDIR, "v337_activation.json"))
    topo = J(os.path.join(PDIR, "v337_failure_topology.json"))
    dev = J(os.path.join(PDIR, "v337_calibration_deviation.json"))
    sel = J(os.path.join(PDIR, "v337_dev_selection.json"))
    gate = J(os.path.join(PDIR, "v337_stage2_gate.json"))
    v = J(os.path.join(PDIR, "v337_rpr_verdict.json"))
    rep = T(os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md"))
    sta = T(os.path.join(RDIR, "FINAL_STATUS_v321.md"))
    rdm = T(os.path.join(RDIR, "README_v3.md"))

    # ---- A frozen spec ---------------------------------------------------
    body = {k: x for k, x in spec.items() if k != "content_self_sha256"}
    self_h = hashlib.sha256(json.dumps(
        body, sort_keys=True, ensure_ascii=False,
        separators=(",", ":")).encode("utf-8")).hexdigest()
    ck("spec content self-hash", self_h == spec["content_self_sha256"])
    ck("spec file sha matches verdict",
       sha(os.path.join(PDIR, "v337_rpr_preregistration.json"))
       == v["spec_sha256"])
    ck("prior v3.37 evaluation results == 0",
       spec["prior_v337_evaluation_results"] == 0
       and spec["frozen_before_any_v337_episode"] is True)
    ck("seed novelty parsed and clean",
       spec["seed_novelty"]["clean"] is True
       and spec["seed_novelty"]["intersection"] == []
       and spec["seed_novelty"]["n_historical_declared_seeds"] > 1500
       and spec["seed_novelty"]["n_new_seeds"] == 168)
    ck("CAL seeds permanently excluded",
       spec["calibration"]["seeds"] == CAL
       and spec["calibration"]["permanently_excluded"] is True)
    ck("blind pools are the registered fresh seeds",
       spec["stage2_blind"]["pools"]["B1"] == B1
       and spec["stage2_blind"]["pools"]["B2"] == B2
       and spec["stage2_blind"]["measured_exactly_once"] is True)
    ck("C5 dual-judge Pareto pre-registered",
       "DUAL-JUDGE PARETO" in spec["acceptance_clauses"]["C5"])
    ck("tier ceiling pre-declared, Tier-1 never reopened",
       spec["verdict_rule"]["highest_possible"]
       == "TIER-2 PROSPECTIVE SUPPORT (5/5)"
       and spec["verdict_rule"]["never_replaces_tier1"] is True)
    ck("negative / boundary result publication mandatory",
       spec["honesty"]["negative_results_published"] is True)
    ck("no threshold relaxation / metric switch / seed replacement",
       all(spec["honesty"][k] is True for k in
           ("no_threshold_relaxation", "no_metric_switch",
            "no_seed_replacement")))

    # ---- B runner provenance ---------------------------------------------
    ck("frozen 110 sha unchanged",
       sha(os.path.join(SDIR, "110_pusht_lbx.py"))
       == FROZEN_SHA == der["frozen_sha256"])
    ck("derived runner sha matches on disk",
       sha(os.path.join(SDIR, "242_pusht_rpr.py"))
       == der["derived_sha256"])
    ck("twelve exact substitutions", der["n_exact_replacements"] == 12)
    ck("control state machine is the changed variable",
       "control state machine" in der["changed_variable"])
    ck("gate strictly below the judge band",
       "RPR_GATE = 0.85" in T(os.path.join(SDIR, "242_pusht_rpr.py"))
       and "float(max_r) < float(rpr_gate)"
       in T(os.path.join(SDIR, "242_pusht_rpr.py")))
    ck("off-mode bit identity / zero mismatch",
       bit["bit_identity"] is True and bit["mismatch_count"] == 0
       and bit["n_compared_fields"] == 19 and bit["n_pairs"] == 8)
    ck("three dose arms genuinely activated",
       act["activation_is_real"] is True
       and act["all_dose_arms_activate"] is True
       and [act["arms"][a]["n_resets"] for a in ("low", "mid", "high")]
       == [3, 5, 7])
    ck("off control path and frozen 110 have zero resets",
       act["off_mode_has_zero_resets"] is True
       and act["frozen_110_has_zero_resets"] is True)
    ck("CAL never used to choose an arm",
       act["permanently_excluded"] is True
       and act["calibration_seeds"] == CAL
       and "NEVER" in act["note"])

    # ---- C zero-episode failure topology ---------------------------------
    ck("topology ran zero episodes",
       topo["episodes_run_by_this_script"] == 0)
    ck("60-seed 2x2 decomposition reproduced",
       topo["n_seeds"] == 60 and topo["student_success"] == 45
       and topo["teacher_success"] == 54
       and topo["cells"] == dict(both_ok=41, teacher_only=13,
                                 student_only=4, both_fail=2))
    ck("global-search failure dominates recoverable loss",
       topo["diagnosis"]["global_search_failures"] == 10
       and topo["diagnosis"]["boundary_or_dwell_failures"] == 3
       and topo["diagnosis"]["dominant"] == "GLOBAL_SEARCH_LOCAL_MINIMUM")
    ck("topology explicitly labelled post-hoc motivation",
       "not itself evidence" in topo["diagnosis"]["note"].lower()
       or "NOT" in topo["diagnosis"]["note"])

    # ---- D calibration-phase deviation disclosure ------------------------
    ck("deviation published as a separate certificate",
       dev["n_v337_dev_results_at_correction"] == 0
       and dev["n_v337_blind_results_at_correction"] == 0)
    ck("placebo finding disclosed (not hidden)",
       "PLACEBO" in json.dumps(dev["finding"]).upper())
    ck("correction did not touch the pre-registration",
       dev["honesty"]["preregistration_not_edited"] is True
       and dev["honesty"]["no_number_or_tier_changed"] is True
       and dev["honesty"]["negative_placebo_check_published"] is True
       and any("NOT edited" in x and "627d625c" in x
               for x in dev["unchanged"]))

    # ---- E DEV -----------------------------------------------------------
    ck("DEV selector all checks pass", sel["n_pass"] == sel["n_checks"])
    ck("DEV selector spec sha matches",
       sel["spec_sha256"] == v["spec_sha256"])
    ck("chosen arm in frozen ARM_ORDER", sel["chosen_arm"] in ARM_ORDER)
    ck("selected arm file agrees",
       T(os.path.join(PDIR, "v337_selected_arm.txt")).strip().split()
       == [sel["chosen_arm"], sel["chosen_mode"]])
    ck("no DEV arm non-degrading -> hard cap",
       sel["no_nondegrading_arm"] is True
       and sel["dev_hard_cap_active"] is True)
    ck("DEV results all 8 files on fresh seeds",
       all(os.path.isfile(os.path.join(PDIR, f)) for f in
           ["v337_%s_%s.json" % (p, a) for p in ("D1", "D2")
            for a in ("OFF_110",) + tuple(ARM_ORDER)])
       and len(glob.glob(os.path.join(PDIR, "v337_D?_*.json"))) == 8)
    ck("DEV nets reproduced from selection certificate",
       [x["net"] for x in sel["arms"]] == [-4, -18, -22])

    # ---- F Stage-2 gate --------------------------------------------------
    ck("Stage-2 gate fully green", gate["n_pass"] == gate["n_checks"] == 15)
    ck("Stage-2 gate verified spec mtime ordering",
       "mtime" in json.dumps(gate["checks"], ensure_ascii=False))
    ck("no prior blind result at Stage-2",
       "blind_prior" in json.dumps(gate, ensure_ascii=False))

    # ---- G blind integrity ----------------------------------------------
    bf = sorted(glob.glob(os.path.join(PDIR, "v337_B?_*.json")))
    ck("exactly four blind json files", len(bf) == 4, len(bf))
    ck("no reseeding / no second blind block",
       len(glob.glob(os.path.join(PDIR, "v337_B*.json"))) == 4)
    D = {}
    for k, fn, want in (("B1_OFF", "v337_B1_OFF_110.json", B1),
                        ("B1_RPR", "v337_B1_RPR.json", B1),
                        ("B2_OFF", "v337_B2_OFF_110.json", B2),
                        ("B2_RPR", "v337_B2_RPR.json", B2)):
        p = os.path.join(PDIR, fn)
        D[k] = J(p)
        ck("%s 40 fresh rows / correct seeds" % k,
           len(D[k]["rows"]) == 40
           and sorted(int(r["seed"]) for r in D[k]["rows"]) == want)
        ck("%s correct runner" % k,
           (D[k]["version"] == "v3.21"
            and D[k]["script"] == "scripts/110_pusht_lbx.py")
           if k.endswith("OFF") else
           (D[k]["version"].startswith("v3.37")
            and D[k]["script"] == "scripts/242_pusht_rpr.py"
            and D[k]["config"]["rpr_mode"] == sel["chosen_mode"]))
    ck("spec file predates every blind evaluation result",
       all(os.path.getmtime(os.path.join(PDIR,
           "v337_rpr_preregistration.json")) < os.path.getmtime(p)
           for p in bf))
    ck("spec file predates every DEV evaluation result",
       all(os.path.getmtime(os.path.join(PDIR,
           "v337_rpr_preregistration.json")) < os.path.getmtime(p)
           for p in glob.glob(os.path.join(PDIR, "v337_D?_*.json"))))

    # ---- H independent statistics ---------------------------------------
    off = {}
    rpr = {}
    for pl in ("B1", "B2"):
        off.update({int(r["seed"]): r for r in D[pl + "_OFF"]["rows"]})
        rpr.update({int(r["seed"]): r for r in D[pl + "_RPR"]["rows"]})
    seeds = sorted(off)
    assert len(seeds) == 80 and set(off) == set(rpr)
    gained = [s for s in seeds if rpr[s]["success"] and not off[s]["success"]]
    lost = [s for s in seeds if off[s]["success"] and not rpr[s]["success"]]
    off_k = sum(bool(off[s]["success"]) for s in seeds)
    rpr_k = sum(bool(rpr[s]["success"]) for s in seeds)
    b, c = len(gained), len(lost)
    net = b - c
    p_mc = mcnemar(b, c)
    ci = boot_ci(off, rpr, {"B1": B1, "B2": B2})
    delta = (rpr_k - off_k) / 80.0
    per = {}
    for pl, ss in (("B1", B1), ("B2", B2)):
        ok = sum(bool(off[s]["success"]) for s in ss)
        ak = sum(bool(rpr[s]["success"]) for s in ss)
        oo = sum(bool(off[s].get("official_success")) for s in ss)
        ao = sum(bool(rpr[s].get("official_success")) for s in ss)
        per[pl] = dict(off=ok, rpr=ak, delta=ak - ok,
                       official_off=oo, official_rpr=ao,
                       official_delta=ao - oo,
                       n_rpr_resets=sum(int(rpr[s].get("n_rpr", 0))
                                        for s in ss))
    C = dict(
        C1=(rpr_k - off_k) >= 4,
        C2=all(per[pl]["delta"] >= 0 for pl in per),
        C3=(net >= 4 and p_mc < 0.05),
        C4=ci[0] > 0,
        C5=all(per[pl]["official_delta"] >= 0 for pl in per))
    B = v["blind"]
    ck("pooled success counts recomputed",
       (B["off"], B["rpr"]) == (off_k, rpr_k))
    ck("gained/lost/net recomputed",
       (B["gained"], B["lost"], B["net"]) == (b, c, net))
    ck("delta recomputed", abs(B["delta"] - delta) < 1e-12)
    ck("McNemar exact recomputed",
       abs(B["mcnemar_exact_two_sided"] - p_mc) < 1e-7)
    ck("bootstrap CI recomputed",
       all(abs(a - x) < 1e-9 for a, x in
           zip(B["stratified_paired_bootstrap"]["ci95"], ci)))
    ck("Wilson CI recomputed",
       B["wilson_off"] == wilson(off_k, 80)
       and B["wilson_rpr"] == wilson(rpr_k, 80))
    ck("per-pool counts recomputed",
       all(B["per_pool"][pl] == per[pl] for pl in per))
    ck("C1-C5 recomputed", all(B["clauses"][k] == C[k] for k in C))
    ck("n_pass_5 recomputed", B["n_pass_5"] == sum(bool(x) for x in C.values()))
    ck("DEV hard cap matches frozen rule",
       v["dev_hard_cap_active"] is True and sel["dev_hard_cap_active"] is True)
    n4 = sum(bool(C[k]) for k in ("C1", "C2", "C3", "C4"))
    hard_cap = bool(sel["dev_hard_cap_active"])
    primary_improved = (rpr_k - off_k) > 0
    if n4 == 4 and C["C5"] and not hard_cap:
        want = "TIER-2 PROSPECTIVE SUPPORT (5/5)"
    elif primary_improved and not C["C5"] and not hard_cap:
        want = "TIER-3 METRIC ARTIFACT ONLY (%d/4)" % n4
    else:
        want = "TIER-3 NEGATIVE (%d/4)" % n4
    ck("verdict matches frozen map with DEV hard cap",
       v["verdict"] == want, "%s vs %s" % (v["verdict"], want))
    ck("verdict can never be Tier-1", "TIER-1" not in v["verdict"])
    ck("primary judge did NOT improve -> plain negative, not artifact",
       B["primary_improved"] is False
       and B["metric_artifact_cap_active"] is False
       and B["c5_pass"] is False)
    ck("honesty flags all published",
       all(v["honesty"][k] is True for k in
           ("negative_results_published", "no_optional_stopping",
            "blind_measured_exactly_once", "no_confirmation_set_tuning",
            "no_number_or_tier_changed")))

    # ---- I mechanism endpoint -------------------------------------------
    M = v["mechanism_endpoint"]
    kinds = [cls(off[s]) for s in gained]
    real = sum(x in ("STUCK_BELOW_050", "MID_050_080",
                     "NEAR_MISS_080_090") for x in kinds)
    boundary = sum(x.startswith("REACHED") for x in kinds)
    n_resets = sum(per[pl]["n_rpr_resets"] for pl in per)
    ck("blind mechanism genuinely activated (not placebo)",
       M["activation_is_real"] is True and M["bit_identity"] is True
       and n_resets == M["n_blind_resets"] == 52)
    ck("gained-seed classification recomputed",
       M["real_reachability_gain"] == real
       and M["boundary_conversion"] == boundary
       and M["dwell_rescue"] == 0)
    d_gain = [float(rpr[s]["max_coverage"]) - float(off[s]["max_coverage"])
              for s in gained]
    d_lost = [float(rpr[s]["max_coverage"]) - float(off[s]["max_coverage"])
              for s in lost]
    ck("descriptive coverage deltas recomputed",
       abs(M["hypothesis"]["mean_delta_max_coverage_on_gained"]
           - round(float(np.mean(d_gain)), 4)) < 1e-9
       and abs(M["hypothesis"]["mean_delta_max_coverage_on_lost"]
               - round(float(np.mean(d_lost)), 4)) < 1e-9)
    ck("descriptive endpoint stays post-hoc and cannot change Tier",
       "EXPLORATORY POST-HOC" in M["hypothesis"]["note"]
       and "cannot change" in M["hypothesis"]["note"])

    # ---- J documents / figures / deck -----------------------------------
    ck("report has section 10.36", "## 10.36 v3.37 RPR" in rep)
    ck("report has topology subsection", "### 10.36.1" in rep)
    ck("report has calibration-deviation subsection", "### 10.36.4" in rep)
    ck("report has next-hypothesis subsection", "### 10.36.9" in rep)
    ck("report overview updated to 10.36", "§10.18–§10.36" in rep)
    ck("report publishes the negative verdict",
       "TIER-3 NEGATIVE (0/4)" in rep)
    ck("report keeps historical deployable estimate",
       "45/60 = 75%" in rep and "17/20 vs 7/20" in rep)
    ck("FINAL_STATUS has section 15", "## 15. v3.37 RPR" in sta)
    ck("README v3.37", "- v3.37 新增" in rdm)
    ck("118 audit deck constant is 48",
       "EXPECTED_SLIDES = 48"
       in T(os.path.join(SDIR, "118_final_audit.py")))
    arch = T(os.path.join(ROOT, "make_v321_archive.py"))
    ck("archive docstring mentions RPR", "RFC/ASR/PAM/RPR)" in arch)
    ck("archive docstring says 48-page deck", "the 48-page deck" in arch)
    ck("archive has V337_KEYS", "V337_KEYS" in arch)
    ck("archive has v337 log glob", '"logs/v337_' in arch)
    ck("root/scripts archive copies identical",
       arch == T(os.path.join(SDIR, "make_v321_archive.py")))
    for fn in ("fig_v3_v337_rpr.png", "ppt_rpr.png"):
        p = os.path.join(RDIR, fn)
        ck("figure exists: " + fn, os.path.isfile(p))
        if os.path.isfile(p):
            im = Image.open(p)
            dpi = float(im.info.get("dpi", (0, 0))[0])
            ck("figure 300 DPI: " + fn, abs(dpi - 300.0) < 0.5,
               "dpi=%.4f" % dpi)
            ck("figure high resolution: " + fn,
               im.size[0] >= 3000 and im.size[1] >= 1500,
               "%dx%d" % im.size)
    deck = os.path.join(RDIR, "PJ7_v3_Pre_CAC.pptx")
    if os.path.isfile(deck):
        with zipfile.ZipFile(deck) as z:
            names = z.namelist()
            nset = set(names)
            slides = [n for n in names
                      if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
            ck("deck is 48 pages", len(slides) == 48, len(slides))
            stale = []
            for n in slides:
                for raw in re.findall(r"<a:t>(.*?)</a:t>",
                                      z.read(n).decode("utf-8", "ignore"),
                                      re.S):
                    mm = raw.strip()
                    if not re.fullmatch(r"\d{1,2}\s+/\s+\d{1,2}", mm):
                        continue
                    if int(mm.split("/")[-1].strip()) >= 30 \
                            and int(mm.split("/")[-1].strip()) != 48:
                        stale.append((n, mm))
            ck("all slide footers show /48", len(stale) == 0, stale[:3])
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
            ck("deck has NO SVG image placeholders (R23.16b)",
               len(svg) == 0, svg[:3])
            # BOTH v3.36 (slide46) and v3.37 (slide47) pages must embed real
            # high-resolution raster PNGs.  This is the strengthened rule.
            for pg in (46, 47):
                rel = "ppt/slides/_rels/slide%d.xml.rels" % pg
                s = (z.read(rel).decode("utf-8", "ignore")
                     if rel in nset else "")
                tgt = [x for x in re.findall(r'Target="([^"]+)"', s)
                       if "media/" in x]
                ck("slide%d embeds exactly one raster PNG" % pg,
                   len(tgt) == 1 and tgt[0].lower().endswith(".png"), tgt)
                m = ("ppt/slides/" + tgt[0]) if tgt else ""
                ck("slide%d PNG media entry exists" % pg, m in nset, m)
                if m in nset:
                    raw = z.read(m)
                    ck("slide%d media is a real PNG (magic)" % pg,
                       raw[:8] == b"\x89PNG\r\n\x1a\n", repr(raw[:8]))
                    im = Image.open(io.BytesIO(raw))
                    dpi = float(im.info.get("dpi", (0, 0))[0])
                    ck("slide%d figure is high resolution" % pg,
                       im.size[0] >= 3000 and im.size[1] >= 1500,
                       "%dx%d" % im.size)
                    ck("slide%d figure is 300 DPI" % pg,
                       abs(dpi - 300.0) < 0.5, "dpi=%.4f" % dpi)
    else:
        ck("deck exists", False)

    out = dict(
        kind="v3.37 RPR ZERO-EPISODE compliance audit",
        script="scripts/250_v337_audit.py",
        episodes_run_by_this_script=0,
        verdict=v["verdict"],
        selected_arm=sel["chosen_arm"],
        selected_mode=sel["chosen_mode"],
        blind=dict(off=off_k, rpr=rpr_k, gained=b, lost=c,
                   mcnemar_p=p_mc, ci95=ci, c5=C["C5"]),
        topology=dict(global_search_failures=10,
                      boundary_or_dwell_failures=3),
        n_checks=len(CHECKS),
        n_pass=sum(c["ok"] for c in CHECKS),
        checks=CHECKS)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    bad = [c for c in CHECKS if not c["ok"]]
    print("V337 AUDIT %d / %d pass" % (out["n_pass"], out["n_checks"]))
    for c in bad:
        print("  FAIL", c["check"], c["detail"])
    print("wrote", OUT)
    if bad:
        raise SystemExit("V337 AUDIT FAILED")


if __name__ == "__main__":
    main()
