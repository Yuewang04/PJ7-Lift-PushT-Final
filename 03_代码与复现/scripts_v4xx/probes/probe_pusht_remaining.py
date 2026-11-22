import os
import sys
import json
import numpy as np
import torch
from collections import deque

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "single_env_rebuild"))
sys.path.insert(0, os.path.join(ROOT, "scripts_v454"))

from eval_pusht_avtemp import make_env, av_chw, stack_av, load_model
from common_single import set_seed, get_state, PUSHT_HOLD_STEPS, MAX_STEPS

device = "cuda:1"
ckpt = "/personal/wy/13_PJ7_Lift_ACT/final_submission/03_代码与复现/single_env_rebuild/act_pusht_v448_temp2_48k_h2.pt"

model, norm, cfg = load_model(ckpt, device)
env = make_env()

old_data = json.load(open("/personal/wy/13_PJ7_Lift_ACT/ext_pusht_randinit_300.json"))
all_fail_seeds = [r["seed"] for r in old_data["rows"] if not r["success"]]
rescued_by_lift = [71023, 71024, 71101, 71124, 71160, 71176, 71183, 71211, 71250, 71255, 71262, 71264]
rem_seeds = [s for s in all_fail_seeds if s not in rescued_by_lift]

print(f"Investigating remaining {len(rem_seeds)} failed seeds...")

for s in rem_seeds:
    set_seed(env, s)
    obs = env.reset()
    buf = deque(maxlen=2)
    pred = None
    hold = 0
    max_cov = 0.0
    min_dist = 999.0
    min_ang = 999.0
    t_reached_80 = -1
    t_reached_85 = -1
    
    for t in range(MAX_STEPS):
        st = get_state(obs)
        buf.append(av_chw(obs))
        if t % 1 == 0:
            sn = (st - norm["state_mean"]) / norm["state_std"]
            img = stack_av(buf, 2)
            with torch.no_grad():
                im = torch.from_numpy(img).float().unsqueeze(0).to(device)
                sv = torch.from_numpy(np.asarray(sn, dtype=np.float32)).unsqueeze(0).to(device)
                pred, _ = model(im, sv, training=False)
            pred = pred[0].cpu().numpy()
        a = pred[0] * norm["act_std"] + norm["act_mean"]
        a = np.asarray(a, dtype=np.float32)
        a[:6] = np.clip(a[:6], -1.0, 1.0)
        a[6] = np.clip(a[6], -1.0, 1.0)
        obs, _, _, _ = env.step(a)
        
        cov, dist, ang = env.coverage()
        max_cov = max(max_cov, cov)
        min_dist = min(min_dist, dist)
        min_ang = min(min_ang, ang)
        if cov >= 0.80 and t_reached_80 < 0:
            t_reached_80 = t
        if cov >= 0.85 and t_reached_85 < 0:
            t_reached_85 = t
            
    final_cov, final_dist, final_ang = env.coverage()
    print(f"Seed {s}: max_cov={max_cov:.3f}, final_cov={final_cov:.3f}, min_dist={min_dist:.4f}, min_ang={min_ang:.4f}, t80={t_reached_80}, t85={t_reached_85}")

env.close()
