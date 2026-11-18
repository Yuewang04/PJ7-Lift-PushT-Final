"""68 · OCVC-SR — Object-Centric Visual Correction on Sequence Replay (DEV).

Mechanism, derived verbatim from the v3.8 falsifiable diagnosis
--------------------------------------------------------------
v3.8 report: "SR-H replays ABSOLUTE agent target points; once the retrieved
frame's initial pose differs from the real initial pose, the whole 40-step
action chunk is systematically offset."  v3.9 tested DAR (relativise the
replayed action to the *agent*) and FALSIFIED it.  Relativising to the
*object* (the T block centroid) has never been tested.

OCVC corrects each replayed action by the live visual pose offset:

    a_t = a_demo[idx0+t] + w * (c_live - c_demo[idx0+t])

where c_live is the T centroid estimated from the current 96x96 RGB by the
v3.7-validated T-mask / second-moment estimator, and c_demo is the centroid
of the corresponding demonstration frame (pre-computed offline for all
25,650 frames in v310_geom_dataset.npz by 65_pusht_gsbc.py).

Fully deployable: RGB + agent_pos + scalar reward only.  No simulator truth.
w=0 reduces EXACTLY to the v3.9 runner, so it is a clean single-variable
control.  Combined with the v3.9 DR (drift re-retrieval) and BH (band hold)
components in a factorial ablation, all inside ONE runner.

Strictness
----------
* DEV seeds 8000..8039, never used before; NO test/confirmation seed here.
* Retrieval index, drift threshold, band thresholds all reused verbatim.
* Main criterion unchanged: r>=0.90 for 5 consecutive steps / 300 steps.
* w is a single scalar calibrated on DEV only and then frozen by 66.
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

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
sys.path.insert(0, SDIR)

COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300
DEV_SEEDS = list(range(8000, 8040))
H_BASE, MIN_CHUNK = 40, 4
BAND_LO, BAND_HI = 0.80, 0.90
DEV_JSON = os.path.join(PDIR, "v310_ocvc_dev.json")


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
dar = load_mod("dar60", "60_pusht_dar_cg.py")
g53 = load_mod("geom53", "53_pusht_geom_vse.py")


def load_demo_centroids():
    p = os.path.join(PDIR, "v310_geom_dataset.npz")
    assert os.path.isfile(p), "run 65_pusht_gsbc.py first (builds the npz)"
    S = np.load(p)["S"]
    return S[:, :2] * 512.0          # (25650, 2) T centroid, 512-space


DEMO_C = None


def build_full():
    global DEMO_C
    DEMO_C = load_demo_centroids()
    return dar.build_full()


def run(env, B, seed, cfg, cal):
    w = float(cfg.get("ocvc_w", 0.0))
    use_dr = bool(cfg.get("drift", False))
    use_bh = bool(cfg.get("band_hold", False))
    H = int(cfg.get("H", H_BASE))
    drift_thr = cal["drift_q75"]

    obs, info = env.reset(seed=seed)
    seq, cursor, idx0 = None, 0, -1
    n_retr, hs, drifts = 0, [], []
    hold = max_hold = 0
    max_cov = cov = 0.0
    official = success = False
    terminated = False
    lock_left = 0
    last_a = None
    band_hits = decel_steps = 0
    corr_norm = []

    for t in range(MAX_STEPS):
        if lock_left > 0:
            a = last_a
            lock_left -= 1
            replay_a = a
        else:
            if seq is None or cursor >= len(seq):
                im0 = np.asarray(obs["pixels"], np.uint8)
                agent0 = np.asarray(obs["agent_pos"], np.float64)
                idx, idxs, ds = srh.retrieve(B, im0, agent0, k=1)
                seq = srh.chunk_at(B, idx, H, 1, idxs, ds)
                idx0, cursor, n_retr = int(idx), 0, n_retr + 1
                hs.append(int(len(seq)))
            replay_a = np.asarray(seq[cursor], np.float64)
            j = min(idx0 + cursor, len(DEMO_C) - 1)
            cursor += 1
            a = replay_a
            if w > 0.0:
                im = np.asarray(obs["pixels"], np.uint8)
                agent = np.asarray(obs["agent_pos"], np.float64)
                c_live = g53.geom(im, agent)[1]
                corr = w * (c_live - DEMO_C[j])
                a = replay_a + corr
                corr_norm.append(float(np.linalg.norm(corr)))
            if use_bh and last_a is not None and BAND_LO <= cov < BAND_HI:
                alpha = float(np.clip((BAND_HI - cov) / (BAND_HI - BAND_LO),
                                     0.25, 1.0))
                a = last_a * (1.0 - alpha) + np.asarray(a) * alpha
                decel_steps += 1

        a = np.clip(np.asarray(a, np.float64), 0.0, 512.0)
        last_a = a.copy()
        obs, r, term, trunc, info = env.step(a.astype(np.float32))
        cov = float(r)
        max_cov = max(max_cov, cov)
        official = official or bool(info.get("is_success", False))
        hold = hold + 1 if cov >= COV_TH else 0
        max_hold = max(max_hold, hold)
        if cov >= BAND_HI:
            band_hits += 1
        if use_bh and cov >= BAND_HI and lock_left == 0 and hold < HOLD_STEPS:
            lock_left = HOLD_STEPS

        if lock_left == 0 and use_dr:
            im = np.asarray(obs["pixels"], np.uint8)
            agent = np.asarray(obs["agent_pos"], np.float64)
            jj = min(idx0 + cursor, len(B["AP"]) - 1)
            dr = float(np.linalg.norm(dar.qvec(B, im, agent) - B["AP"][jj]))
            drifts.append(dr)
            if cursor >= MIN_CHUNK and dr > drift_thr:
                seq = None
        if lock_left == 0 and idx0 + cursor >= int(B["ep_end"][idx0]):
            seq = None

        if hold >= HOLD_STEPS:
            success = True
            break
        if term or trunc:
            terminated = True
            break

    return dict(seed=int(seed), success=bool(success), steps=t + 1,
                max_coverage=round(max_cov, 4), final_coverage=round(cov, 4),
                max_hold=int(max_hold), official_success=bool(official),
                n_retrievals=n_retr,
                mean_H=round(float(np.mean(hs)), 2) if hs else 0.0,
                mean_drift=round(float(np.mean(drifts)), 4) if drifts else 0.0,
                mean_correction=round(float(np.mean(corr_norm)), 2)
                if corr_norm else 0.0,
                n_band_hits=int(band_hits), n_decel_steps=int(decel_steps),
                terminated=bool(terminated),
                reached_090=bool(max_cov >= COV_TH))


def summarize(rows):
    n = len(rows)
    return dict(n=n, n_success=sum(r["success"] for r in rows),
                success_rate=sum(r["success"] for r in rows) / n,
                n_reached_090=sum(r["reached_090"] for r in rows),
                mean_max_coverage=float(np.mean(
                    [r["max_coverage"] for r in rows])),
                mean_correction=float(np.mean(
                    [r["mean_correction"] for r in rows])))


def main():
    t0 = time.time()
    dev = J("dar_cg_dev.json")
    cal = dev["calibration"]
    B = build_full()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")

    modes = {
        "SR_H40_FIXED":  dict(ocvc_w=0.0, drift=False, band_hold=False),
        "DR_BH":         dict(ocvc_w=0.0, drift=True,  band_hold=True),
        "OCVC_05":       dict(ocvc_w=0.5, drift=False, band_hold=False),
        "OCVC_10":       dict(ocvc_w=1.0, drift=False, band_hold=False),
        "OCVC_05_DRBH":  dict(ocvc_w=0.5, drift=True,  band_hold=True),
        "OCVC_10_DRBH":  dict(ocvc_w=1.0, drift=True,  band_hold=True),
        "OCVC_15_DRBH":  dict(ocvc_w=1.5, drift=True,  band_hold=True),
    }
    conditions, rows_all = {}, {}
    for name, cfg in modes.items():
        rows = [run(env, B, s, cfg, cal) for s in DEV_SEEDS]
        sm = summarize(rows)
        conditions[name] = dict(config=cfg, **sm)
        rows_all[name] = rows
        print(f"[dev] {name:<16} {sm['n_success']:2d}/{sm['n']} "
              f"mmc={sm['mean_max_coverage']:.4f} "
              f"reached090={sm['n_reached_090']:2d} "
              f"corr={sm['mean_correction']:.1f}", flush=True)
    env.close()

    rank = sorted(modes, key=lambda k: (
        -conditions[k]["success_rate"],
        -conditions[k]["mean_max_coverage"], k))
    out = dict(
        version="v3.10", script="scripts/68_pusht_ocvc.py",
        method="OCVC-SR (object-centric visual correction on SR-H)",
        kind="DEV-only on never-used seeds 8000..8039; NOT a test evaluation",
        motivation="v3.8 diagnosed absolute-action replay offset; v3.9 DAR "
                   "(relative to agent) was falsified; object-relative "
                   "correction has never been tested",
        deployable=True,
        reads="96x96 RGB + agent_pos + scalar reward; no simulator truth",
        dev_seeds=[DEV_SEEDS[0], DEV_SEEDS[-1]], n_dev=len(DEV_SEEDS),
        reused_calibration=cal,
        baseline_index="58_pusht_srh.py::build() reused verbatim",
        demo_centroids="06_pusht/v310_geom_dataset.npz (built by 65)",
        conditions=conditions, ranking=rank, best_dev=rank[0],
        rows=rows_all, elapsed_s=round(time.time() - t0, 1))
    with open(DEV_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("[dev] best:", rank[0], "->", DEV_JSON, flush=True)


if __name__ == "__main__":
    main()
