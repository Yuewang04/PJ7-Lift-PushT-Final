#!/usr/bin/env python3
"""逐步轨迹探针: 对比 rect 一成一败两局, 找第一个分叉点。
只读原生观测, 不改任何控制。"""
import os, sys, json
import numpy as np
os.environ["MUJOCO_GL"] = "egl"
for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[k] = "1"
sys.path.insert(0, "/personal/wy/13_PJ7_Lift_ACT/final_submission/03_代码与复现/scripts_v4xx")
sys.path.insert(0, "/personal/wy/13_PJ7_Lift_ACT/scripts")
import torch
from act_model import ACT
from common import (MAX_STEPS, cube_lift, get_image, get_state, is_success,
                    set_seed, segment_cube, grasp_dist)
import v450_cal2 as c3
from ext_lift_shape_env import make_shape
from ext_eval_lift_shape_locked import locked_xy_yaw, apply_lock, ShapeStaticTrackerV3

CK = "/personal/wy/13_PJ7_Lift_ACT/final_submission/03_代码与复现/single_env_rebuild/act_lift_v456_cam16k_s1111.pt"
SCALE = 1.03

def dual_img(obs):
    av = np.asarray(obs["agentview_image"], np.float32) / 255.
    wr = np.asarray(obs["robot0_eye_in_hand_image"], np.float32) / 255.
    return np.ascontiguousarray(np.concatenate([av, wr], axis=2).transpose(2, 0, 1))

dev = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
ck = torch.load(CK, map_location=dev, weights_only=False)
cfg = ck["config"]
m = ACT(cfg["state_dim"], cfg["act_dim"], chunk_len=cfg["chunk_len"],
        img_channels=int(cfg.get("img_channels", 6))).to(dev)
m.load_state_dict(ck["model"]); m.eval()
norm = {k: np.asarray(v, np.float32) for k, v in ck["norm"].items()}
env = make_shape("rect"); env.reset()
trk = ShapeStaticTrackerV3(SCALE)

for seed in (72101, 72102):
    set_seed(env, seed); env.reset()
    x, y, yaw = locked_xy_yaw(seed); apply_lock(env, x, y, yaw)
    obs = env._get_observations(force_update=True)
    trk.reset()
    cz0 = float(np.asarray(obs["cube_pos"])[2])
    pred = None; hold = 0; trace = []; latched = False
    for t in range(MAX_STEPS):
        img = dual_img(obs)
        st = np.concatenate([get_state(obs), trk.estimate(get_image(obs), obs["robot0_eef_pos"])])
        if t % 1 == 0:
            sn = (st - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                im = torch.from_numpy(img).float().unsqueeze(0).to(dev)
                sv = torch.from_numpy(sn.astype(np.float32)).unsqueeze(0).to(dev)
                pred, _ = m(im, sv, training=False)
            pred = pred[0].cpu().numpy()
        a = np.asarray(pred[0] * norm["act_std"] + norm["act_mean"], np.float32)
        a[:6] = np.clip(a[:6], -1, 1); a[6] = np.clip(a[6], -1, 1)
        g2c = np.asarray(obs["gripper_to_cube_pos"], np.float64)
        hd = float(np.linalg.norm(g2c[:2])); vd = float(abs(g2c[2]))
        if not latched and hd < 0.022 and vd < 0.020:
            latched = True
        if latched:
            a[6] = 1.0
        eef = np.asarray(obs["robot0_eef_pos"], float)
        cp = np.asarray(obs["cube_pos"], float)
        gw = float(np.sum(np.abs(obs["robot0_gripper_qpos"])))
        obs, _, _, _ = env.step(a)
        lift = cube_lift(obs, cz0)
        succ, hold = is_success(obs, cz0, hold)
        if t < 12 or t % 10 == 0 or (0.005 < lift < 0.05) or succ:
            trace.append(dict(t=t+1, lift=round(lift,4), hold=hold,
                eef=[round(float(v),3) for v in eef], cube=[round(float(v),3) for v in cp],
                g2c=[round(float(v),3) for v in g2c], gw=round(gw,4),
                a=[round(float(v),2) for v in a], latched=latched, succ=bool(succ)))
        if succ:
            break
    json.dump(dict(seed=seed, yaw=round(yaw,3), success=succ, trace=trace),
              open("/personal/wy/13_PJ7_Lift_ACT/results/trace_%d.json" % seed, "w"), indent=1)
    print("SEED", seed, "success", succ, "rows", len(trace))
    for r in trace[:14]:
        print("  t=%3d lift=%.3f eef_z=%.3f cube_z=%.3f g2c=%s gw=%.3f a6=%+.1f lat=%d" % (
            r["t"], r["lift"], r["eef"][2], r["cube"][2], r["g2c"], r["gw"], r["a"][6], r["latched"]))
env.close()
