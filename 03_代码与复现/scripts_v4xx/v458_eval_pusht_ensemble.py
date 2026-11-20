"""v458: cross-checkpoint action ensemble of v448 (temporal single-camera) and v455 (dual-camera).

Two complementary positive mechanisms: v448 fixed stubborn seed 10017, v455 fixed
occluded seed 10005. No retraining -- only inference-time blending of normalized
action chunks. Both checkpoints share identical state/action normalization.
"""
import argparse
import hashlib
import json
import os
import sys
import time
from collections import deque
from multiprocessing import Pool

os.environ.setdefault("MUJOCO_GL", "egl")
for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[_k] = "1"

import numpy as np  # noqa: E402
import torch  # noqa: E402

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "single_env_rebuild"))
from common import get_image, MAX_STEPS  # noqa: E402
from act_model import ACT  # noqa: E402
from common_single import (set_seed, get_state, PUSHT_HOLD_STEPS,  # noqa: E402
                           ROBOT, CONTROL_FREQ, HORIZON)
from pusht_single_env import PushTSingleEnv  # noqa: E402

CAMS = ["agentview", "robot0_eye_in_hand"]
_WORKER = {}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def make_env():
    return PushTSingleEnv(
        robots=[ROBOT], gripper_types="default", controller_configs=None,
        has_renderer=False, has_offscreen_renderer=True, use_camera_obs=True,
        use_object_obs=True, camera_names=CAMS,
        camera_heights=84, camera_widths=84,
        control_freq=CONTROL_FREQ, horizon=HORIZON, ignore_done=True, reward_shaping=False,
    )


def load_model(ckpt, device):
    ck = torch.load(ckpt, map_location=device, weights_only=False)
    cfg = ck["config"]
    m = ACT(cfg["state_dim"], cfg["act_dim"], chunk_len=cfg["chunk_len"],
            img_channels=int(cfg.get("img_channels", 6))).to(device)
    m.load_state_dict(ck["model"])
    m.eval()
    norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}
    return m, norm, cfg


def _init(ck448, ck455, device, replan, alpha):
    torch.set_num_threads(1)
    dev = torch.device(device if torch.cuda.is_available() else "cpu")
    m448, n448, cfg448 = load_model(ck448, dev)
    m455, n455, cfg455 = load_model(ck455, dev)
    # frozen precondition: identical normalization (asserted once per worker)
    for k in ("state_mean", "state_std", "act_mean", "act_std"):
        assert np.max(np.abs(n448[k] - n455[k])) == 0.0, "norm mismatch: " + k
    _WORKER.update(model448=m448, model455=m455, norm=n448,
                   hist=int(cfg448.get("history", 1)),
                   device=dev, env=make_env(), replan=replan, alpha=float(alpha))


def rollout(seed):
    w = _WORKER
    m448, m455, norm = w["model448"], w["model455"], w["norm"]
    dev, env, replan, alpha, hist = w["device"], w["env"], w["replan"], w["alpha"], w["hist"]
    set_seed(env, seed)
    obs = env.reset()
    buf = deque(maxlen=hist)
    p448 = p455 = None
    hold, max_cov, final_ok, steps = 0, 0.0, False, 0
    for t in range(MAX_STEPS):
        st = get_state(obs)
        av = get_image(obs)
        buf.append(av)
        if t % replan == 0:
            sn = (st - norm["state_mean"]) / norm["state_std"]
            frames = list(buf)
            while len(frames) < hist:
                frames.insert(0, frames[0])
            im448 = np.concatenate(frames, axis=2)          # (84,84,6) uint8
            wr = np.asarray(obs["robot0_eye_in_hand_image"], dtype=np.float32) / 255.0
            avn = np.asarray(av, dtype=np.float32) / 255.0
            im455 = np.ascontiguousarray(np.concatenate([avn, wr], axis=2).transpose(2, 0, 1))
            with torch.no_grad():
                p448 = m448.predict(im448, sn, dev)          # normalized chunk
                sv = torch.from_numpy(np.asarray(sn, dtype=np.float32)).unsqueeze(0).to(dev)
                xi = torch.from_numpy(im455).float().unsqueeze(0).to(dev)
                p455 = m455(xi, sv, training=False)[0][0].cpu().numpy()
        pn = alpha * p448[t % replan] + (1.0 - alpha) * p455[t % replan]
        a = pn * norm["act_std"] + norm["act_mean"]
        a = np.asarray(a, dtype=np.float32).copy()
        a[:6] = np.clip(a[:6], -1.0, 1.0)
        a[6] = np.clip(a[6], -1.0, 1.0)
        obs, _, _, _ = env.step(a)
        steps = t + 1
        cov, dist, ang = env.coverage()
        max_cov = max(max_cov, cov)
        ok = bool(cov >= 0.85 and dist <= 0.025 and ang <= 0.25)
        hold = hold + 1 if ok else 0
        if hold >= PUSHT_HOLD_STEPS:
            final_ok = True
            break
    cov, dist, ang = env.coverage()
    return dict(seed=seed, success=final_ok, steps=steps,
                max_cov=round(float(max_cov), 4),
                final_cov=round(float(cov), 4),
                final_dist=round(float(dist), 4),
                final_ang=round(float(ang), 4), hold=hold, replan=replan)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt448", required=True)
    ap.add_argument("--ckpt455", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--alpha", type=float, required=True)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--replan", type=int, default=1)
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    assert 0.0 <= args.alpha <= 1.0 and args.replan >= 1
    seeds = [int(x) for x in args.seeds.split(",") if x.strip()]
    assert seeds

    t0 = time.time()
    with Pool(args.workers, initializer=_init,
              initargs=(args.ckpt448, args.ckpt455, args.device, args.replan, args.alpha)) as pool:
        rows = pool.map(rollout, seeds)
    n_ok = sum(r["success"] for r in rows)
    out = dict(
        protocol=dict(env="robosuite/MuJoCo PushTSingleEnv cross-checkpoint ensemble",
                      success=dict(cov=0.85, dist=0.025, ang=0.25, hold=PUSHT_HOLD_STEPS),
                      max_steps=MAX_STEPS, replan=args.replan, alpha=args.alpha,
                      blend="normalized action chunk: alpha*v448 + (1-alpha)*v455",
                      norm_identical=True),
        ckpt448=args.ckpt448, ckpt455=args.ckpt455,
        ckpt448_sha=sha256_file(args.ckpt448), ckpt455_sha=sha256_file(args.ckpt455),
        seeds=seeds, n_ok=n_ok, n_total=len(seeds),
        mean_max_cov=round(float(np.mean([r["max_cov"] for r in rows])), 5),
        elapsed_sec=round(time.time() - t0, 2), rows=rows)
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("EVAL_DONE n_ok=%d/%d alpha=%.2f replan=%d out=%s" % (
        n_ok, len(rows), args.alpha, args.replan, args.out), flush=True)


if __name__ == "__main__":
    main()
