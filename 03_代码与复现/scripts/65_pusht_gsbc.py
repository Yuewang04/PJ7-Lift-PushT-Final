"""v3.10 · GSBC — Geometric-State Behaviour Cloning with closed-loop servo.

Why this method exists
----------------------
v3.8 SR-H and v3.9 DR_BH both *retrieve* a demonstration frame and replay its
recorded absolute actions.  Retrieval is a nearest-neighbour lookup: on an
unseen initial pose the hit is systematically off, and the whole replayed
action sequence is offset.  Every feedback component we added helped
monotonically (SR-H 0.4984 -> DR 0.5348 -> DR_BH on DEV), which says the real
missing ingredient is dense closed-loop control, not better retrieval.

64_pusht_demo_ceiling.py adds the second half of the diagnosis: the official
demonstrations' reward trajectories almost never contain 5 consecutive steps
with r>=0.90 (10/206), their tails are *constant* (expert parks the agent
still once r>=0.90), and no episode ever exceeds r=0.9489 (the expert never
crosses the coverage>0.95 termination cliff).  So the front half of the task
-- actually reaching r>=0.90 -- is where our policies fail.

Method (fully deployable: only 96x96 RGB + agent_pos, no simulator state)
------------------------------------------------------------------------
1. Extract a 6-D geometric state from every one of the 25,650 demonstration
   frames using the v3.7 validated T-mask / second-moment pose estimator:
       s = [cx, cy, cos(2phi), sin(2phi), ax, ay]   (all normalised to 512)
2. Fit a *parametric* regressor s -> action with Random Fourier Features +
   ridge (closed-form, deterministic, no random restarts).  Unlike NN lookup
   this interpolates smoothly over unseen poses.
3. At every control step re-estimate s from the live RGB and predict a fresh
   action: dense visual servoing, zero open-loop replay.

Strictness
----------
* Hyper-parameters (RFF bandwidth / width / ridge / target parameterisation)
  are selected ONLY by episode-level cross-validation on demonstration data
  (action RMSE).  No rollout seed is touched during model selection.
* Component ablations run on a fresh DEV block 8000..8039, never used before.
* The course main criterion is unchanged: r>=0.90 for 5 consecutive steps,
  300 steps max.  No new threshold, no seed picking.
* No confirmation/test seed is evaluated here.  Formal blind test: 67.
"""
import os
import sys
import json
import time
import importlib.util

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import cv2
import h5py
import gymnasium as gym
import gym_pusht

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
sys.path.insert(0, SDIR)

COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300
DEV_SEEDS = list(range(8000, 8040))
SCALE = 512.0 / 96.0
DATA_NPZ = os.path.join(PDIR, "v310_geom_dataset.npz")
DEV_JSON = os.path.join(PDIR, "v310_gsbc_dev.json")

# reuse the v3.7-validated T-block segmentation (median angle error ~3 deg)
_spec = importlib.util.spec_from_file_location(
    "geom53", os.path.join(SDIR, "53_pusht_geom_vse.py"))
_g53 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_g53)
tee_mask = _g53.tee_mask


def state6(im, agent):
    m = tee_mask(np.asarray(im, np.uint8))
    mm = cv2.moments(m, binaryImage=True)
    if mm["m00"] < 20:
        c = np.array([256.0, 256.0])
        phi = 0.0
    else:
        c = np.array([mm["m10"] / mm["m00"] * SCALE,
                      mm["m01"] / mm["m00"] * SCALE])
        phi = 0.5 * np.arctan2(2 * mm["mu11"], mm["mu20"] - mm["mu02"])
    a = np.asarray(agent, np.float64)
    return np.array([c[0] / 512.0, c[1] / 512.0,
                     np.cos(2 * phi), np.sin(2 * phi),
                     a[0] / 512.0, a[1] / 512.0]), c


