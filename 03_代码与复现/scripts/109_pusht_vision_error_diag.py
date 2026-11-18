#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.20 READ-ONLY initial-frame vision-state error diagnosis.

Zero environment STEPS: only env.reset(seed) is called.  For each of the 40
frozen v3.15 DEV seeds we compare the deployable visual SE(2) estimate with
the live true T pose (read AFTER the fact, for diagnosis ONLY).  We then ask
whether initial-state estimation error predicts which seeds the frozen
deployable winner UAP_ROTGAIN fails.

This separates two different questions that the pi-accuracy verdict did NOT
answer:
  * v3.17 verdict: is the DISCRETE pi hypothesis right?  -> irrelevant.
  * here:          is the CONTINUOUS pose estimate accurate enough?
If continuous error is small and uncorrelated with success, then perception
is not the bottleneck and the remaining effort must go to PLANNING depth.

Output: 06_pusht/v320_vision_error_diag.json
"""
import os
import sys
import json
import math
import importlib.util

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import gymnasium as gym
import gym_pusht

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
sys.path.insert(0, SDIR)


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SDIR, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


b74 = load("ve_b74", "74_pusht_dcf_vision.py")
b75 = load("ve_b75", "75_pusht_visual_se2_cal.py")
b71 = b74.b71
BIAS, COG_D = b74.BIAS, b74.COG_D
wrap = b71.wrap
visual_pose = b75.visual_pose
state_of = b71.state_of

GOAL_TH = np.pi / 4.0


def pb(xs, ys):
    n = len(xs)
    ok = [x for x, y in zip(xs, ys) if y]
    bad = [x for x, y in zip(xs, ys) if not y]
    if not ok or not bad or n < 3:
        return None
    mu = sum(xs) / n
    sd = math.sqrt(sum((x - mu) ** 2 for x in xs) / n)
    if sd < 1e-9:
        return None
    p = len(ok) / n
    return round((sum(ok) / len(ok) - sum(bad) / len(bad))
                 / sd * math.sqrt(p * (1 - p)), 4)


def main():
    dev = json.load(open(os.path.join(PDIR, "v315_dev_formal.json"),
                         encoding="utf-8"))
    gap = json.load(open(os.path.join(PDIR, "v316_gap_diagnosis.json"),
                         encoding="utf-8"))
    rows = {int(r["seed"]): r for r in
            dev["conditions"]["UAP_ROTGAIN"]["rows"]}
    seeds = sorted(rows)
    gap_seeds = set(int(s) for s in gap["teacher_only_gap_seeds"])

    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    tab = []
    for sd in seeds:
        obs, _ = env.reset(seed=sd)          # NO env.step()
        im = np.asarray(obs["pixels"], np.uint8)
        u = env.unwrapped
        st = state_of(u)
        c_true = np.asarray(st[2:4], np.float64)
        th_true = float(st[4])
        vp = visual_pose(im)
        if vp is None:
            tab.append(dict(seed=sd, vp_available=False))
            continue
        c_vis = np.asarray([vp[0], vp[1]], np.float64)
        th_vis = float(wrap(float(vp[2]) + BIAS))
        c_err = float(np.linalg.norm(c_vis - c_true))
        e_raw = abs(float(wrap(th_true - th_vis)))
        e_pi = min(e_raw, abs(float(wrap(th_true - th_vis + np.pi))))
        tab.append(dict(
            seed=sd, vp_available=True,
            centroid_error_px=round(c_err, 2),
            angle_error_deg=round(float(np.degrees(e_raw)), 2),
            angle_error_pi_invariant_deg=round(float(np.degrees(e_pi)), 2),
            goal_angle_error_deg=round(float(np.degrees(
                abs(wrap(GOAL_TH - th_true)))), 2),
            success=bool(rows[sd].get("success")),
            max_reward=round(float(rows[sd].get("max_coverage", 0)), 4),
            is_teacher_only_gap=bool(sd in gap_seeds)))
    env.close()

    good = [r for r in tab if r.get("vp_available")]
    xs = {
        "centroid_error_px": [r["centroid_error_px"] for r in good],
        "angle_error_deg": [r["angle_error_deg"] for r in good],
        "angle_error_pi_invariant_deg": [
            r["angle_error_pi_invariant_deg"] for r in good],
        "goal_angle_error_deg": [r["goal_angle_error_deg"] for r in good],
    }
    ys = [r["success"] for r in good]
    ok = [r for r in good if r["success"]]
    bad = [r for r in good if not r["success"]]

    def mean(xs_, key):
        return round(sum(x[key] for x in xs_) / len(xs_), 3) if xs_ else None

    out = dict(
        version="v3.20",
        script="scripts/109_pusht_vision_error_diag.py",
        kind="READ-ONLY initial-frame diagnosis; ZERO env.step() executed",
        source=dict(dev="06_pusht/v315_dev_formal.json (frozen)",
                    gap="06_pusht/v316_gap_diagnosis.json"),
        n_seeds=len(seeds), n_visual_pose_available=len(good),
        point_biserial_error_vs_success={k: pb(v, ys)
                                         for k, v in xs.items()},
        group_means=dict(
            success={k: mean(ok, k) for k in xs},
            fail={k: mean(bad, k) for k in xs}),
        teacher_only_gap_vs_rest=dict(
            gap_n=sum(1 for r in good if r["is_teacher_only_gap"]),
            gap_centroid_error=mean(
                [r for r in good if r["is_teacher_only_gap"]],
                "centroid_error_px"),
            gap_angle_pi_invariant=mean(
                [r for r in good if r["is_teacher_only_gap"]],
                "angle_error_pi_invariant_deg"),
            rest_centroid_error=mean(
                [r for r in good if not r["is_teacher_only_gap"]],
                "centroid_error_px"),
            rest_angle_pi_invariant=mean(
                [r for r in good if not r["is_teacher_only_gap"]],
                "angle_error_pi_invariant_deg")),
        honesty=dict(zero_env_steps=True,
                     true_pose_read_after_the_fact_diagnostics_only=True,
                     privileged_pose_never_used_in_control=True,
                     frozen_results_not_modified=True,
                     loo_or_routing_not_claimed=True),
        rows=tab,
    )
    path = os.path.join(PDIR, "v320_vision_error_diag.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("wrote", path)
    print("visual_pose available %d/%d" % (len(good), len(seeds)))
    print("point-biserial:", out["point_biserial_error_vs_success"])
    print("success means:", out["group_means"]["success"])
    print("fail means   :", out["group_means"]["fail"])
    print("gap vs rest  :", out["teacher_only_gap_vs_rest"])


if __name__ == "__main__":
    main()
