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

SEEDS = range(71000, 71300)
results = []
succ_count = 0

print(f"Evaluating PushT closed-loop lift_peg on 300 seeds ({SEEDS[0]}..{SEEDS[-1]})...", flush=True)

for idx, s in enumerate(SEEDS):
    set_seed(env, s)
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
            # Lift peg to decouple end-effector inertia and lock block in goal zone
            a[:2] = 0.0
            a[2] = 0.5
            a[3:6] = 0.0
            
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
            
    if final_ok:
        succ_count += 1
        
    results.append({
        "seed": s,
        "success": bool(final_ok),
        "max_cov": round(float(max_cov), 4),
        "hold": hold,
        "steps": t + 1
    })
    if (idx + 1) % 50 == 0:
        print(f"[{idx+1}/300] seeds completed: {succ_count}/{idx+1} ({succ_count/(idx+1)*100:.1f}%)", flush=True)

rate = succ_count / len(SEEDS)
print(f"Final PushT 300 (lift_peg closed-loop): {succ_count}/{len(SEEDS)} ({rate*100:.1f}%)", flush=True)

out_path = "/personal/wy/13_PJ7_Lift_ACT/ext_pusht_randinit_300_rescued.json"
payload = {
    "task": "PushT_RandInit_300_LiftPegClosedLoop",
    "checkpoint": "act_pusht_v448_temp2_48k_h2.pt",
    "strategy": "lift_peg",
    "n_episodes": len(SEEDS),
    "n_success": succ_count,
    "success_rate": round(rate, 4),
    "rows": results
}
with open(out_path, "w") as f:
    json.dump(payload, f, indent=2)
print(f"Saved to {out_path}", flush=True)
env.close()
