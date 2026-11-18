"""69 · ELDR — Episode-Locked Demonstration Replay (DEV).

Why: 64_pusht_demo_ceiling.py showed the expert demonstrations end with
CONSTANT reward tails (e.g. six consecutive 0.9051 steps): the expert pushes
the T into the legal band and then simply parks the agent.  A complete
demonstration action sequence therefore already contains exactly the behaviour
the course main criterion asks for.

v3.8 SR-H re-retrieves every H=40 steps, which can jump to a DIFFERENT
demonstration episode mid-trajectory and destroys that coherent tail.  ELDR
retrieves ONCE at t=0 among the 206 demonstration *first frames* only, locks
one whole episode, and replays its entire action sequence verbatim.

Optional OCVC correction (same object-relative term as 68):
    a_t = a_demo[start+t] + w * (c_live - c_demo[start+t])

Fully deployable: RGB + agent_pos + scalar reward, no simulator truth.
w=0 is a clean single-variable control.  All comparisons against SR_H40 /
DR_BH reuse the SAME DEV block 8000..8039 results from 68, no re-run.

DEV only (8000..8039).  No test/confirmation seed is evaluated here.
"""
import os
import sys
import json
import time
import importlib.util

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import gymnasium as gym
import gym_pusht
from scipy.spatial import cKDTree

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
sys.path.insert(0, SDIR)

COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300
DEV_SEEDS = list(range(8000, 8040))
BAND_LO, BAND_HI = 0.80, 0.90
DEV_JSON = os.path.join(PDIR, "v310_eldr_dev.json")


