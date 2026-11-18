#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fixed-protocol evaluation of the single-environment PushT rebuild."""
import os, sys, json, time, argparse
os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np, torch
ROOT="/personal/wy/13_PJ7_Lift_ACT"
sys.path.insert(0, os.path.join(ROOT,"scripts"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import get_image, ACT_DIM, CHUNK_LEN, CAM_SIZE, MAX_STEPS
from act_model import ACT
from common_single import make_pusht_env, set_seed, get_state, PUSHT_TEST_SEEDS, PUSHT_HOLD_STEPS
from pusht_policy import ScriptedPushT

def load_model(path, device):
    ck=torch.load(path,map_location=device,weights_only=False)
    cfg=ck["config"]
    m=ACT(cfg["state_dim"],cfg["act_dim"],chunk_len=cfg["chunk_len"]).to(device)
    m.load_state_dict(ck["model"]); m.eval()
    norm={k:np.asarray(v,dtype=np.float32) for k,v in ck["norm"].items()}
    return m,norm

def run(env, seed, model=None, norm=None, device=None, replan=32, oracle=False):
    set_seed(env,seed); obs=env.reset()
    pol=ScriptedPushT() if oracle else None
    if pol: pol.reset()
    pred=None; hold=0; max_cov=0.0; final_ok=False; steps=0
    for t in range(MAX_STEPS):
        st=get_state(obs)
        if oracle:
            a=pol.act(obs)
        else:
            if t%replan==0:
                sn=(st-norm["state_mean"])/norm["state_std"]
                with torch.no_grad(): pred=model.predict(get_image(obs),sn,device)
            a=pred[t%replan]*norm["act_std"]+norm["act_mean"]
            a=np.asarray(a,dtype=np.float32)
            a[:6]=np.clip(a[:6],-1,1)
            a[6]=np.clip(a[6],-1,1)
        obs,_,_,_=env.step(np.asarray(a,dtype=np.float32))
        steps=t+1
        cov,dist,ang=env.coverage()
        max_cov=max(max_cov,cov)
        ok=bool(cov>=0.85 and dist<=0.025 and ang<=0.25)
        hold=hold+1 if ok else 0
        max_cov=max(max_cov,cov)
        if hold>=PUSHT_HOLD_STEPS:
            final_ok=True; break
    cov,dist,ang=env.coverage()
    return dict(seed=seed,success=final_ok,steps=steps,max_cov=round(float(max_cov),4),
                final_cov=round(float(cov),4),final_dist=round(float(dist),4),
                final_ang=round(float(ang),4),hold=hold,replan=replan)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--ckpt20",default=os.path.join(os.path.dirname(__file__),"act_pusht_n20_seed1111.pt"))
    ap.add_argument("--ckpt50",default=os.path.join(os.path.dirname(__file__),"act_pusht_n50_seed1111.pt"))
    ap.add_argument("--out",default=os.path.join(os.path.dirname(__file__),"eval_pusht_single.json"))
    ap.add_argument("--device",default="cuda:0")
    args=ap.parse_args()
    device=torch.device(args.device if torch.cuda.is_available() else "cpu")
    env=make_pusht_env()
    out={"protocol":{"env":"robosuite/MuJoCo PushTSingleEnv (same stack as Lift)",
          "seeds":PUSHT_TEST_SEEDS,"success":{"cov":0.85,"dist":0.025,"ang":0.25,"hold":PUSHT_HOLD_STEPS},
          "max_steps":MAX_STEPS},"results":{}}
    t0=time.time()
    for name,path,replan in [("oracle",None,1),("act_n20_r32",args.ckpt20,32),
                             ("act_n20_r1",args.ckpt20,1),("act_n50_r32",args.ckpt50,32),
                             ("act_n50_r1",args.ckpt50,1)]:
        if path is None:
            rows=[run(env,s,oracle=True) for s in PUSHT_TEST_SEEDS]
        else:
            m,n=load_model(path,device)
            rows=[run(env,s,model=m,norm=n,device=device,replan=replan) for s in PUSHT_TEST_SEEDS]
        ok=sum(r["success"] for r in rows)
        out["results"][name]={"n_ok":ok,"n_total":len(rows),"rate":ok/len(rows),
                              "mean_cov":float(np.mean([r["max_cov"] for r in rows])),"rows":rows}
        print(name,ok,"/",len(rows),"mean_cov",out["results"][name]["mean_cov"],flush=True)
    out["elapsed_sec"]=time.time()-t0
    json.dump(out,open(args.out,"w"),indent=1)
    print("EVAL_DONE",args.out,flush=True)
    env.close()

if __name__=="__main__": main()
