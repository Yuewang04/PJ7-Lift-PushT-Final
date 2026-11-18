#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.20 ISCR: initial-state-conditioned routing, ZERO-EPISODE LOO study.

Why
---
On the frozen 40-seed v3.15 DEV pool the union of 5 deployable UAP configs
solves 34/40 while the best single config solves 25/40.  v3.19 BPE tried to
switch experts DURING an episode and got WORSE (8/16): alternating experts
breaks the coherence of a 300-step push trajectory.  Complementarity is a
per-INITIAL-STATE property, not a per-chunk property.

ISCR therefore selects ONE config from the initial observation, before the
episode starts, and keeps it for the whole episode.  This is classical
algorithm selection / meta-policy routing, but with a strictly deployable
feature extractor (one RGB frame + agent_pos only).

Protocol
--------
* Labels come ONLY from the already-frozen v315_dev_formal.json.  No seed is
  re-run, no result is re-scored, no confirmation seed is touched.
* The feature extractor performs env.reset(seed) ONLY.  It never calls
  env.step(), so ZERO evaluation episodes are executed here.
* Leave-one-seed-out (LOO): the prediction for seed i is made from the other
  39 seeds' labels.  A config chosen for seed i counts as correct iff that
  config solved seed i in the frozen JSON.
* A PRIVILEGED feature variant (reading the live true T pose) is included as
  an explicitly NON-deployable diagnostic ceiling, never as a candidate.
* LOO on the DEV pool is EXPLORATORY evidence only, not confirmatory.

