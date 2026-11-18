#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""273 - v3.38 PCD ZERO-EPISODE compliance audit.  No env, no episode."""
import glob
import hashlib
import json
import os

from scipy.stats import binom

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v338_audit.json")
CK = []


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def T(p):
    return open(p, encoding="utf-8").read()


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def ck(name, cond, detail=""):
    CK.append(dict(check=name, ok=bool(cond), detail=str(detail)))


def rows(p):
    d = J(p)
    return {int(r["seed"]): r for r in d["rows"]}


def main():
    spec = J(os.path.join(PDIR, "v338_pcd_preregistration.json"))
    gap = J(os.path.join(PDIR, "v338_perception_gap.json"))
    bound = J(os.path.join(PDIR, "v338_hypothesis_boundary.json"))
    man = J(os.path.join(PDIR, "v338_dataset_manifest.json"))
    cert = J(os.path.join(PDIR, "v338_pose_net_cert.json"))
    der = J(os.path.join(PDIR, "v338_runner_derivation.json"))
    bit = J(os.path.join(PDIR, "v338_bit_identity.json"))
    act = J(os.path.join(PDIR, "v338_activation.json"))
    sel = J(os.path.join(PDIR, "v338_dev_selection.json"))
    gate = J(os.path.join(PDIR, "v338_stage2_gate.json"))
    v = J(os.path.join(PDIR, "v338_pcd_verdict.json"))

    # ---- A. pre-registration -------------------------------------------
    body = dict(spec)
    body.pop("content_self_sha256", None)
    calc = hashlib.sha256(json.dumps(
        body, ensure_ascii=False, sort_keys=True,
        separators=(",", ":")).encode("utf-8")).hexdigest()
    ck("prereg self-hash valid", calc == spec["content_self_sha256"], calc[:16])
    ck("frozen before ANY v338 episode or training",
       spec["frozen_before_any_v338_episode_or_training"] is True
       and spec["prior_v338_artefacts"] == 0)
    ck("analytic seed novelty clean",
       spec["seed_novelty"]["clean"] is True
       and spec["seed_novelty"]["intersection"] == []
       and spec["seed_novelty"]["n_new_seeds"] == 216,
       spec["seed_novelty"]["n_historical_declared_seeds"])
    ck("spec mtime precedes ALL v338 evaluation JSONs",
       all(os.path.getmtime(p) > os.path.getmtime(
           os.path.join(PDIR, "v338_pcd_preregistration.json"))
           for p in glob.glob(os.path.join(PDIR, "v338_D?_*.json"))
           + glob.glob(os.path.join(PDIR, "v338_B?_*.json"))))
    ck("C1-C5 all five present",
       all(k in spec["acceptance_clauses"] for k in
           ("C1", "C2", "C3", "C4", "C5")))
    ck("highest ceiling is TIER-2 and never replaces Tier 1",
       spec["verdict_rule"]["highest_possible"]
       == "TIER-2 PROSPECTIVE SUPPORT (5/5)"
       and spec["verdict_rule"]["never_replaces_tier1"] is True)
    ck("bootstrap declared B=10000 seed=20261109",
       "B=10000" in spec["statistics"]["bootstrap"]
       and "20261109" in spec["statistics"]["bootstrap"])
    ck("DEV hard cap rule present",
       "dev_hard_cap" in spec["stage1_dev"])
    ck("honesty clauses all True",
       all(spec["honesty"].values()))

    # ---- B. external survey + self-correction ---------------------------
    ck("external survey has 4 real sources",
       len(gap["external"]) == 4
       and any("GuanyaShi" in x["source"] for x in gap["external"])
       and any("GPI" in x["source"] for x in gap["external"]))
    ck("hillclimb plateau recorded",
       any("1.5%" in x["result"] for x in gap["external"]))
    ck("gap certificate is zero episode",
       gap["episodes_run_by_this_script"] == 0
       and gap["honesty"]["post_hoc_only"] is True)
    ck("top-level 10.x section count is 19 (corrected, not 140)",
       gap["our_mechanism_history"]["n_top_level_10x_sections"] == 19)
    ck("prior perception rounds explicitly acknowledged",
       "v3.32 TIP" in gap["our_mechanism_history"][
           "prior_perception_rounds"]["v332_TIP"])
    ck("frozen perception evidence is real",
       gap["frozen_perception_evidence"][
           "skew_pi_disambiguation_accuracy"] == 0.5
       and gap["frozen_perception_evidence"][
           "residual_centroid_error_p90_px"] == 86.05)
    ck("boundary addendum written before ANY training/evaluation",
       bound["written_before_any_v338_training_or_episode"] is True
       and bound["episodes_run_by_this_script"] == 0)
    ck("pre-registration NOT edited by the correction",
       bound["preregistration_edited"] is False
       and sha(os.path.join(PDIR, "v338_pcd_preregistration.json"))
       == bound["frozen_preregistration_sha256"])
    ck("TIP falsification facts asserted verbatim",
       all(t in json.dumps(bound["correction"][
           "frozen_counterevidence"], ensure_ascii=False)
           for t in ("1.10", "99.0", "TIER-3 NEGATIVE (0/4)", "65/80")))
    ck("narrowed H_0 closes the whole perception family",
       "family is closed" in bound["narrowed_hypothesis"]["H_0_narrow"]
       and "controller" in bound["external_meta_finding"]["implication"])

    # ---- C. dataset / training / derivation -----------------------------
    ck("dataset sha matches frozen manifest",
       sha(os.path.join(PDIR, "v338_pose_dataset.npz"))
       == man["dataset_sha256"])
    ck("dataset is single-frame renders, zero policy episodes",
       man["episodes_run_by_this_script"] == 0
       and man["n_frames"] == 7200
       and man["n_train_frames"] == 6000
       and man["n_val_frames"] == 1200)
    ck("train/val split by seed, disjoint",
       man["train_seeds"] == [67000, 67039]
       and man["val_seeds"] == [67040, 67047])
    ck("no teacher / no reward label in dataset",
       man["honesty"]["no_teacher"] is True
       and man["honesty"]["no_reward_label"] is True)
    ck("dataset predates any v338 evaluation JSON",
       os.path.getmtime(os.path.join(PDIR, "v338_pose_dataset.npz"))
       < min(os.path.getmtime(p) for p in glob.glob(
           os.path.join(PDIR, "v338_B?_*.json"))))
    ck("checkpoint sha matches frozen certificate",
       sha(os.path.join(PDIR, "v338_pose_net.pt"))
       == cert["checkpoint_sha256"])
    ck("model selection used VAL only",
       cert["training"]["selection"] == "best epoch by VAL MSE ONLY"
       and cert["honesty"]["val_seeds_only"] is True)
    ck("ORACLE-branch baseline is reported (no cherry-picking)",
       "classical_moments_oracle_branch" in cert
       and cert["baseline_caveat"].find("ORACLE") >= 0)
    ck("honest POSITIVE (= worse) learned-vs-oracle CoG delta published",
       cert["improvement_vs_oracle_branch"][
           "center_err_median_px_delta"] > 0,
       cert["improvement_vs_oracle_branch"]["center_err_median_px_delta"])
    ck("angle precision NOT claimed as improved",
       cert["angle_precision_note"].find("NOT") >= 0
       and cert["learned_pcdnet"]["angle_err_median_rad"]
       > cert["classical_moments_branch0"]["angle_err_median_rad"])
    ck("pi resolution genuinely learned without reward",
       cert["learned_pcdnet"]["pi_branch_accuracy"] > 0.99
       and cert["classical_moments_branch0"]["pi_branch_accuracy"] < 0.5)
    ck("model-quality gain NOT claimed as an effect",
       cert["warning"].find("NOT") >= 0
       and cert["episodes_run_by_this_script"] == 0)
    ck("frozen 110 sha unchanged by derivation",
       sha(os.path.join(SDIR, "110_pusht_lbx.py"))
       == der["frozen_sha256"]
       and der["honesty"]["frozen_110_unmodified"] is True)
    ck("derived runner sha matches file on disk",
       sha(os.path.join(SDIR, "266_pusht_pcd.py"))
       == der["derived_sha256"])
    ck("11 exact substitutions, gate structure verified",
       der["n_exact_substitutions"] == 11
       and der["gate_structure_verified"] is True)
    ck("off path is bit-identical (19 fields x 8 CAL seeds)",
       bit["bit_identity"] is True and bit["mismatch_count"] == 0
       and bit["n_compared_fields"] == 19 and bit["n_pairs"] == 8)
    ck("CAL seeds permanently excluded and not used to choose an arm",
       bit["permanently_excluded"] is True
       and act["calibration_seeds"] == list(range(68000, 68008)))
    ck("three dose arms genuinely activate, not placebo",
       act["activation_is_real"] is True
       and all(act["arms"][m]["n_corrected_frames"] > 0
               and act["arms"][m]["mean_abs_dtheta"] > 0
               and act["arms"][m]["mean_abs_dpc_px"] > 0
               for m in ("low", "mid", "high")))
    ck("dose is strictly increasing",
       act["arms"]["low"]["alpha"] < act["arms"]["mid"]["alpha"]
       < act["arms"]["high"]["alpha"])
    ck("checkpoint used at inference matches frozen certificate",
       act["checkpoint_matches_frozen_certificate"] is True)

    # ---- D. DEV / Stage-2 / blind ---------------------------------------
    ck("post-DEV frozen chain completed exactly once",
       os.path.isfile(os.path.join(ROOT, "logs",
                                   "v338_finish_done.txt"))
       and "rc=0" in T(os.path.join(ROOT, "logs",
                                    "v338_finish_done.txt")))
    ck("DEV selection checks all pass",
       sel["n_pass"] == sel["n_checks"] == 8)
    ck("DEV spec sha matches frozen spec",
       sel["spec_sha256"] == sha(os.path.join(
           PDIR, "v338_pcd_preregistration.json")))
    ck("Stage-2 gate all pass and no prior blind result",
       gate["n_pass"] == gate["n_checks"] and gate["blind_prior"] == 0)
    ck("Stage-2 gate refused any rule change after model endpoint",
       any("no rule change" in x["check"] and x["ok"]
           for x in gate["checks"]))

    # ---- D2. timeline integrity: v3.36-style post-hoc certificate guard --
    import datetime
    start_p = os.path.join(ROOT, "logs", "v338_blind_start.txt")
    ck("independent blind START timestamp exists", os.path.isfile(start_p))
    if os.path.isfile(start_p):
        # `date -Is` has ONE-SECOND resolution.  Parsing that text yields
        # 17:13:50.000, while the START marker FILE was actually created at
        # 17:13:50.558 and the last producer certificate at 17:13:50.537.
        # Comparing against the truncated text therefore produced a FALSE
        # "post-hoc certificate" alarm.  The instrument is corrected here to
        # compare against the marker's real creation instant (its mtime),
        # which is the actual blind START.  NO acceptance clause, seed,
        # result, verdict or pre-registration is touched by this correction.
        t_text = datetime.datetime.fromisoformat(
            T(start_p).strip()).timestamp()
        t_start = os.path.getmtime(start_p)
        ck("blind START text agrees with marker creation instant within 1 s",
           abs(t_start - t_text) < 1.0,
           "text %.3f / file mtime %.3f" % (t_text, t_start))
        producers = ["v338_pcd_preregistration.json",
                     "v338_hypothesis_boundary.json",
                     "v338_pose_dataset.npz",
                     "v338_pose_net.pt",
                     "v338_pose_net_cert.json",
                     "v338_runner_derivation.json",
                     "v338_bit_identity.json",
                     "v338_activation.json",
                     "v338_dev_selection.json",
                     "v338_selected_arm.txt",
                     "v338_stage2_gate.json"]
        late = [(f, round(os.path.getmtime(os.path.join(PDIR, f))
                          - t_start, 3))
                for f in producers
                if os.path.getmtime(os.path.join(PDIR, f)) >= t_start]
        ck("ALL producer certificates predate the blind START", not late,
           late[:4])
        ck("no producer certificate is within 0.01 s of the START marker",
           all(os.path.getmtime(os.path.join(PDIR, f)) <= t_start - 0.01
               for f in producers))
        bjsons = sorted(glob.glob(os.path.join(PDIR, "v338_B?_*.json")))
        ck("all 4 blind results postdate the blind START",
           len(bjsons) == 4
           and all(os.path.getmtime(p) > t_start for p in bjsons),
           len(bjsons))

    # ---- D3. DEV arm selection recomputed from RAW DEV JSONs -------------
    arm_order = ["PCD_LOW", "PCD_MID", "PCD_HIGH"]
    dev_net = {}
    for arm in arm_order:
        n = 0
        for pool in ("D1", "D2"):
            o = rows(os.path.join(PDIR, "v338_%s_OFF_110.json" % pool))
            a = rows(os.path.join(PDIR, "v338_%s_%s.json" % (pool, arm)))
            n += (sum(1 for s in o
                      if a[s]["success"] and not o[s]["success"])
                  - sum(1 for s in o
                        if o[s]["success"] and not a[s]["success"]))
        dev_net[arm] = n
    best = sorted(dev_net,
                  key=lambda x: (-dev_net[x], arm_order.index(x)))[0]
    ck("DEV arm selection independently recomputed from raw DEV JSONs",
       sel["chosen_arm"] == best and sel["chosen_net"] == dev_net[best],
       "%s -> %s" % (dev_net, best))
    D1, D2 = list(range(69000, 69040)), list(range(70000, 70040))
    B1, B2 = list(range(71000, 71040)), list(range(72000, 72040))
    off, pcd = {}, {}
    for pl, ss in (("B1", B1), ("B2", B2)):
        o = rows(os.path.join(PDIR, "v338_%s_OFF_110.json" % pl))
        a = rows(os.path.join(PDIR, "v338_%s_PCD.json" % pl))
        ck("blind %s has exactly 40 paired fresh seeds" % pl,
           set(o) == set(a) == set(ss))
        off.update(o)
        pcd.update(a)
    ck("blind seed pools disjoint from DEV / CAL / TRAIN",
       not (set(off) & set(D1 + D2 + list(range(68000, 68008))
                           + list(range(67000, 67048)))))
    ok = sum(bool(r["success"]) for r in off.values())
    ak = sum(bool(r["success"]) for r in pcd.values())
    g = [s for s in off if pcd[s]["success"] and not off[s]["success"]]
    l = [s for s in off if off[s]["success"] and not pcd[s]["success"]]
    p_mc = float(min(1.0, 2 * binom.cdf(min(len(g), len(l)),
                                        len(g) + len(l), 0.5))) \
        if g or l else 1.0
    ck("verdict blind counts recomputed from raw JSON",
       v["blind"]["off"] == ok and v["blind"]["pcd"] == ak)
    ck("verdict gained/lost/net recomputed",
       v["blind"]["gained"] == len(g) and v["blind"]["lost"] == len(l)
       and v["blind"]["net"] == len(g) - len(l))
    ck("McNemar exact two-sided recomputed",
       abs(v["blind"]["mcnemar_exact_two_sided"] - p_mc) < 1e-9)
    ck("verdict clauses match blind per-pool deltas",
       v["blind"]["clauses"]["C2"] ==
       all(x["delta"] >= 0 for x in v["blind"]["per_pool"].values())
       and v["blind"]["clauses"]["C5"] ==
       all(x["official_delta"] >= 0 for x in v["blind"]["per_pool"].values()))
    ck("verdict is TIER-2 only if 5/5 and no hard cap",
       not (v["verdict"].startswith("TIER-2") and
            (v["blind"]["n_pass_5"] != 5 or v["dev_hard_cap_active"])))
    ck("history block untouched in verdict",
       v["unchanged"]["deployable_estimate"].startswith("45/60 = 75%")
       and "p=0.012939" in v["unchanged"]["tier1_seventh_block"])
    ck("negative / boundary result published as-is",
       v["honesty"]["negative_results_published"] is True
       and v["honesty"]["no_number_or_tier_changed"] is True)
    ck("exactly one blind measurement, no optional stopping",
       v["honesty"]["blind_measured_exactly_once"] is True
       and v["honesty"]["no_optional_stopping"] is True)
    ck("external numbers not used as project scores",
       v["honesty"]["external_numbers_not_used_as_project_scores"] is True)

    # ---- E. documentation ----------------------------------------------
    rep = T(os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md"))
    sta = T(os.path.join(RDIR, "FINAL_STATUS_v321.md"))
    rdm = T(os.path.join(RDIR, "README_v3.md"))
    ck("report has §10.37 with 8 subsections",
       all("### 10.37.%d" % i in rep for i in range(1, 9)))
    ck("report discloses the TIP falsification and the self-correction",
       "TIER-3 NEGATIVE (0/4)" in rep and "260b" in rep)
    ck("report discloses the oracle baseline negative delta",
       "5.46 px" in rep and "12.42 px" in rep)
    ck("certificate text/table angle mismatch disclosed truthfully",
       "0.0923 rad" in rep and "0.0916 rad" in rep
       and "不修改已冻结证书" in rep
       and "0.0923 rad" in cert["angle_precision_note"]
       and abs(cert["learned_pcdnet"]["angle_err_median_rad"]
               - 0.0916) < 1e-9)
    ck("report quotes the final verdict", v["verdict"] in rep)
    ck("status has §16", "## 16. v3.38 PCD" in sta)
    ck("README has v3.38 bullet", "- v3.38 新增" in rdm)
    ck("118 expects 49 pages",
       "EXPECTED_SLIDES = 49" in T(os.path.join(SDIR, "118_final_audit.py")))
    ck("archive docstring says 49-page deck and includes PCD",
       all("49-page deck" in T(p) and "ASR/PAM/RPR/PCD)" in T(p)
           for p in (os.path.join(ROOT, "make_v321_archive.py"),
                     os.path.join(SDIR, "make_v321_archive.py"))))

    n_pass = sum(c["ok"] for c in CK)
    out = dict(kind="V338 AUDIT", script="scripts/273_v338_audit.py",
               episodes_run_by_this_script=0,
               n_checks=len(CK), n_pass=n_pass,
               passed=(n_pass == len(CK)),
               verdict=v["verdict"],
               checks=CK)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("V338 AUDIT %d / %d pass" % (n_pass, len(CK)))
    for c in CK:
        if not c["ok"]:
            print("  FAIL", c["check"], c["detail"])
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
