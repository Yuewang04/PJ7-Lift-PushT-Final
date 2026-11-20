"""Mechanism check for v478: does closed-loop demo training reduce post-entry
action magnitude vs v448? Uses out-of-band DEV seeds only (never TEST).

Reports for each ckpt: mean ||a[:6]|| while cov>=0.85 (near-goal) vs cov<0.85,
and n_ok. If v478 shows near-goal norm drop (1.38 -> ~1.2) without losing n_ok,
the data-layer fix mechanism is confirmed before spending the frozen DEV band.
"""
import os
import sys
import json
import argparse
from collections import deque

os.environ.setdefault("MUJOCO_GL", "egl")
for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[k] = "1"

import numpy as np
import torch

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "single_env_rebuild"))
from common import MAX_STEPS
from act_model import ACT
from common_single import set_seed, get_state, PUSHT_HOLD_STEPS, ROBOT, CONTROL_FREQ, HORIZON
from pusht_single_env import PushTSingleEnv

CK448 = "final_submission/03_代码与复现/single_env_rebuild/act_pusht_v448_temp2_48k_h2.pt"
# out-of-band seeds (not in any DEV band, not TEST)
SEEDS = [99900101, 99900102, 99900103, 99900104, 99900105, 99900106]


def make_env():
    return PushTSingleEnv(
        robots=[ROBOT], gripper_types="default", controller_configs=None,
        has_renderer=False, has_offscreen_renderer=True, use_camera_obs=True,
        use_object_obs=True, camera_names=["agentview", "robot0_eye_in_hand"],
        camera_heights=84, camera_widths=84, control_freq=CONTROL_FREQ,
        horizon=HORIZON, ignore_done=True, reward_shaping=False)


def run(ckpt_path, device="cuda:0"):
    dev = torch.device(device)
    ck = torch.load(os.path.join(ROOT, ckpt_path), map_location=dev, weights_only=False)
    cfg = ck["config"]
    m = ACT(cfg["state_dim"], cfg["act_dim"], chunk_len=cfg["chunk_len"],
            img_channels=int(cfg.get("img_channels", 6))).to(dev)
    m.load_state_dict(ck["model"])
    m.eval()
    norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}

    near, far, n_ok = [], [], 0
    for seed in SEEDS:
        env = make_env()
        set_seed(env, seed)
        obs = env.reset()
        buf = deque(maxlen=2)
        pred = None
        hold = 0
        for t in range(MAX_STEPS):
            st = get_state(obs)
            buf.append(np.asarray(obs["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0)
            frames = list(buf)
            while len(frames) < 2:
                frames.insert(0, frames[0])
            img = np.ascontiguousarray(np.concatenate(frames, axis=0))
            if t % 1 == 0:
                sn = (st - norm["state_mean"]) / norm["state_std"]
                with torch.no_grad():
                    im = torch.from_numpy(img).float().unsqueeze(0).to(dev)
                    sv = torch.from_numpy(np.asarray(sn, dtype=np.float32)).unsqueeze(0).to(dev)
                    pred, _ = m(im, sv, training=False)
                pred = pred[0].cpu().numpy()
            a = pred[0] * norm["act_std"] + norm["act_mean"]
            cov, dist, ang = env.coverage()
            if cov >= 0.85:
                near.append(float(np.linalg.norm(a[:6])))
            else:
                far.append(float(np.linalg.norm(a[:6])))
            ok = bool(cov >= 0.85 and dist <= 0.025 and ang <= 0.25)
            hold = hold + 1 if ok else 0
            if hold >= PUSHT_HOLD_STEPS:
                n_ok += 1
                break
            obs, _, _, _ = env.step(a)
        env.close()
    return dict(ckpt=ckpt_path, n_ok=n_ok, n_total=len(SEEDS),
                near_n=len(near), near_norm=round(float(np.mean(near)), 4) if near else None,
                far_n=len(far), far_norm=round(float(np.mean(far)), 4) if far else None)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", default="")
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    targets = [CK448] + ([args.ckpt] if args.ckpt else [])
    res = [run(p, args.device) for p in targets]
    for r in res:
        print(json.dumps(r, ensure_ascii=False))
    if args.out:
        with open(args.out, "w") as f:
            json.dump(res, f, indent=2, ensure_ascii=False)