Output: 06_pusht/v320_iscr_loo.json
"""
import os
import sys
import json
import time
import argparse

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import gymnasium as gym
import gym_pusht

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
sys.path.insert(0, SDIR)
import importlib.util


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SDIR, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


b74 = load("iscr_b74", "74_pusht_dcf_vision.py")
b75 = load("iscr_b75", "75_pusht_visual_se2_cal.py")
b71 = b74.b71
BIAS, COG_D = b74.BIAS, b74.COG_D
wrap = b71.wrap
visual_pose = b75.visual_pose

GOAL = np.array([256.0, 256.0], np.float64)
GOAL_TH = np.pi / 4.0

CONFIGS = ["UAP_FULL", "UAP_NO_ROT", "UAP_NO_CP",
           "UAP_NO_ADAPT", "UAP_ROTGAIN"]


def feat_visual(im, agent, vp):
    """Deployable features: one 96x96 RGB frame + 2-D agent_pos."""
    if vp is None:
        c = np.array([256.0, 256.0], np.float64)
        th = 0.0
    else:
        c = np.array([vp[0], vp[1]], np.float64)
        th = float(wrap(float(vp[2]) + BIAS))
    g = (GOAL - c) / 256.0
    a = np.asarray(agent, np.float64) / 512.0
    ac = (np.asarray(agent, np.float64) - c) / 512.0
    ag = (GOAL - np.asarray(agent, np.float64)) / 512.0
    grey = np.asarray(im, np.float64).mean(axis=2) / 255.0
    f = [
        g[0], g[1], float(np.linalg.norm(g)),
        np.sin(2.0 * th), np.cos(2.0 * th),
        np.sin(4.0 * th), np.cos(4.0 * th),
        a[0], a[1], float(np.linalg.norm(ac)), float(np.linalg.norm(ag)),
        float(grey.mean()), float(grey.std()),
        float(np.mean(np.abs(np.diff(grey, axis=0)))),
        float(np.mean(np.abs(np.diff(grey, axis=1)))),
    ]
    return np.asarray(f, np.float64)


def feat_privileged(u):
    """NON-deployable diagnostic ceiling: live true T pose."""
    st = b71.state_of(u) if hasattr(b71, "state_of") else None
    if st is None:
        body = u.block
        c = np.asarray(body.position, np.float64)
        th = float(body.angle)
    else:
        c = np.asarray(st[2:4], np.float64)
        th = float(st[4])
    ag = np.asarray(u.agent.position, np.float64)
    g = (GOAL - c) / 256.0
    a = ag / 512.0
    ac = (ag - c) / 512.0
    return np.asarray([
        g[0], g[1], float(np.linalg.norm(g)),
        np.sin(2.0 * th), np.cos(2.0 * th),
        np.sin(4.0 * th), np.cos(4.0 * th),
        a[0], a[1], float(np.linalg.norm(ac)),
        float(np.linalg.norm((GOAL - ag) / 512.0)),
        0.0, 0.0, 0.0, 0.0,
    ], np.float64)


def loo_knn(X, Y, k, metric="zscore"):
    """LOO kNN router.  Returns predicted config index per seed."""
    n = X.shape[0]
    if metric == "zscore":
        mu, sd = X.mean(axis=0), X.std(axis=0)
        sd = np.where(sd < 1e-8, 1.0, sd)
        Z = (X - mu) / sd
    else:
        Z = X.copy()
    prior = Y.mean(axis=0)
    pred = []
    for i in range(n):
        d = np.linalg.norm(Z - Z[i], axis=1)
        d[i] = np.inf
        nb = np.argsort(d)[:min(k, n - 1)]
        sc = Y[nb].mean(axis=0)
        # Bayesian shrinkage toward the global prior, then deterministic
        # tie-break by prior success rate (declared before evaluation).
        sc = 0.85 * sc + 0.15 * prior
        order = np.lexsort((np.arange(Y.shape[1]), -sc))
        pred.append(int(order[0]))
    return np.asarray(pred, np.int64)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(
        PDIR, "v320_iscr_loo.json"))
    args = ap.parse_args()

    dev = json.load(open(os.path.join(PDIR, "v315_dev_formal.json"),
                         encoding="utf-8"))
    seeds = sorted(int(r["seed"]) for r in
                   dev["conditions"]["UAP_FULL"]["rows"])
    Y = np.zeros((len(seeds), len(CONFIGS)), np.float64)
    for ci, name in enumerate(CONFIGS):
        rows = {int(r["seed"]): r for r in dev["conditions"][name]["rows"]}
        for si, sd in enumerate(seeds):
            Y[si, ci] = 1.0 if rows[sd].get("success") else 0.0

    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    XV, XP = [], []
    t0 = time.time()
    for sd in seeds:
        obs, _ = env.reset(seed=sd)          # NO env.step() anywhere
        im = np.asarray(obs["pixels"], np.uint8)
        agent = np.asarray(obs["agent_pos"], np.float64)
        vp = visual_pose(im)
        XV.append(feat_visual(im, agent, vp))
        XP.append(feat_privileged(env.unwrapped))
    env.close()
    XV = np.asarray(XV, np.float64)
    XP = np.asarray(XP, np.float64)
    XV = np.nan_to_num(XV, nan=0.0, posinf=0.0, neginf=0.0)
    XP = np.nan_to_num(XP, nan=0.0, posinf=0.0, neginf=0.0)

    best_single = int(Y.sum(axis=0).max())
    oracle = int((Y.sum(axis=1) > 0).sum())
    expected_random = float(Y.mean())
    results = []
    for fs_name, X in [("visual_deployable", XV),
                       ("privileged_NOT_deployable", XP)]:
        for k in (1, 3, 5, 7, 11):
            pred = loo_knn(X, Y, k)
            hit = Y[np.arange(len(seeds)), pred]
            results.append(dict(
                features=fs_name, k=k, loo_correct=int(hit.sum()),
                loo_rate=round(float(hit.mean()), 4),
                predicted_config_counts={
                    CONFIGS[j]: int((pred == j).sum())
                    for j in range(len(CONFIGS))},
                distinct_configs=int(len(set(pred.tolist()))),
                per_seed=[dict(seed=seeds[i],
                               predicted=CONFIGS[pred[i]],
                               correct=bool(hit[i]))
                          for i in range(len(seeds))]))

    best = max(results, key=lambda r: (r["loo_correct"],
                                       r["features"] == "visual_deployable",
                                       -r["k"]))
    out = dict(
        version="v3.20",
        script="scripts/108_pusht_iscr_diag.py",
        kind="ZERO-EPISODE LOO routing study; only env.reset() was used",
        source="06_pusht/v315_dev_formal.json (frozen, unchanged)",
        seeds=[seeds[0], seeds[-1]], n_seeds=len(seeds),
        configs=CONFIGS,
        references=dict(
            best_single=dict(n=best_single, rate=round(
                best_single / len(seeds), 4)),
            oracle_union=dict(n=oracle, rate=round(oracle / len(seeds), 4),
                              note="NOT a deployable policy"),
            expected_random_config_rate=round(expected_random, 4),
        ),
        results=results,
        best_loo=dict(features=best["features"], k=best["k"],
                      loo_correct=best["loo_correct"],
                      loo_rate=best["loo_rate"]),
        honesty=dict(
            zero_env_steps=True,
            labels_from_frozen_json_only=True,
            loo_is_exploratory_not_confirmatory=True,
            confirmation_seeds_untouched="19000..19019",
            privileged_features_diagnostic_only=True,
            no_result_modified_or_merged=True,
            note="A LOO router trained and evaluated on the SAME 40-seed "
                 "DEV pool cannot be reported as generalisation evidence. "
                 "If it looks promising it must still be frozen and then "
                 "tested once on a novel pre-registered seed block."),
        elapsed_s=round(time.time() - t0, 1),
    )
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("wrote", args.out)
    print("best_single=%d oracle_union=%d expected_random=%.3f"
          % (best_single, oracle, expected_random))
    for r in results:
        print("  %-28s k=%2d  LOO %2d/%d = %.3f  distinct=%d"
              % (r["features"], r["k"], r["loo_correct"], len(seeds),
                 r["loo_rate"], r["distinct_configs"]))
    print("best:", out["best_loo"])


if __name__ == "__main__":
    main()
