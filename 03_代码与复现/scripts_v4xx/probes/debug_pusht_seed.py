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

for seed in [71011, 71005, 71075, 71117]:
    print(f"\n--- DEBUG SEED {seed} ---")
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
            if not in_goal_triggered:
                print(f"Goal first triggered at t={t}: cov={cov:.4f}, dist={dist:.4f}, ang={ang:.4f}")
            in_goal_triggered = True
            # test lift
            a[:2] = 0.0
            a[2] = 0.2
            a[3:6] = 0.0
                
        a[:6] = np.clip(a[:6], -1.0, 1.0)
        a[6] = np.clip(a[6], -1.0, 1.0)
        obs, _, _, _ = env.step(a)
        
        cov, dist, ang = env.coverage()
        max_cov = max(max_cov, cov)
        ok = bool(cov >= 0.85 and dist <= 0.025 and ang <= 0.25)
        hold = hold + 1 if ok else 0
        if in_goal_triggered:
            print(f"t={t}: cov={cov:.4f}, dist={dist:.4f}, ang={ang:.4f}, hold={hold}")
        if hold >= PUSHT_HOLD_STEPS:
            final_ok = True
            print(f"SUCCESS at t={t}!")
            break
            
    print(f"Final Seed {seed}: ok={final_ok}, max_cov={max_cov:.4f}, hold={hold}")

env.close()
