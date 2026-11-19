"""v454 (Lift) dual-camera parallel eval.判定口径与 v450_eval 完全一致：
只把 agentview 单帧换成 agentview+wrist 拼接 6ch，其余（cal3 状态/chunk/replan/
成功判据/seed）全锁定。用 8 进程 + 单线程数值库避免共享机线程超订。
"""
import argparse
import csv
import json
import os
import sys
import time
import traceback
from multiprocessing import Pool

os.environ.setdefault("MUJOCO_GL", "egl")
for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[_k] = "1"

import numpy as np  # noqa: E402
import torch  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/personal/wy/13_PJ7_Lift_ACT/scripts")
from act_model import ACT  # noqa: E402
from common import (CAM_SIZE, CHUNK_LEN, HOLD_STEPS, LIFT_MARGIN,  # noqa: E402
                    MAX_STEPS, cube_lift, get_image, grasp_dist, is_success,
                    set_seed, ROBOT, CONTROL_FREQ, HORIZON)
import v450_cal2 as c3  # noqa: E402
from v449_eval_parallel import classify_fail  # noqa: E402
import robosuite as suite  # noqa: E402

CAMS = ["agentview", "robot0_eye_in_hand"]
_WORKER = {}


def make_env():
    return suite.make(
        env_name="Lift", robots=[ROBOT], has_renderer=False, has_offscreen_renderer=True,
        use_camera_obs=True, camera_names=CAMS, camera_heights=CAM_SIZE, camera_widths=CAM_SIZE,
        control_freq=CONTROL_FREQ, horizon=HORIZON, ignore_done=True, reward_shaping=False,
    )


def dual_img(obs):
    av = np.asarray(obs["agentview_image"], dtype=np.float32) / 255.0
    wr = np.asarray(obs["robot0_eye_in_hand_image"], dtype=np.float32) / 255.0
    x = np.concatenate([av, wr], axis=2)              # HWC 84x84x6
    return np.ascontiguousarray(x.transpose(2, 0, 1))  # CHW 6x84x84


def load_model(ckpt, device):
    ck = torch.load(ckpt, map_location=device, weights_only=False)
    cfg = ck["config"]
    m = ACT(cfg["state_dim"], cfg["act_dim"], chunk_len=cfg["chunk_len"],
            img_channels=int(cfg.get("img_channels", 6))).to(device)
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
    c3.reset_cal3()
    cube0_z = float(np.asarray(obs["cube_pos"])[2])
    pred = None
    hold = max_hold = 0
    max_lift = 0.0
    success = False
    steps = 0
    trace = []
    for t in range(MAX_STEPS):
        img = dual_img(obs)
        st = c3.cal3_state(obs)
        if t % replan == 0:
            st_n = (st - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                im = torch.from_numpy(img).float().unsqueeze(0).to(device)
                sv = torch.from_numpy(np.asarray(st_n, dtype=np.float32)).unsqueeze(0).to(device)
                pred, _ = m(im, sv, training=False)
            pred = pred[0].cpu().numpy()
        a = pred[t % replan] * norm["act_std"] + norm["act_mean"]
        a = np.asarray(a, dtype=np.float32)
        a[:6] = np.clip(a[:6], -1.0, 1.0)
        a[6] = np.clip(a[6], -1.0, 1.0)
        obs, _, _, _ = env.step(a)
        steps = t + 1
        lift = cube_lift(obs, cube0_z)
        max_lift = max(max_lift, lift)
        success, hold = is_success(obs, cube0_z, hold)
        max_hold = max(max_hold, hold)
        if t % 25 == 0:
            trace.append(dict(t=t, lift=round(lift, 4),
                              gw=round(float(np.sum(np.abs(np.asarray(
                                  obs["robot0_gripper_qpos"])))), 4)))
        if success:
            break
    gwidth = float(np.sum(np.abs(np.asarray(obs["robot0_gripper_qpos"]))))
    gdist = grasp_dist(obs)
    return dict(seed=seed, success=bool(success), steps=steps,
                max_lift=round(max_lift, 4), max_hold=max_hold,
                final_gripper_width=round(gwidth, 4),
                final_grasp_dist=round(gdist, 4),
                failure=classify_fail(max_lift, max_hold, gwidth, gdist, success),
                trace=trace)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--replan", type=int, default=1)
    ap.add_argument("--seed0", type=int, default=9000)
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
    out = dict(
        config=dict(ckpt=args.ckpt, replan=args.replan, dual_camera=True,
                    img_channels=6, lift_margin=LIFT_MARGIN, hold_steps=HOLD_STEPS,
                    max_steps=MAX_STEPS, cam_size=CAM_SIZE),
        summaries=dict(n_episodes=len(rows), n_success=n_ok,
                       success_rate=round(n_ok / len(rows), 4),
                       mean_max_lift=round(float(np.mean([r["max_lift"] for r in rows])), 5),
                       failure_counts={
                           k: sum(1 for r in rows if r["failure"] == k)
                           for k in sorted(set(r["failure"] for r in rows))}),
        rollouts=rows, elapsed_sec=round(time.time() - t0, 2))
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("EVAL_DONE n_ok=%d/%d rate=%.3f out=%s" % (
        n_ok, len(rows), n_ok / len(rows), args.out), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        raise
