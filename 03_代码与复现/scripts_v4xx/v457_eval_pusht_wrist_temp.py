"""v457 (PushT) dual-camera + temporal H=2 parallel eval. 判定口径与 v455 完全一致：
输入换成 [dual_{t-1}, dual_t]=12ch；其余（state/coverage判据/hold/seed）全锁定。
"""
import argparse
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
from common import ACT_DIM, CHUNK_LEN, MAX_STEPS  # noqa: E402
from act_model import ACT  # noqa: E402
from common_single import (set_seed, get_state, PUSHT_HOLD_STEPS,  # noqa: E402
                           ROBOT, CONTROL_FREQ, HORIZON)
from pusht_single_env import PushTSingleEnv  # noqa: E402

CAMS = ["agentview", "robot0_eye_in_hand"]
_WORKER = {}


def make_env():
    return PushTSingleEnv(
        robots=[ROBOT], gripper_types="default", controller_configs=None,
        has_renderer=False, has_offscreen_renderer=True, use_camera_obs=True,
        use_object_obs=True, camera_names=CAMS,
        camera_heights=84, camera_widths=84,
        control_freq=CONTROL_FREQ, horizon=HORIZON, ignore_done=True, reward_shaping=False,
    )


def dual_chw(obs):
    av = np.asarray(obs["agentview_image"], dtype=np.float32) / 255.0
    wr = np.asarray(obs["robot0_eye_in_hand_image"], dtype=np.float32) / 255.0
    return np.concatenate([av, wr], axis=2).transpose(2, 0, 1)  # 6x84x84


def stack_dual(buf, H):
    frames = list(buf)
    while len(frames) < H:
        frames.insert(0, frames[0])
    return np.ascontiguousarray(np.concatenate(frames, axis=0))  # 6H x 84 x 84


def load_model(ckpt, device):
    ck = torch.load(ckpt, map_location=device, weights_only=False)
    cfg = ck["config"]
    m = ACT(cfg["state_dim"], cfg["act_dim"], chunk_len=cfg["chunk_len"],
            img_channels=int(cfg.get("img_channels", 12))).to(device)
    m.load_state_dict(ck["model"])
    m.eval()
    norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}
    return m, norm, cfg


def _init(ckpt, device, replan):
    torch.set_num_threads(1)
    dev = torch.device(device if torch.cuda.is_available() else "cpu")
    m, norm, cfg = load_model(ckpt, dev)
    _WORKER.update(model=m, norm=norm, cfg=cfg, device=dev, env=make_env(), replan=replan)


def rollout(seed):
    m, norm, cfg = _WORKER["model"], _WORKER["norm"], _WORKER["cfg"]
    device, env, replan = _WORKER["device"], _WORKER["env"], _WORKER["replan"]
    set_seed(env, seed)
    obs = env.reset()
    buf = deque(maxlen=2)
    pred = None
    hold = 0
    max_cov = 0.0
    final_ok = False
    steps = 0
    for t in range(MAX_STEPS):
        st = get_state(obs)
        buf.append(dual_chw(obs))
        if t % replan == 0:
            sn = (st - norm["state_mean"]) / norm["state_std"]
            img = stack_dual(buf, 2)
            with torch.no_grad():
                im = torch.from_numpy(img).float().unsqueeze(0).to(device)
                sv = torch.from_numpy(np.asarray(sn, dtype=np.float32)).unsqueeze(0).to(device)
                pred, _ = m(im, sv, training=False)
            pred = pred[0].cpu().numpy()
        a = pred[t % replan] * norm["act_std"] + norm["act_mean"]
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
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--replan", type=int, default=1)
    ap.add_argument("--seed0", type=int, default=10000)
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--seeds", default="")
    args = ap.parse_args()

    seeds = ([int(x) for x in args.seeds.split(",") if x.strip()]
             if args.seeds else list(range(args.seed0, args.seed0 + args.n)))
    assert seeds and args.replan >= 1
    t0 = time.time()
    with Pool(args.workers, initializer=_init,
              initargs=(args.ckpt, args.device, args.replan)) as pool:
        rows = pool.map(rollout, seeds)
    n_ok = sum(r["success"] for r in rows)
    out = dict(protocol=dict(env="robosuite/MuJoCo PushTSingleEnv dual-camera+H2",
                             success=dict(cov=0.85, dist=0.025, ang=0.25,
                                          hold=PUSHT_HOLD_STEPS),
                             max_steps=MAX_STEPS, replan=args.replan,
                             img_channels=12, dual_camera=True, history=2),
               ckpt=args.ckpt, seeds=seeds, n_ok=n_ok, n_total=len(seeds),
               mean_max_cov=round(float(np.mean([r["max_cov"] for r in rows])), 5),
               elapsed_sec=round(time.time() - t0, 2), rows=rows)
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("EVAL_DONE n_ok=%d/%d rate=%.3f out=%s" % (
        n_ok, len(rows), n_ok / len(rows), args.out), flush=True)


if __name__ == "__main__":
    main()