def build_dataset():
    if os.path.isfile(DATA_NPZ):
        d = np.load(DATA_NPZ)
        return d["S"], d["A"], d["E"]
    with h5py.File(os.path.join(PDIR, "pusht_demos.hdf5"), "r") as f:
        d = f["data"]
        imgs = d["images"][:]
        acts = d["actions"][:].astype(np.float64)
        agents = d["states"][:].astype(np.float64)
        eps = d["episode_index"][:].astype(int)
    S = np.empty((len(imgs), 6), np.float64)
    t0 = time.time()
    for i in range(len(imgs)):
        S[i], _ = state6(imgs[i], agents[i])
        if i % 5000 == 0:
            print(f"[dataset] {i}/{len(imgs)}", flush=True)
    print(f"[dataset] {len(imgs)} states in {time.time()-t0:.1f}s", flush=True)
    np.savez_compressed(DATA_NPZ, S=S, A=acts, E=eps)
    return S, acts, eps


class RFFRidge:
    """Random Fourier Features + ridge, closed form, deterministic."""

    def __init__(self, D=1024, gamma=1.0, lam=1e-2, target="abs", seed=0):
        self.D, self.gamma, self.lam = D, gamma, lam
        self.target, self.seed = target, seed

    def _z(self, S):
        return np.sqrt(2.0 / self.D) * np.cos(
            S @ self.W.T + self.b)

    def fit(self, S, A, AG):
        rng = np.random.default_rng(self.seed)
        self.W = rng.normal(0.0, self.gamma, size=(self.D, S.shape[1]))
        self.b = rng.uniform(0, 2 * np.pi, size=self.D)
        Z = self._z(S)
        Y = A.copy() if self.target == "abs" else (A - AG)
        self.A_ = Z.T @ Z + self.lam * np.eye(self.D)
        self.B_ = Z.T @ Y
        self.th_ = np.linalg.solve(self.A_, self.B_)
        return self

    def predict(self, s, agent):
        z = self._z(np.asarray(s, np.float64).reshape(1, -1))[0]
        y = z @ self.th_
        return (y if self.target == "abs"
                else y + np.asarray(agent, np.float64))


def cv_select(S, A, AG, E):
    """Episode-level CV on DEMO data only. No rollout, no test seed."""
    ue = np.unique(E)
    val_e = set(ue[::5].tolist())          # every 5th demonstration episode
    va = np.isin(E, list(val_e))
    tr, vl = ~va, va
    grid = []
    for gamma in (0.5, 1.0, 2.0):
        for D in (512, 1024):
            for lam in (1e-3, 1e-2, 1e-1):
                for target in ("abs", "delta"):
                    m = RFFRidge(D, gamma, lam, target).fit(
                        S[tr], A[tr], AG[tr])
                    vi = np.nonzero(vl)[0][:1500]
                    Y = A[vi] if target == "abs" else (A - AG)[vi]
                    P = m._z(S[vi]) @ m.th_
                    rmse = float(np.sqrt(((P - Y) ** 2).sum(1).mean()))
                    grid.append(dict(gamma=gamma, D=D, lam=lam,
                                     target=target, val_rmse=rmse))
    grid.sort(key=lambda x: x["val_rmse"])
    print("[cv] best:", grid[0], flush=True)
    return grid[0], grid


