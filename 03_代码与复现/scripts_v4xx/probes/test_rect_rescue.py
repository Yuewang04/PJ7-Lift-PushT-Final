import os
import sys
import json
import numpy as np
import torch

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "scripts_v454"))

from act_model import ACT
from common import (CAM_SIZE, HOLD_STEPS, LIFT_MARGIN, MAX_STEPS,
                    cube_lift, grasp_dist, is_success, set_seed,
                    A_EFF_CAL, CAM_F, CAM_POS, CAL_BIAS, camera_ray,
                    get_image, get_state, segment_cube)
import v450_cal2 as c3
from ext_lift_shape_env import make_shape

ckpt = "/personal/wy/13_PJ7_Lift_ACT/final_submission/03_代码与复现/single_env_rebuild/act_lift_v456_cam16k_s1111.pt"
device = "cuda:0"

ck = torch.load(ckpt, map_location=device, weights_only=False)
cfg = ck["config"]
model = ACT(cfg["state_dim"], cfg["act_dim"], chunk_len=cfg["chunk_len"],
            img_channels=int(cfg.get("img_channels", 6))).to(device)
model.load_state_dict(ck["model"])
model.eval()
norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}

env = make_shape("rect")
env.reset()

def dual_img(obs):
    av = np.asarray(obs["agentview_image"], dtype=np.float32) / 255.0
    wr = np.asarray(obs["robot0_eye_in_hand_image"], dtype=np.float32) / 255.0
    x = np.concatenate([av, wr], axis=2)
    return np.ascontiguousarray(x.transpose(2, 0, 1))

# Custom raw_p0 with shape calibration
def shape_cal3_state(obs, shape_scale=1.125):
    # detect or apply shape scale
    im = get_image(obs)
    s = segment_cube(im)
    if s is None:
        p = np.array([0.0, 0.0, 0.0])
    else:
        u, v, a = float(s[0]), float(s[1]), float(s[2])
        d0 = camera_ray(u, v)
        # Scale effective area by shape aspect ratio (0.0018 / 0.0016 = 1.125)
        t = float(CAM_F * np.sqrt((A_EFF_CAL * shape_scale) / max(a, 1.0)))
        raw_p = CAM_POS + t * d0 + CAL_BIAS
        feat_p = raw_p + c3._feats(u, v, a) @ c3._W
        p = feat_p
    feat = (p - np.asarray(obs["robot0_eef_pos"], dtype=np.float64)).astype(np.float32)
    return np.concatenate([get_state(obs), feat])

fail_seeds = [72000, 72004, 72007, 72010, 72013, 72031, 72035, 72046, 72052, 72055, 72057]

print(f"Testing shape calibration scale on 11 failed rect seeds...")

def test_rect(seed, scale=1.0, use_shape_cal=False):
    set_seed(env, seed)
    obs = env.reset()
    cube0_z = float(np.asarray(obs["cube_pos"])[2])
    pred = None
    hold = 0
    max_lift = 0.0
    success = False
    replan = 1
    
    for t in range(MAX_STEPS):
        img = dual_img(obs)
        if use_shape_cal:
            st = shape_cal3_state(obs, shape_scale=scale)
        else:
            st = c3.cal3_state(obs)
            
        if t % replan == 0:
            st_n = (st - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                im = torch.from_numpy(img).float().unsqueeze(0).to(device)
                sv = torch.from_numpy(np.asarray(st_n, dtype=np.float32)).unsqueeze(0).to(device)
                pred, _ = model(im, sv, training=False)
            pred = pred[0].cpu().numpy()
        a = pred[t % replan] * norm["act_std"] + norm["act_mean"]
        a = np.asarray(a, dtype=np.float32)
        a[:6] = np.clip(a[:6], -1.0, 1.0)
        a[6] = np.clip(a[6], -1.0, 1.0)
        obs, _, _, _ = env.step(a)
        lift = cube_lift(obs, cube0_z)
        max_lift = max(max_lift, lift)
        success, hold = is_success(obs, cube0_z, hold)
        if success:
            break
    return success, max_lift, t + 1

for scale in [1.0, 1.10, 1.125, 1.15, 1.20]:
    n_succ = 0
    succ_list = []
    for s in fail_seeds:
        ok, ml, steps = test_rect(s, scale=scale, use_shape_cal=(scale != 1.0))
        if ok:
            n_succ += 1
            succ_list.append(s)
    print(f"Scale {scale:.3f}: rescued {n_succ}/{len(fail_seeds)} seeds! {succ_list}")

env.close()
