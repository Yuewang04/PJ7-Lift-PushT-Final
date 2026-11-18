#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""260 - v3.38 ZERO-EPISODE external-innovation / perception-gap diagnosis.

Reads ONLY frozen artefacts and the final report.  No env is constructed,
no episode is run.  This is POST-HOC motivation, NOT prospective evidence.
"""
import json
import os
import re

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v338_perception_gap.json")
READ_DATE = "2026-11-08"


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def main():
    cal = J("v311_visual_se2_cal.json")
    topo = J("v337_failure_topology.json")
    verd = J("v337_rpr_verdict.json")
    rep = open(os.path.join(ROOT, "05_report", "PJ7_FINAL_REPORT_v321.md"),
               encoding="utf-8").read()

    heads = re.findall(r"^#{2}\s+(10\.\d+\s+[^\n]*)", rep, re.M)
    mech = [h.strip() for h in heads]
    assert len(mech) >= 15, "expected >=15 registered mechanism sections"
    tip = [h for h in mech if "v3.32 TIP" in h]
    tsa = [h for h in mech if "v3.29 TSA" in h]
    assert tip and tsa, "prior perception rounds must be present"

    # Frozen perception evidence; these numbers are NOT re-measured here.
    assert cal["skew_pi_disambiguation_accuracy"] == 0.5
    assert cal["residual_centroid_error_px"]["p90"] > 80.0
    diag = topo["diagnosis"]
    assert diag["global_search_failures"] == 10

    external = [
        dict(
            source="github.com/GuanyaShi/heuristic-control",
            read_on=READ_DATE,
            kind="independent 120-iteration heuristic-policy hillclimb",
            what_they_tried=("state machines, peak-lock, stagnation "
                             "perturbation, micro-grid finisher, phased "
                             "ensembles, exact pymunk replica MPC, "
                             "single/multi-step CEM, sticky-plan CEM"),
            result=("final canonical v120 ~1.5% mean / 2.5% peak success "
                    "on fresh 200-scene eval; README: 'All major algorithm "
                    "classes within the rules land in the same statistical "
                    "band'"),
            lesson=("adding more inference-side candidate generation / "
                    "scoring / recovery heuristics produces a REAL plateau; "
                    "even a 1e-6-accurate replica MPC does not escape it "
                    "(simulation-vs-execution divergence)"),
            relevance=("our v3.22-v3.37 = 15 rounds of exactly this class "
                       "of mechanism, all TIER-3"),
        ),
        dict(
            source="github.com/yimingli1998/GPI (arXiv:2510.08787)",
            read_on=READ_DATE,
            kind="Geometry-aware Policy Imitation",
            what_they_tried=("demonstrations as geometric curves inducing "
                             "distance/flow fields + k-nearest-neighbour "
                             "retrieval; a ResNet18 is fine-tuned to "
                             "REGRESS OBJECT POSE from each image frame so "
                             "the vision policy queries the SAME geometry-"
                             "aware metric as the state planner"),
            result=("reported higher success than diffusion policies with "
                    "20-100x faster inference; default relative action "
                    "space; explicit --no-relative-action ablation"),
            lesson=("the winning move is to FIX PERCEPTION / global "
                    "guidance, not to add another local scoring term"),
            relevance=("our frozen estimator is classical image moments "
                       "with a chance-level pi branch"),
        ),
        dict(
            source="arXiv:2608.18227 (Xie, Chen & Goldberg, 2026)",
            read_on=READ_DATE,
            kind="agentic code-as-policy, Table 1 on 200 seeds",
            what_they_tried=("vision closed-loop perception: colour "
                             "segmentation, physical sensor model, "
                             "coarse-to-fine IoU template fitting, one-time "
                             "scale calibration, per-push friction-gain "
                             "adaptation; four-phase plan/approach/push/"
                             "retreat controller with recovery pushes"),
            result=("state controller 100.0% success / 96.8% mean coverage; "
                    "vision controller 97.2% / 94.2%; LeRobot diffusion "
                    "policy 62.5% / 87.4%"),
            lesson=("closing the STATE-VISION gap (100 -> 97.2) is a "
                    "perception problem; an explicit pose-fitting stack is "
                    "what makes it small"),
            relevance=("our state-vision gap is 54/60 vs 45/60 = 15pp"),
        ),
        dict(
            source="github.com/huggingface/lerobot + clear-nus/ltldog",
            read_on=READ_DATE,
            kind="learned visuomotor policies (DP / ACT) from demonstrations",
            what_they_tried=("200 human demonstrations, ResNet18 + U-Net "
                             "denoiser, action chunking; LTLDoG extends DP "
                             "with temporal-logic guidance"),
            result=("public LeRobot DP PushT checkpoint 62.5% success under "
                    ">=95% coverage on 200 seeds"),
            lesson="learning a closed-loop mapping from pixels to actions",
            relevance=("a different paradigm from our model-based greedy "
                       "candidate search"),
        ),
    ]

    gap = dict(
        kind="ZERO-EPISODE post-hoc external-innovation / perception-gap diagnosis",
        script="scripts/260_v338_perception_gap.py",
        episodes_run_by_this_script=0,
        read_on=READ_DATE,
        our_mechanism_history=dict(
            n_top_level_10x_sections=len(mech),
            sections=mech[-18:],
            prior_perception_rounds=dict(
                v329_TSA=tsa[0], v332_TIP=tip[0],
                note=("Perception HAS been intervened on before. The "
                      "novelty claim must therefore be narrowed to the "
                      "UNTESTED sub-hypothesis; see "
                      "06_pusht/v338_hypothesis_boundary.json")),
            shared_structure=("exact-replica branch rollout -> 9-D feature "
                              "phi -> expert-weighted greedy candidate "
                              "score -> CEM polish -> depth-2 lookahead -> "
                              "16-step execution; 15 rounds changed "
                              "candidate generation, scoring, perception "
                              "gating, planning horizon, static stroke "
                              "scale, proposal memory and phase structure, "
                              "but NEVER replaced the pose estimator itself"),
            all_tiers="v3.22-v3.37 all TIER-3 / negative or metric-artifact",
            latest=dict(verdict=verd["verdict"],
                        blind=verd["blind"]["off"],
                        blind_rpr=verd["blind"]["rpr"])),
        frozen_perception_evidence=dict(
            certificate="06_pusht/v311_visual_se2_cal.json",
            estimator=("colour mask -> connected component -> image "
                       "moments: centroid + mod-pi principal axis; CoG "
                       "offset fitted offline; pi branch disambiguated "
                       "online by scalar reward + exact replica"),
            skew_pi_disambiguation_accuracy=cal[
                "skew_pi_disambiguation_accuracy"],
            raw_centroid_error_median_px=cal[
                "raw_centroid_error_px"]["median"],
            residual_centroid_error_median_px=cal[
                "residual_centroid_error_px"]["median"],
            residual_centroid_error_p90_px=cal[
                "residual_centroid_error_px"]["p90"],
            interpretation=("0.5 == chance: the third moment carries NO "
                            "usable pi information; p90 86 px on a 512 px "
                            "arena is a large state error fed directly "
                            "into every exact-replica branch rollout")),
        frozen_failure_topology=dict(
            certificate="06_pusht/v337_failure_topology.json",
            teacher=topo["teacher_success"], student=topo["student_success"],
            recoverable=len(topo["recoverable_seeds"]),
            global_search_failures=diag["global_search_failures"],
            boundary_or_dwell_failures=diag["boundary_or_dwell_failures"]),
        external=external,
        synthesis=dict(
            claim=("An independent 120-iteration hillclimb hit a hard "
                   "plateau with the SAME mechanism family we have used "
                   "15 times. The external approaches that actually reach "
                   "97-100% differ at the PERCEPTION layer (learned pose "
                   "regression in GPI; IoU template fitting in the agentic "
                   "vision controller) or at the POLICY layer (learned DP / "
                   "retrieval flow fields), not at the local scoring layer."),
            hypothesis_H_A=("A learned SE(2) pose corrector, distilled "
                            "offline from privileged synthetic labels, "
                            "reduces held-out pose error AND converts some "
                            "of the 10 global-search failures into "
                            "successes."),
            hypothesis_H_0=("Perception is not the binding constraint: "
                            "pose error falls but blind success does not "
                            "improve (or degrades). The block must then be "
                            "published as a negative result."),
            falsifiable_by=("v338_pose_net_cert.json (model quality) AND "
                            "v338_pcd_verdict.json (one prospective blind "
                            "test); a model-quality gain alone CANNOT "
                            "raise any Tier"),
            non_comparability=("Their success criterion is >=95% final "
                               "coverage / 200 seeds / up to 223-300 steps; "
                               "ours is coverage >=0.90 held 5 consecutive "
                               "steps within 300 steps. Numbers are NOT "
                               "directly comparable and must never be "
                               "quoted as if they were.")),
        honesty=dict(
            post_hoc_only=True,
            no_prospective_evidence=True,
            no_historical_number_changed=True,
            no_new_episode=True,
            external_claims_from_public_pages=True),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(gap, f, ensure_ascii=False, indent=1)
    print("wrote", OUT)
    print("mechanism sections", len(mech), "| skew pi acc",
          cal["skew_pi_disambiguation_accuracy"], "| CoG p90 px",
          cal["residual_centroid_error_px"]["p90"])
    print("external sources", len(external), "| episodes run: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
