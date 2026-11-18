#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""263 - v3.38 synthetic privileged-LABEL dataset (zero policy evaluation).

Single-frame renders only: env.reset(seed) followed by repeated
env.unwrapped._set_state(...) + get_obs().  NO rollout, NO reward, NO
outcome, NO evaluation seed.  Labels are read offline from
env.unwrapped.block and are NEVER available to the deployed policy.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import gymnasium as gym
import gym_pusht

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v338_pose_dataset.npz")
MAN = os.path.join(PDIR, "v338_dataset_manifest.json")
TRAIN = list(range(67000, 67040))
VAL = list(range(67040, 67048))
RENDERS = 150
RNG_SEED = 20261109


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SDIR, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


ace = load("pcd_ace97", "97_pusht_ace.py")
visual_pose = ace.b75.visual_pose


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--manifest", default=MAN)
    args = ap.parse_args()
    spec = json.load(open(os.path.join(PDIR, "v338_pcd_preregistration.json"),
                          encoding="utf-8"))
    assert spec["offline_training"]["rng_seed"] == RNG_SEED
    assert spec["offline_training"]["renders_per_seed"] == RENDERS

    rng = np.random.default_rng(RNG_SEED)
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    u = env.unwrapped
    X, Y, S, C = [], [], [], []
    t0 = time.time()
    per_seed = {}
    for sd in TRAIN + VAL:
        env.reset(seed=int(sd))
        n_ok = 0
        for _ in range(RENDERS):
            ax, ay = rng.uniform(20, 490, 2)
            x, y = rng.uniform(110, 400, 2)
            th = float(rng.uniform(-np.pi, np.pi))
            u._set_state(np.asarray([ax, ay, x, y, th], np.float64))
            im = np.asarray(u.get_obs()["pixels"], np.uint8).copy()
            vp = visual_pose(im)
            if vp is None:
                continue
            cx, cy, phi, skew, area = vp
            # read ACTUAL resulting CoG pose (75's documented caveat)
            px = float(u.block.position.x)
            py = float(u.block.position.y)
            pt = float(u.block.angle)
            X.append(im)
            Y.append([px / 512.0, py / 512.0,
                      np.sin(pt), np.cos(pt)])
            S.append(int(sd))
            C.append([cx / 512.0, cy / 512.0, phi, float(area)])
            n_ok += 1
        per_seed[str(sd)] = n_ok
    env.close()

    Xa = np.asarray(X, np.uint8)
    Ya = np.asarray(Y, np.float32)
    Sa = np.asarray(S, np.int32)
    Ca = np.asarray(C, np.float32)
    np.savez_compressed(args.out, X=Xa, Y=Ya, S=Sa, C=Ca)
    sha = hashlib.sha256(open(args.out, "rb").read()).hexdigest()
    tr = int(np.isin(Sa, TRAIN).sum())
    va = int(np.isin(Sa, VAL).sum())
    assert tr > 0 and va > 0 and tr + va == len(Sa)
    man = dict(
        kind="v3.38 synthetic privileged-label single-frame dataset",
        script="scripts/263_v338_make_dataset.py",
        episodes_run_by_this_script=0,
        note=("These are single-frame RENDERS, not control episodes. No "
              "reward, no success label, no evaluation seed is present."),
        preregistration_sha256=hashlib.sha256(
            open(os.path.join(PDIR, "v338_pcd_preregistration.json"),
                 "rb").read()).hexdigest(),
        dataset_file=os.path.basename(args.out),
        dataset_sha256=sha,
        dataset_bytes=os.path.getsize(args.out),
        shape=dict(X=list(Xa.shape), Y=list(Ya.shape)),
        n_frames=int(len(Sa)), n_train_frames=tr, n_val_frames=va,
        train_seeds=[TRAIN[0], TRAIN[-1]],
        val_seeds=[VAL[0], VAL[-1]],
        frames_per_seed=per_seed,
        label_source="env.unwrapped.block.position / block.angle, OFFLINE only",
        classical_constants=dict(
            theta_bias_mod_pi_rad=float(ace.BIAS),
            cog_offset_body_frame=[float(v) for v in ace.COG_D]),
        honesty=dict(no_teacher=True, no_reward_label=True,
                     no_privileged_state_at_inference=True,
                     train_val_split_by_seed=True,
                     val_used_only_for_model_selection=True),
        elapsed_s=round(time.time() - t0, 1))
    with open(args.manifest, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=1)
    print("dataset", Xa.shape, "train", tr, "val", va,
          "bytes", man["dataset_bytes"], "sha", sha[:16])
    print("wrote", args.manifest, "| policy episodes run: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
