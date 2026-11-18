#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""260b - ZERO-EPISODE hypothesis-boundary addendum (before ANY training).

The 260 external-survey certificate over-claimed novelty by implying the
perception layer had never been touched.  The project's own frozen report
section 10.31 (v3.32 TIP) DID replace the perception representation and
falsified the ANGLE-precision hypothesis.  This addendum narrows the v3.38
hypothesis to the part TIP never blind-tested, WITHOUT changing the frozen
pre-registration's seed pools, arms, statistics, clauses or verdict rule.
"""
import glob
import hashlib
import json
import os
import re

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v338_hypothesis_boundary.json")


def main():
    # No training/evaluation artefact may exist when this is written.
    forbidden = []
    for pat in ("v338_pose_dataset.npz", "v338_pose_net.pt",
                "v338_pose_net_cert.json", "v338_dataset_manifest.json",
                "v338_D*.json", "v338_B*.json", "v338_cal*.json"):
        forbidden += glob.glob(os.path.join(PDIR, pat))
    assert not forbidden, "boundary addendum must predate ALL training/eval"

    rep = open(os.path.join(ROOT, "05_report", "PJ7_FINAL_REPORT_v321.md"),
               encoding="utf-8").read()
    sec = rep[rep.index("## 10.31 v3.32 TIP"):
              rep.index("## 10.32 v3.33 JCAP")]
    # Verbatim frozen facts, asserted rather than paraphrased.
    for token in ("4.25°", "1.10°", "99.0%", "TIP_ANGLE", "65", "64",
                  "TIER-3 NEGATIVE (0/4)"):
        assert token in sec, "frozen TIP fact missing: " + token
    assert "`TIP_FULL`" in sec and "TIP_ANGLE" in sec
    cal = json.load(open(os.path.join(PDIR, "v311_visual_se2_cal.json"),
                         encoding="utf-8"))
    assert cal["residual_centroid_error_px"]["p90"] > 80.0
    gap = json.load(open(os.path.join(PDIR, "v338_perception_gap.json"),
                         encoding="utf-8"))
    spec_p = os.path.join(PDIR, "v338_pcd_preregistration.json")
    spec = json.load(open(spec_p, encoding="utf-8"))
    assert spec["frozen_before_any_v338_episode_or_training"] is True

    doc = dict(
        kind="ZERO-EPISODE hypothesis-boundary addendum / correction of a "
             "novelty over-claim",
        script="scripts/260b_v338_hypothesis_boundary.py",
        episodes_run_by_this_script=0,
        written_before_any_v338_training_or_episode=True,
        frozen_preregistration_sha256=hashlib.sha256(
            open(spec_p, "rb").read()).hexdigest(),
        preregistration_edited=False,
        correction=dict(
            over_claim=("260_v338_perception_gap.py and the frozen spec's "
                        "motivation imply perception had never been "
                        "intervened on. That is FALSE."),
            frozen_counterevidence=dict(
                report_section="05_report/PJ7_FINAL_REPORT_v321.md §10.31",
                version="v3.32 TIP (template-IoU perception representation)",
                zero_episode_diagnostic=(
                    "angle abs err median 4.25deg -> 1.10deg; p90 6.62deg "
                    "-> 2.64deg; pi-branch agreement with truth 99.0%"),
                dev=("TIP_ANGLE 36/40 + 37/40 vs OFF 28/40 + 29/40, "
                     "net +16; selected arm"),
                blind=("OFF 65/80 -> TIP 64/80, gained 11 / lost 12, "
                       "McNemar p=1.000000, C1-C4 0/4, "
                       "TIER-3 NEGATIVE (0/4)"),
                report_conclusion=(
                    "'teacher 90% 与 deployable 75% 之间的差距不是由角度"
                    "估计误差造成的'; descriptive max_coverage rose "
                    "+3.6pp but did not cross the 5-step hold gate")),
            consequence=("The ANGLE-precision hypothesis is FALSIFIED in "
                         "this project. A sixteenth round that only "
                         "re-fixes orientation would be a repeat, not an "
                         "innovation.")),
        narrowed_hypothesis=dict(
            remains_untested=(
                "v3.32's ONLY blind-tested arm was TIP_ANGLE. The "
                "TIP_FULL arm added centroid refinement but was measured "
                "in DEV ONLY and never taken to a blind test."),
            frozen_position_evidence=dict(
                certificate="06_pusht/v311_visual_se2_cal.json",
                residual_centroid_error_p90_px=cal[
                    "residual_centroid_error_px"]["p90"],
                residual_centroid_error_median_px=cal[
                    "residual_centroid_error_px"]["median"],
                note=("The frozen moments estimator's CoG position "
                      "residual p90 is 86.05 px on a 512 px arena. TIP's "
                      "published diagnostic reports ANGLE error only.")),
            H_A_narrow=("A learned full-SE(2) pose corrector that fixes "
                        "BOTH CoG translation and full-2pi orientation "
                        "improves the project judge on fresh blind seeds."),
            H_0_narrow=("If it fails, then NEITHER angle NOR position "
                        "perception precision is the binding constraint: "
                        "the whole perception family is closed, and "
                        "future work must rewrite the contact-level "
                        "controller rather than add a seventeenth module."),
            why_still_falsifiable=("Different intervention (data-driven "
                                   "distillation vs hand-built template "
                                   "IoU), different corrected variable "
                                   "(CoG translation included), fresh "
                                   "pre-registered blind seeds, and a "
                                   "symmetric negative that closes a "
                                   "hypothesis family.")),
        unchanged_by_this_addendum=dict(
            seed_pools="unchanged",
            arms="unchanged (off / 0.35 / 0.70 / 1.00)",
            acceptance_clauses="unchanged (C1-C5)",
            statistics="unchanged (Wilson / McNemar / bootstrap B=10000 "
                       "seed 20261109 / C5 dual judge)",
            verdict_rule="unchanged; highest still TIER-2 (5/5), never "
                         "replaces Tier 1",
            dev_hard_cap="unchanged",
            frozen_110="unchanged"),
        external_meta_finding=dict(
            source="github.com/GuanyaShi/heuristic-control",
            independent_result=("120 iterations of heuristic/classical "
                                "control, final ~1.5% mean / 2.5% peak "
                                "success on fresh 200-scene eval; README "
                                "concludes all major algorithm classes "
                                "land in the same statistical band, and "
                                "even a 1e-6-accurate replica MPC does not "
                                "escape it"),
            implication=("Our v3.22-v3.37 belong to the same mechanism "
                         "family. A seventeenth pluggable module has no "
                         "external support. The only externally supported "
                         "untried direction left is a WHOLESALE controller "
                         "rewrite (four-phase contact-level state machine "
                         "as in arXiv:2608.18227) or a learned closed-loop "
                         "policy from demonstrations (DP / ACT / GPI)."),
            budget_note=("This v3.38 block is therefore the LAST "
                         "single-variable perception test; a negative "
                         "result must close the family, not trigger another "
                         "patch.")),
        honesty=dict(
            no_episode_run=True, no_training_run=True,
            no_preregistration_edit=True,
            novelty_claim_corrected_before_any_data=True,
            negative_results_published=True,
            external_numbers_not_used_as_project_scores=True,
            gap_certificate_external_sources=len(gap["external"])),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print("wrote", OUT)
    print("frozen TIP facts asserted | prereg sha",
          doc["frozen_preregistration_sha256"][:16],
          "| edited", doc["preregistration_edited"])
    print("episodes / training runs: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
