"""78 · Build the DEV routing dataset (v3.12). Zero confirmation episodes.

holdout-5 (77) produced a decisive, POST-HOC observation: the success sets
of OCVC_10_DRBH (13/20) and DCF_VV (5/20) barely overlap -- their union is
17/20, and both are deployable.  The bottleneck is therefore not the policy
class but the absence of an INITIAL-STATE-CONDITIONED selector.

This script builds the training data on the ALREADY-DECLARED DEV block
15000..15039 only:
  * DCF_VV per-seed results are read verbatim from v311_dev_DCF_VV.json;
  * OCVC_10_DRBH is run once on the same DEV block (never on any test seed);
  * an 8-D initial-state descriptor is extracted from the RESET frame only
    (96x96 RGB + agent_pos), with no privileged simulator state.

No model is fitted here: 79 does the leave-one-out selection of k and freezes
the router BEFORE any holdout-6 episode.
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
DEV_SEEDS = list(range(15000, 15040))


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SDIR, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


ocvc = load("m68", "68_pusht_ocvc.py")
g53 = load("g53", "53_pusht_geom_vse.py")


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def initial_features(env, seed):
    """8-D descriptor from the RESET frame only. No privileged state."""
    obs, _ = env.reset(seed=int(seed))
    im = np.asarray(obs["pixels"], np.uint8)
    agent = np.asarray(obs["agent_pos"], np.float64)
    key, c = g53.geom(im, agent)
    c2, s2 = float(key[2]) / 0.35, float(key[3]) / 0.35
    phi = 0.5 * np.arctan2(s2, c2)
    d_goal = float(np.linalg.norm(np.array([256.0, 256.0]) - c)) / 512.0
    d_ang = abs(float(wrap(phi - np.pi / 4))) / np.pi
    return [round(float(c[0] / 512.0), 6), round(float(c[1] / 512.0), 6),
            round(c2, 6), round(s2, 6),
            round(float(agent[0] / 512.0), 6),
            round(float(agent[1] / 512.0), 6),
            round(d_goal, 6), round(d_ang, 6)]


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def main():
    t0 = time.time()
    cal = J("v310_holdout4_preregistration.json")["prior_calibration"]
    cfg = J("v310_ocvc_dev.json")["conditions"]["OCVC_10_DRBH"]["config"]
    dv = J("v311_dev_DCF_VV.json")
    dvv_by_seed = {int(r["seed"]): bool(r["success"]) for r in dv["rows"]}
    assert sorted(dvv_by_seed) == DEV_SEEDS, "DCF-VV DEV block mismatch"

    B = ocvc.build_full()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    feats, ocvc_rows, ocvc_ok = [], [], []
    for s in DEV_SEEDS:
        feats.append(initial_features(env, s))
        r = ocvc.run(env, B, s, cfg, cal)
        r["method"] = "OCVC_10_DRBH"
        ocvc_rows.append(r)
        ocvc_ok.append(bool(r["success"]))
        print(f"[dev-router] seed={s} OCVC={'OK ' if r['success'] else '-- '} "
              f"maxr={r['max_coverage']:.3f} "
              f"DCF_VV={'OK' if dvv_by_seed[s] else '--'}", flush=True)
    env.close()
    n_ocvc = sum(ocvc_ok)
    n_dcf = sum(dvv_by_seed.values())
    union = sum(1 for a, b in zip(ocvc_ok, [dvv_by_seed[s] for s in DEV_SEEDS])
                if a or b)
    out = dict(
        version="v3.12", script="scripts/78_pusht_router_dev.py",
        kind="DEV-only training-data construction; ZERO confirmation episodes",
        dev_seeds=[DEV_SEEDS[0], DEV_SEEDS[-1]], n=len(DEV_SEEDS),
        feature_definition=("8-D reset-frame descriptor: T centroid (2), "
                            "cos/sin of twice the principal axis (2), "
                            "agent_pos (2), normalised centroid-to-goal "
                            "distance (1), normalised principal-axis error (1). "
                            "RGB + agent_pos only; no privileged state."),
        conditions=dict(
            OCVC_10_DRBH=dict(config=cfg, calibration=cal,
                              n_success=n_ocvc,
                              success_rate=n_ocvc / len(DEV_SEEDS),
                              rows=ocvc_rows),
            DCF_VV=dict(source="06_pusht/v311_dev_DCF_VV.json",
                        n_success=n_dcf,
                        success_rate=n_dcf / len(DEV_SEEDS),
                        labels=[int(dvv_by_seed[s]) for s in DEV_SEEDS])),
        labels=dict(
            OCVC_10_DRBH=[int(x) for x in ocvc_ok],
            DCF_VV=[int(dvv_by_seed[s]) for s in DEV_SEEDS]),
        features=feats,
        post_hoc_dev_oracle_union=union,
        honesty="The DEV union is EXPLORATORY background evidence only. "
                "The router is frozen by 79 and judged by ONE blind run on "
                "a new seed block (holdout-6).",
        elapsed_s=round(time.time() - t0, 1))
    p = os.path.join(PDIR, "v312_router_dev.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"[dev-router] OCVC {n_ocvc}/{len(DEV_SEEDS)}  "
          f"DCF_VV {n_dcf}/{len(DEV_SEEDS)}  union {union}/{len(DEV_SEEDS)}"
          f"  -> {p}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
