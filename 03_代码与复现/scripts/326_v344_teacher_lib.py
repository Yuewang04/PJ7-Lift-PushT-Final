#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""326 - v3.44 TDB: OFFLINE teacher demonstration library generation.

Runs the FROZEN 51 CEM teacher on the pre-declared generation-seed pool
(89000..89059) through a recording env proxy that persists ONLY deployable
observables:

    data/images  96x96x3 uint8   (what the deployable policy sees)
    data/actions (2,) float32    (the committed action)
    data/states  (2,) float32    (agent_pos)
    data/rewards, episode_index, episode_start, episode_len

Privileged block truth is used INSIDE the teacher planner exactly as in 51,
but is NEVER persisted to disk and NEVER read at deployment.  The library is
a frozen offline asset, structurally identical to pusht_demos.hdf5.

HONESTY: this script DOES run episodes -- they are OFFLINE ASSET-GENERATION
episodes, NOT effect-estimation episodes.  Generation seeds never enter
CAL / DEV / blind and never appear in any effect estimate.

Also writes a per-frame visual geometry centre array (T centroid in pixels)
so DEMO_C for teacher frames is produced by the SAME visual estimator, not
by privileged truth and not by a fallback constant.
"""
import glob
import hashlib
import importlib.util
import json
import os
import sys
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import h5py
import numpy as np
import gymnasium as gym
import gym_pusht  # noqa: F401

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SDIR = os.path.join(ROOT, "scripts")
PDIR = os.path.join(ROOT, "06_pusht")
sys.path.insert(0, SDIR)
os.chdir(SDIR)

H5_OUT = os.path.join(PDIR, "v344_teacher_demos.hdf5")
GEOM_OUT = os.path.join(PDIR, "v344_teacher_geom.npz")
CERT_OUT = os.path.join(PDIR, "v344_teacher_library_certificate.json")
SPEC_PATH = os.path.join(PDIR, "v344_tdb_preregistration.json")
NOV_PATH = os.path.join(PDIR, "v344_tdb_novelty_certificate.json")


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SDIR, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class RecordingEnv:
    """Pass-through proxy that records deployable observables only."""

    def __init__(self, env):
        self._env = env
        self.frames = []
        self.agents = []
        self.actions = []
        self.rewards = []

    @property
    def unwrapped(self):
        return self._env.unwrapped

    def reset(self, seed=None):
        obs, info = self._env.reset(seed=seed)
        self.frames = [np.asarray(obs["pixels"], np.uint8).copy()]
        self.agents = [np.asarray(obs["agent_pos"], np.float64).copy()]
        self.actions = []
        self.rewards = []
        return obs, info

    def step(self, a):
        a = np.asarray(a, np.float32)
        self.actions.append(np.asarray(a, np.float64).copy())
        obs, r, term, trunc, info = self._env.step(a)
        self.frames.append(np.asarray(obs["pixels"], np.uint8).copy())
        self.agents.append(np.asarray(obs["agent_pos"], np.float64).copy())
        self.rewards.append(float(r))
        return obs, r, term, trunc, info


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    # ---- preconditions: preregistration + novelty BEFORE any episode ----
    assert os.path.isfile(SPEC_PATH), "325 preregistration missing"
    spec = json.load(open(SPEC_PATH, encoding="utf-8"))
    assert spec["written_before_any_v344_episode"] is True
    assert spec["seed_scan"]["clean"] is True
    nov = json.load(open(NOV_PATH, encoding="utf-8"))
    assert nov["orthogonal"] is True and nov["n_unresolved"] == 0
    prior = []
    for pat in ("v344_cal_*", "v344_D1_*", "v344_D2_*",
                "v344_B1_*", "v344_B2_*"):
        prior += glob.glob(os.path.join(PDIR, pat))
    assert not prior, "effect-estimation results already exist: %s" % prior

    g = spec["seeds"]["GEN_teacher_library"]
    gen_seeds = list(range(g["first"], g["last"] + 1))
    assert len(gen_seeds) == g["n"] == 60

    T = load("cem51", "51_pusht_cem_teacher.py")
    G = load("geom53", "53_pusht_geom_vse.py")

    env = gym.make("gym_pusht/PushT-v0",
                   obs_type="pixels_agent_pos", render_mode="rgb_array")
    proxy = RecordingEnv(env)
    t0 = time.time()

    IMGS, ACTS, AGENTS, REW, EPIDX = [], [], [], [], []
    starts, lens = [], []
    centres = []
    rows = []
    for ei, sd in enumerate(gen_seeds):
        r = T.run(proxy, sd)          # frozen 51 CEM teacher, default params
        rows.append(dict(seed=sd, success=bool(r["success"]),
                         steps=int(r["steps"]),
                         max_coverage=float(r["max_coverage"])))
        if not r["success"]:
            print("  gen %2d/%d seed=%d MISS" % (ei + 1, len(gen_seeds), sd),
                  flush=True)
            continue
        acts = np.asarray(proxy.actions, np.float32)
        imgs = np.asarray(proxy.frames[:len(acts)], np.uint8)
        agents = np.asarray(proxy.agents[:len(acts)], np.float32)
        rew = np.asarray(proxy.rewards[:len(acts)], np.float32)
        n = len(acts)
        assert imgs.shape == (n, 96, 96, 3) and agents.shape == (n, 2)
        start = sum(lens)
        starts.append(start)
        lens.append(n)
        IMGS.append(imgs)
        ACTS.append(acts)
        AGENTS.append(agents)
        REW.append(rew)
        EPIDX.append(np.full(n, len(starts) - 1, np.int32))
        for i in range(n):
            _, c = G.geom(imgs[i], agents[i])
            centres.append(np.asarray(c, np.float64))
        print("  gen %2d/%d seed=%d OK steps=%d" %
              (ei + 1, len(gen_seeds), sd, n), flush=True)
    env.close()

    assert IMGS, "no successful teacher trajectory"
    images = np.concatenate(IMGS, 0)
    actions = np.concatenate(ACTS, 0)
    states = np.concatenate(AGENTS, 0)
    rewards = np.concatenate(REW, 0)
    ep_index = np.concatenate(EPIDX, 0)
    starts = np.asarray(starts, np.int32)
    lens = np.asarray(lens, np.int32)
    C = np.asarray(centres, np.float64)
    assert C.shape == (len(images), 2)

    with h5py.File(H5_OUT, "w") as f:
        g2 = f.create_group("data")
        g2.create_dataset("images", data=images, compression="lzf")
        g2.create_dataset("actions", data=actions)
        g2.create_dataset("states", data=states)
        g2.create_dataset("rewards", data=rewards)
        g2.create_dataset("episode_index", data=ep_index)
        g2.create_dataset("episode_start", data=starts)
        g2.create_dataset("episode_len", data=lens)
        f.attrs["source"] = ("51_pusht_cem_teacher rollouts, offline asset "
                             "generation for v3.44 TDB")
        f.attrs["privileged_state_persisted"] = "false"
    np.savez_compressed(GEOM_OUT, C=C)

    cert = dict(
        version="V344 TEACHER LIBRARY FROZEN CERTIFICATE",
        hdf5=H5_OUT,
        hdf5_sha256=sha256(H5_OUT),
        geom_npz=GEOM_OUT,
        geom_sha256=sha256(GEOM_OUT),
        n_episodes_attempted=len(gen_seeds),
        n_success_trajectories=len(lens),
        n_frames=int(len(images)),
        episode_lengths=lens.tolist(),
        generation_seeds=dict(first=gen_seeds[0], last=gen_seeds[-1],
                              n=len(gen_seeds)),
        generation_seed_use="OFFLINE ASSET CONSTRUCTION ONLY",
        generation_seeds_never_in_effect_estimate=True,
        fields=["data/images (96x96x3 uint8)",
                "data/actions (2,) float32",
                "data/states (2,) agent_pos",
                "data/rewards", "data/episode_index",
                "data/episode_start", "data/episode_len"],
        geometry_centre=dict(
            source="53_pusht_geom_vse.geom(image, agent) VISUAL estimator",
            units="pixels, same convention as v310_geom_dataset.npz S[:,:2]*512",
            privileged_truth_used=False),
        privileged_state_persisted=False,
        privileged_state_read_at_deployment=False,
        deployment_retrieval_key="(image PCA feature, agent_pos), unchanged",
        episodes_run_by_this_script=len(gen_seeds),
        episode_kind="OFFLINE_ASSET_GENERATION_NOT_EFFECT_EVALUATION",
        effect_estimation_episodes_run=0,
        preregistration_file_sha256=sha256(SPEC_PATH),
        novelty_certificate_sha256=sha256(NOV_PATH),
        teacher_rollout_rows=rows,
        elapsed_seconds=round(time.time() - t0, 1),
        frozen_at=time.strftime("%Y-%m-%dT%H:%M:%S+08:00"),
    )
    with open(CERT_OUT, "w", encoding="utf-8") as f:
        json.dump(cert, f, ensure_ascii=False, indent=2)
    print("teacher library: %d/%d successful trajectories, %d frames" %
          (len(lens), len(gen_seeds), len(images)))
    print("hdf5 sha256", cert["hdf5_sha256"])
    print("geom sha256", cert["geom_sha256"])
    print("episodes run by this script:", cert["episodes_run_by_this_script"],
          "(OFFLINE ASSET GENERATION, not effect estimation)")
    print("wrote", CERT_OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
