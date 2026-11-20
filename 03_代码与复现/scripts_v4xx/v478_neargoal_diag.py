"""Zero-train diagnosis: for each teacher demo, replay actions and record per-step
coverage + action norm. Then compare action norm in 'near-goal' (cov>=0.85) frames
vs 'far' frames. This tells us whether demos contain any 'gentle hold near target'
behavior at all, which decides the training-side strategy:
  - if near-goal ||a[:6]|| still ~1.3 -> demos lack gentle-hold -> must RE-COLLECT
  - if near-goal ||a|| small (~0.3) -> model just didn't learn it -> reweight/regularize
Also verifies replay determinism by comparing replayed state to demo state.
"""
import os, sys, json
os.environ.setdefault("MUJOCO_GL", "egl")
for k in ("OMP_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS","OPENBLAS_NUM_THREADS"): os.environ[k]="1"
import numpy as np, h5py
ROOT="/personal/wy/13_PJ7_Lift_ACT"
sys.path.insert(0,os.path.join(ROOT,"scripts")); sys.path.insert(0,os.path.join(ROOT,"single_env_rebuild"))
from common_single import set_seed, get_state, ROBOT, CONTROL_FREQ, HORIZON
from pusht_single_env import PushTSingleEnv

def make_env():
    return PushTSingleEnv(robots=[ROBOT],gripper_types="default",controller_configs=None,
        has_renderer=False,has_offscreen_renderer=True,use_camera_obs=True,use_object_obs=True,
        camera_names=["agentview","robot0_eye_in_hand"],camera_heights=84,camera_widths=84,
        control_freq=CONTROL_FREQ,horizon=HORIZON,ignore_done=True,reward_shaping=False)

POOL="results/v439/pusht_demos_term120.hdf5"
env=make_env()
near=[]; far=[]; near_cov=[]; far_cov=[]; state_err=[]
entry_first_ok=[]  # ||a|| at first ok step
per_ep=[]
with h5py.File(POOL,'r') as f:
    names=sorted(f['data'].keys(),key=lambda x:int(x.split('_')[-1]))[:120]
    for n in names:
        g=f['data'][n]
        acts=g['actions'][:].astype(np.float32)
        states=g['obs/state'][:]
        seed=int(g.attrs['seed'])
        set_seed(env,seed); obs=env.reset()
        errs=[]
        ep_near=[]; ep_far=[]; first_ok_an=None
        for t,a in enumerate(acts):
            obs,_,_,_=env.step(a)
            cov,dist,ang=env.coverage()
            an=float(np.linalg.norm(a[:6]))
            if cov>=0.85: near.append(an); near_cov.append(cov)
            else: far.append(an); far_cov.append(cov)
            # determinism check on eef_pos (state[7:10])
            if t < len(states):
                errs.append(float(np.linalg.norm(get_state(obs)[7:10]-states[t][7:10])))
            # record first ok action norm
            ok = bool(cov>=0.85 and dist<=0.025 and ang<=0.25)
            if ok and first_ok_an is None: first_ok_an=an
        state_err.append(np.max(errs) if errs else 0.0)
        if first_ok_an is not None: entry_first_ok.append(first_ok_an)
        per_ep.append(dict(name=n,cov_end=float(cov),n_steps=len(acts)))

near=np.array(near); far=np.array(far)
out=dict(
  n_eps=len(names),
  replay_state_max_err=dict(mean=float(np.mean(state_err)),max=float(np.max(state_err))),
  near_goal=dict(n=int(len(near)),an_mean=float(near.mean()),an_p50=float(np.percentile(near,50)),
                 an_p95=float(np.percentile(near,95)),an_max=float(near.max())),
  far=dict(n=int(len(far)),an_mean=float(far.mean()),an_p50=float(np.percentile(far,50)),
           an_p95=float(np.percentile(far,95))),
  entry_first_ok_an=dict(n=len(entry_first_ok),mean=float(np.mean(entry_first_ok)) if entry_first_ok else None,
                         min=float(np.min(entry_first_ok)) if entry_first_ok else None,
                         max=float(np.max(entry_first_ok)) if entry_first_ok else None),
  frac_ep_with_any_ok=float(len(entry_first_ok))/len(names),
)
print(json.dumps(out,indent=2,ensure_ascii=False))
os.makedirs("results/v478",exist_ok=True)
json.dump(out,open("results/v478/v478_demo_neargoal_diag.json","w"),indent=2,ensure_ascii=False)
print("saved results/v478/v478_demo_neargoal_diag.json")