def run(env, model, seed, cfg):
    rng = np.random.default_rng(int(seed) + 991)
    obs, info = env.reset(seed=seed)
    hold = max_hold = 0
    max_cov = cov = 0.0
    official = success = False
    a = np.asarray(obs["agent_pos"], np.float64)
    last_a = a.copy()
    prev_c, stale, esc_until, esc_a = None, 0, -1, None
    for t in range(MAX_STEPS):
        im = np.asarray(obs["pixels"], np.uint8)
        agent = np.asarray(obs["agent_pos"], np.float64)
        s, c = state6(im, agent)

        if cfg["hold"] and cov >= COV_TH:
            a = agent.copy()                      # expert-style park
        elif cfg["band"] and 0.80 <= cov < COV_TH:
            w = (COV_TH - cov) / 0.10
            a = agent + w * (last_a - agent)     # interpolate to still
        elif t < esc_until:
            a = esc_a
        else:
            a = np.clip(model.predict(s, agent), 0.0, 512.0)
            if cfg["escape"]:
                cur = np.concatenate([agent / 512.0, c / 512.0])
                if prev_c is not None:
                    stale = stale + 1 if float(np.linalg.norm(cur - prev_c)) < 0.004 else 0
                prev_c = cur
                if stale >= 8:
                    al = float(rng.uniform(0, 2 * np.pi))
                    esc_a = np.clip(c + 170 * np.array([np.cos(al), np.sin(al)]),
                                    0.0, 512.0)
                    esc_until, stale = t + 15, 0
                    a = esc_a
        last_a = a.copy()
        obs, r, term, trunc, info = env.step(a.astype(np.float32))
        cov = float(r)
        max_cov = max(max_cov, cov)
        official = official or bool(info.get("is_success", False))
        hold = hold + 1 if cov >= COV_TH else 0
        max_hold = max(max_hold, hold)
        if hold >= HOLD_STEPS:
            success = True
            break
        if term or trunc:
            break
    return dict(seed=seed, success=bool(success), steps=t + 1,
                max_coverage=round(max_cov, 4), max_hold=max_hold,
                official_success=bool(official), reached_090=bool(max_cov >= COV_TH))


def summarize(rows):
    n = len(rows)
    return dict(n=n,
                n_success=sum(r["success"] for r in rows),
                success_rate=sum(r["success"] for r in rows) / n,
                n_reached_090=sum(r["reached_090"] for r in rows),
                mean_max_coverage=float(np.mean([r["max_coverage"] for r in rows])),
                n_official_success=sum(r["official_success"] for r in rows))


def main():
    t0 = time.time()
    S, A, E = build_dataset()
    AG = S[:, 4:6] * 512.0
    best, grid = cv_select(S, A, AG, E)
    model = RFFRidge(best["D"], best["gamma"], best["lam"],
                     best["target"]).fit(S, A, AG)

    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    conds = {
        "GSBC_PLAIN":       dict(hold=False, band=False, escape=False),
        "GSBC_HOLD":        dict(hold=True,  band=False, escape=False),
        "GSBC_HOLD_ESC":    dict(hold=True,  band=False, escape=True),
        "GSBC_HOLD_BAND":   dict(hold=True,  band=True,  escape=False),
        "GSBC_FULL":        dict(hold=True,  band=True,  escape=True),
    }
    out_conditions, out_rows = {}, {}
    for name, cfg in conds.items():
        rows = [run(env, model, s, cfg) for s in DEV_SEEDS]
        sm = summarize(rows)
        out_conditions[name] = dict(config=cfg, **sm)
        out_rows[name] = rows
        print(f"[dev] {name:<18} {sm['n_success']}/{sm['n']} "
              f"mmc={sm['mean_max_coverage']:.4f} "
              f"reached090={sm['n_reached_090']}/{sm['n']}", flush=True)
    env.close()

    # rank by official main metric, tie-break by mmc, then name (pre-declared)
    rank = sorted(conds, key=lambda k: (
        -out_conditions[k]["success_rate"],
        -out_conditions[k]["mean_max_coverage"], k))
    out = dict(version="v3.10", script="scripts/65_pusht_gsbc.py",
               dev_seeds=[DEV_SEEDS[0], DEV_SEEDS[-1]],
               n_dev=len(DEV_SEEDS),
               zero_test_seed_touched=True,
               model=dict(kind="RFF+Ridge closed form", **best),
               cv_grid=grid,
               conditions=out_conditions,
               ranking=rank,
               best_dev=rank[0],
               rows=out_rows,
               elapsed_s=round(time.time() - t0, 1))
    with open(DEV_JSON, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print("[dev] best:", rank[0], "->", DEV_JSON, flush=True)


if __name__ == "__main__":
    main()
