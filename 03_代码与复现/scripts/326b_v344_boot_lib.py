#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""326b - v3.44 TDB rev1: SELF-BOOTSTRAP demonstration library (OFFLINE).

Runs the FROZEN 110_pusht_lbx.py DEPLOYABLE VISION policy on the pre-declared
generation-seed pool (89600..89659) through a recording env proxy, keeping
only successful trajectories.  Persists deployable observables ONLY:

    data/images 96x96x3 uint8, data/actions (2,), data/states (agent_pos),
    data/rewards, episode_index, episode_start, episode_len

NO privileged state is read anywhere (unlike the rev0 CEM teacher).  The
library is a frozen offline asset, structurally identical to the official
pusht_demos.hdf5, and is read at deployment ONLY through the unchanged
(image PCA feature, agent_pos) retrieval key.

HONESTY: the 60 episodes here are OFFLINE ASSET-GENERATION episodes, NOT
effect-estimation episodes.  They never enter CAL / DEV / blind.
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

H5_OUT = os.path.join(PDIR, "v344_boot_demos.hdf5")
GEOM_OUT = os.path.join(PDIR, "v344_boot_geom.npz")
CERT_OUT = os.path.join(PDIR, "v344_boot_library_certificate.json")
SPEC_PATH = os.path.join(PDIR, "v344_tdb_preregistration.json")
INCIDENT = os.path.join(PDIR, "v344_asset_generation_incident.json")
NOV_PATH = os.path.join(PDIR, "v344_tdb_novelty_certificate.json")


def load(name, filename):
    sp = importlib.util.spec_from_file_location(
        name, os.path.join(SDIR, filename))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


class RecordingEnv:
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
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def main():
    spec = json.load(open(SPEC_PATH, encoding="utf-8"))
    assert spec.get("revision") == 1, "rev1 preregistration not in place"
    assert spec["written_before_any_effect_estimation_episode"] is True
    assert spec["seed_scan"]["clean"] is True
    assert os.path.isfile(INCIDENT), "incident disclosure missing"
    nov = json.load(open(NOV_PATH, encoding="utf-8"))
    assert nov["orthogonal"] is True and nov["n_unresolved"] == 0
    prior = []
    for pat in ("v344_cal_*", "v344_D1_*", "v344_D2_*",
                "v344_B1_*", "v344_B2_*"):
        prior += glob.glob(os.path.join(PDIR, pat))
    assert not prior, "effect-estimation results already exist: %s" % prior

    g = spec["seeds"]["GEN_bootstrap_library"]
    gen = list(range(g["first"], g["last"] + 1))
    assert len(gen) == g["n"] == 60

    LBX = load("lbx110", "110_pusht_lbx.py")
    G = load("geom53", "53_pusht_geom_vse.py")
    B, DEMO_C = LBX.build()            # FROZEN official library, unchanged

    env = gym.make("gym_pusht/PushT-v0",
                   obs_type="pixels_agent_pos", render_mode="rgb_array")
    sim = gym.make("gym_pusht/PushT-v0", obs_type="state",
                   render_mode="rgb_array")
    sim.reset(seed=0)
    proxy = RecordingEnv(env)
    t0 = time.time()

    IMGS, ACTS, AGENTS, REW, EPIDX = [], [], [], [], []
    starts, lens, centres, rows = [], [], [], []
    for ei, sd in enumerate(gen):
        row = LBX.run(proxy, sim, B, DEMO_C, sd)
        rows.append(dict(seed=sd, success=bool(row["success"]),
                         steps=int(row["steps"]),
                         max_coverage=float(row["max_coverage"])))
        if not row["success"]:
            print("  boot %2d/%d seed=%d MISS" % (ei + 1, len(gen), sd),
                  flush=True)
            continue
        acts = np.asarray(proxy.actions, np.float32)
        imgs = np.asarray(proxy.frames[:len(acts)], np.uint8)
        agents = np.asarray(proxy.agents[:len(acts)], np.float32)
        rew = np.asarray(proxy.rewards[:len(acts)], np.float32)
        n = len(acts)
        assert imgs.shape == (n, 96, 96, 3) and agents.shape == (n, 2)
        starts.append(sum(lens))
        lens.append(n)
        IMGS.append(imgs)
        ACTS.append(acts)
        AGENTS.append(agents)
        REW.append(rew)
        EPIDX.append(np.full(n, len(lens) - 1, np.int32))
        for i in range(n):
            _, c = G.geom(imgs[i], agents[i])
            centres.append(np.asarray(c, np.float64))
        print("  boot %2d/%d seed=%d OK steps=%d" %
              (ei + 1, len(gen), sd, n), flush=True)
    env.close()
    sim.close()

    assert IMGS, "no successful bootstrap trajectory"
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
        f.attrs["source"] = ("frozen 110 LBX deployable-vision "
                             "self-bootstrap, offline asset for v3.44 TDB")
        f.attrs["privileged_state_used"] = "false"
    np.savez_compressed(GEOM_OUT, C=C)

    cert = dict(
        version="V344 BOOTSTRAP LIBRARY FROZEN CERTIFICATE (rev1)",
        generator="scripts/110_pusht_lbx.py (FROZEN, deployable vision)",
        generator_privileged_state_used=False,
        generator_uses_teacher=False,
        hdf5=H5_OUT,
        hdf5_sha256=sha256(H5_OUT),
        geom_npz=GEOM_OUT,
        geom_sha256=sha256(GEOM_OUT),
        n_episodes_attempted=len(gen),
        n_success_trajectories=len(lens),
        n_frames=int(len(images)),
        official_library_frames=25650,
        fraction_of_official=round(len(images) / 25650.0, 4),
        episode_lengths=lens.tolist(),
        generation_seeds=dict(first=gen[0], last=gen[-1], n=len(gen)),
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
        episodes_run_by_this_script=len(gen),
        episode_kind="OFFLINE_ASSET_GENERATION_NOT_EFFECT_EVALUATION",
        effect_estimation_episodes_run=0,
        preregistration_file_sha256=sha256(SPEC_PATH),
        asset_incident_file_sha256=sha256(INCIDENT),
        novelty_certificate_sha256=sha256(NOV_PATH),
        rollout_rows=rows,
        elapsed_seconds=round(time.time() - t0, 1),
        frozen_at=time.strftime("%Y-%m-%dT%H:%M:%S+08:00"),
    )
    with open(CERT_OUT, "w", encoding="utf-8") as f:
        json.dump(cert, f, ensure_ascii=False, indent=2)
    print("bootstrap library: %d/%d successful, %d frames (%.1f%% of official)" %
          (len(lens), len(gen), len(images),
           100.0 * len(images) / 25650.0))
    print("hdf5 sha256", cert["hdf5_sha256"])
    print("geom sha256", cert["geom_sha256"])
    print("episodes run by this script:", cert["episodes_run_by_this_script"],
          "(OFFLINE ASSET GENERATION, not effect estimation)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