def load_mod(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SDIR, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


srh = load_mod("srh58", "58_pusht_srh.py")
g53 = load_mod("geom53", "53_pusht_geom_vse.py")


def build():
    B = srh.build()                       # verbatim v3.8 retrieval features
    with __import__("h5py").File(
            os.path.join(PDIR, "pusht_demos.hdf5"), "r") as f:
        starts = f["data/episode_start"][:].astype(int)
        lens = f["data/episode_len"][:].astype(int)
    S = np.load(os.path.join(PDIR, "v310_geom_dataset.npz"))["S"]
    demo_c = S[:, :2] * 512.0
    tree_ep = cKDTree(B["AP"][starts])   # 206 first-frame keys only
    return dict(B=B, starts=starts, lens=lens,
                demo_c=demo_c, tree_ep=tree_ep)


def qvec(B, im, agent):
    z = (srh.feat(im) - B["mu"]) @ B["proj"]
    return np.concatenate([z, np.asarray(agent, np.float64) / 512.0 * 0.35])


def run(env, D, seed, cfg):
    B, starts, lens, demo_c, tree_ep = (
        D["B"], D["starts"], D["lens"], D["demo_c"], D["tree_ep"])
    w = float(cfg.get("ocvc_w", 0.0))
    use_bh = bool(cfg.get("band_hold", False))

    obs, info = env.reset(seed=seed)
    q = qvec(B, np.asarray(obs["pixels"], np.uint8),
             np.asarray(obs["agent_pos"], np.float64))
    _, ei = tree_ep.query(q, k=1)
    ei = int(ei)
    start, L = int(starts[ei]), int(lens[ei])
    seq = B["acts"][start:start + L]

    cursor = 0
    hold = max_hold = 0
    max_cov = cov = 0.0
    official = success = False
    terminated = False
    lock_left = 0
    last_a = np.asarray(obs["agent_pos"], np.float64)
    corr_norm = []
    for t in range(MAX_STEPS):
        if lock_left > 0:
            a = last_a
            lock_left -= 1
        elif cursor >= len(seq):
            a = last_a                    # expert tail: park still
        else:
            a = np.asarray(seq[cursor], np.float64)
            j = min(start + cursor, len(demo_c) - 1)
            cursor += 1
            if w > 0.0:
                c_live = g53.geom(np.asarray(obs["pixels"], np.uint8),
                                  np.asarray(obs["agent_pos"], np.float64))[1]
                corr = w * (c_live - demo_c[j])
                a = a + corr
                corr_norm.append(float(np.linalg.norm(corr)))
            if use_bh and BAND_LO <= cov < BAND_HI:
                alpha = float(np.clip((BAND_HI - cov) / (BAND_HI - BAND_LO),
                                     0.25, 1.0))
                a = last_a * (1.0 - alpha) + a * alpha
        a = np.clip(np.asarray(a, np.float64), 0.0, 512.0)
        last_a = a.copy()
        obs, r, term, trunc, info = env.step(a.astype(np.float32))
        cov = float(r)
        max_cov = max(max_cov, cov)
        official = official or bool(info.get("is_success", False))
        hold = hold + 1 if cov >= COV_TH else 0
        max_hold = max(max_hold, hold)
        if use_bh and cov >= BAND_HI and lock_left == 0 and hold < HOLD_STEPS:
            lock_left = HOLD_STEPS
        if hold >= HOLD_STEPS:
            success = True
            break
        if term or trunc:
            terminated = True
            break
    return dict(seed=int(seed), success=bool(success), steps=t + 1,
                max_coverage=round(max_cov, 4), max_hold=int(max_hold),
                official_success=bool(official),
                locked_episode=ei, locked_len=int(L),
                mean_correction=round(float(np.mean(corr_norm)), 2)
                if corr_norm else 0.0,
                terminated=bool(terminated),
                reached_090=bool(max_cov >= COV_TH))


def summarize(rows):
    n = len(rows)
    return dict(n=n, n_success=sum(r["success"] for r in rows),
                success_rate=sum(r["success"] for r in rows) / n,
                n_reached_090=sum(r["reached_090"] for r in rows),
                mean_max_coverage=float(np.mean(
                    [r["max_coverage"] for r in rows])))


def main():
    t0 = time.time()
    D = build()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    modes = {
        "ELDR_W0":      dict(ocvc_w=0.0, band_hold=False),
        "ELDR_W05":     dict(ocvc_w=0.5, band_hold=False),
        "ELDR_W10":     dict(ocvc_w=1.0, band_hold=False),
        "ELDR_W0_BH":   dict(ocvc_w=0.0, band_hold=True),
        "ELDR_W05_BH":  dict(ocvc_w=0.5, band_hold=True),
        "ELDR_W10_BH":  dict(ocvc_w=1.0, band_hold=True),
    }
    conditions, rows_all = {}, {}
    for name, cfg in modes.items():
        rows = [run(env, D, s, cfg) for s in DEV_SEEDS]
        sm = summarize(rows)
        conditions[name] = dict(config=cfg, **sm)
        rows_all[name] = rows
        print(f"[dev] {name:<14} {sm['n_success']:2d}/{sm['n']} "
              f"mmc={sm['mean_max_coverage']:.4f} "
              f"reached090={sm['n_reached_090']:2d}", flush=True)
    env.close()

    # prior-generation controls on the SAME dev block, read verbatim from 68
    prior = J("v310_ocvc_dev.json")
    prior_ctl = {k: dict(n_success=prior["conditions"][k]["n_success"],
                         n=prior["conditions"][k]["n"],
                         success_rate=prior["conditions"][k]["success_rate"],
                         mean_max_coverage=prior["conditions"][k][
                             "mean_max_coverage"])
                 for k in ("SR_H40_FIXED", "DR_BH")
                 if k in prior["conditions"]}
    rank = sorted(modes, key=lambda k: (
        -conditions[k]["success_rate"],
        -conditions[k]["mean_max_coverage"], k))
    out = dict(
        version="v3.10", script="scripts/69_pusht_eldr.py",
        method="ELDR (episode-locked full demonstration replay) + OCVC",
        kind="DEV-only on never-used seeds 8000..8039; NOT a test evaluation",
        motivation="expert demo tails are constant once r>=0.90; locking one "
                   "whole episode preserves that coherent tail, whereas SR-H "
                   "re-retrieves every 40 steps and may jump episodes",
        deployable=True,
        reads="96x96 RGB + agent_pos + scalar reward; no simulator truth",
        dev_seeds=[DEV_SEEDS[0], DEV_SEEDS[-1]], n_dev=len(DEV_SEEDS),
        prior_controls_same_dev_block=prior_ctl,
        conditions=conditions, ranking=rank, best_dev=rank[0],
        rows=rows_all, elapsed_s=round(time.time() - t0, 1))
    with open(DEV_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("[dev] best:", rank[0], "->", DEV_JSON, flush=True)


if __name__ == "__main__":
    main()
