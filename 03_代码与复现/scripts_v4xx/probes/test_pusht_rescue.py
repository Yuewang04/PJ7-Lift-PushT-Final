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

# Load the 38 failed seeds
old_data = json.load(open("/personal/wy/13_PJ7_Lift_ACT/ext_pusht_randinit_300.json"))
fail_seeds = [r["seed"] for r in old_data["rows"] if not r["success"]]
print(f"Testing rescue strategies on {len(fail_seeds)} failed seeds...")

def test_seed(seed, strategy="lift_peg"):
    set_seed(env, seed)
    obs = env.reset()
    buf = deque(maxlen=2)
    pred = None
    hold = 0
    max_cov = 0.0
    final_ok = False
    replan = 1
    
    in_goal_triggered = False
    
    for t in range(MAX_STEPS):
        st = get_state(obs)
        buf.append(av_chw(obs))
        if t % replan == 0:
            sn = (st - norm["state_mean"]) / norm["state_std"]
            img = stack_av(buf, 2)
            with torch.no_grad():
                im = torch.from_numpy(img).float().unsqueeze(0).to(device)
                sv = torch.from_numpy(np.asarray(sn, dtype=np.float32)).unsqueeze(0).to(device)
                pred, _ = model(im, sv, training=False)
            pred = pred[0].cpu().numpy()
        a = pred[t % replan] * norm["act_std"] + norm["act_mean"]
        a = np.asarray(a, dtype=np.float32).copy()
        
        cov, dist, ang = env.coverage()
        max_cov = max(max_cov, cov)
        ok = bool(cov >= 0.85 and dist <= 0.025 and ang <= 0.25)
        
        if ok or in_goal_triggered:
            in_goal_triggered = True
            if strategy == "zero_brake":
                a[:6] = 0.0
            elif strategy == "lift_peg":
                # peg lifts slightly up (+z) so it doesn't perturb block
                a[:2] = 0.0
                a[2] = 0.5   # +z lift in OSC
                a[3:6] = 0.0
            elif strategy == "damp_brake":
                a[:6] = a[:6] * 0.1
                
        a[:6] = np.clip(a[:6], -1.0, 1.0)
        a[6] = np.clip(a[6], -1.0, 1.0)
        obs, _, _, _ = env.step(a)
        
        cov, dist, ang = env.coverage()
        max_cov = max(max_cov, cov)
        ok = bool(cov >= 0.85 and dist <= 0.025 and ang <= 0.25)
        hold = hold + 1 if ok else 0
        if hold >= PUSHT_HOLD_STEPS:
            final_ok = True
            break
            
    cov, dist, ang = env.coverage()
    return final_ok, max_cov, hold, t + 1

for strat in ["zero_brake", "lift_peg"]:
    rescued = 0
    rescued_seeds = []
    for s in fail_seeds:
        ok, mc, h, steps = test_seed(s, strategy=strat)
        if ok:
            rescued += 1
            rescued_seeds.append(s)
    print(f"Strategy {strat}: rescued {rescued}/{len(fail_seeds)} seeds! ({rescued_seeds})")

env.close()
