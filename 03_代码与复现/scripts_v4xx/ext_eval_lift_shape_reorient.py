#!/usr/bin/env python3
"""形状迁移 + 纯视觉触发的腕部预旋转(把长轴从夹爪开合轴转开)。
只用首帧 agentview 颜色 mask 的 PCA 主轴, 不读物体真值 yaw。
"""
import argparse,json,os,sys,time,traceback
from multiprocessing import Pool
os.environ.setdefault("MUJOCO_GL","egl")
for _k in ("OMP_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS","OPENBLAS_NUM_THREADS"): os.environ[_k]="1"
import numpy as np, torch
BASE="/personal/wy/13_PJ7_Lift_ACT"
sys.path.insert(0,BASE+"/final_submission/03_代码与复现/scripts_v4xx")
sys.path.insert(0,BASE+"/scripts")
from act_model import ACT
from common import (CAM_SIZE,HOLD_STEPS,LIFT_MARGIN,MAX_STEPS,A_EFF_CAL,CAM_F,CAM_POS,
                    CAL_BIAS,camera_ray,cube_lift,grasp_dist,get_image,get_state,
                    is_success,set_seed,segment_cube)
import v450_cal2 as c3
from v449_eval_parallel import classify_fail
from ext_lift_shape_env import make_shape
from ext_eval_lift_shape_locked import locked_xy_yaw,apply_lock
_W={}

def visual_axx(im):
    a=np.asarray(im,dtype=np.int16); r,g,b=a[...,0],a[...,1],a[...,2]
    m=(r>55)&(r>g+25)&(r>b+15)&(g<170); ys,xs=np.nonzero(m)
    if len(xs)<8: return 0.0
    P=np.stack([xs.astype(float),ys.astype(float)],1); X=P-P.mean(0)
    ev,evec=np.linalg.eigh(X.T@X/len(X)); v=evec[:,np.argmax(ev)]
    return abs(float(v[0]))

def dual_img(obs):
    av=np.asarray(obs["agentview_image"],np.float32)/255.; wr=np.asarray(obs["robot0_eye_in_hand_image"],np.float32)/255.
    return np.ascontiguousarray(np.concatenate([av,wr],axis=2).transpose(2,0,1))

def load(ck,dev):
    ck=torch.load(ck,map_location=dev,weights_only=False); cfg=ck["config"]
    m=ACT(cfg["state_dim"],cfg["act_dim"],chunk_len=cfg["chunk_len"],img_channels=int(cfg.get("img_channels",6))).to(dev)
    m.load_state_dict(ck["model"]); m.eval()
    return m,{k:np.asarray(v,np.float32) for k,v in ck["norm"].items()},cfg

def _init(shape,ck,dev,replan,scale,th,rot_steps,rot_a5):
    torch.set_num_threads(1); d=torch.device(dev if torch.cuda.is_available() else "cpu")
    m,norm,cfg=load(ck,d); env=make_shape(shape); env.reset()
    _W.update(m=m,norm=norm,cfg=cfg,dev=d,env=env,replan=replan,th=th,
              rot_steps=rot_steps,rot_a5=rot_a5,
              scale=scale)

class Trk:
    def __init__(s,sc): s.sc=sc; s.p0=None
    def reset(s): s.p0=None
    def estimate(s,im,eef):
        if s.p0 is None:
            q=segment_cube(im)
            if q is not None:
                u,v,a=float(q[0]),float(q[1]),float(q[2]); d0=camera_ray(u,v)
                t=float(CAM_F*np.sqrt((A_EFF_CAL*s.sc)/max(a,1.0)))
                s.p0=CAM_POS+t*d0+CAL_BIAS+c3._feats(u,v,a)@c3._W
        p=s.p0 if s.p0 is not None else np.zeros(3)
        return (p-np.asarray(eef,dtype=float)).astype(np.float32)

def rollout(seed):
    m,norm,cfg=_W["m"],_W["norm"],_W["cfg"]; dev,env,replan=_W["dev"],_W["env"],_W["replan"]
    trk=Trk(_W["scale"])
    set_seed(env,seed); env.reset(); x,y,yaw=locked_xy_yaw(seed); apply_lock(env,x,y,yaw)
    obs=env._get_observations(force_update=True)
    axx=visual_axx(obs["agentview_image"])
    do_rot=bool(axx>_W["th"])
    rot_info=None
    if do_rot:
        # 预旋转: 固定 a5, 只转腕不改平移; 之后重新采集首帧
        a0=np.zeros(7,dtype=np.float32); a0[5]=_W["rot_a5"]
        for t in range(_W["rot_steps"]): obs,_,_,_=env.step(a0)
        obs=env._get_observations(force_update=True)
        rot_info=dict(axx=round(axx,3),steps=_W["rot_steps"],a5=_W["rot_a5"])
    trk.reset()
    cube0_z=float(np.asarray(obs["cube_pos"])[2])
    pred=None; hold=max_hold=0; max_lift=0.; success=False; steps=0; latched=False; trig=None
    for t in range(MAX_STEPS):
        img=dual_img(obs)
        st=np.concatenate([get_state(obs),trk.estimate(get_image(obs),obs["robot0_eef_pos"])])
        if t%replan==0:
            sn=(st-norm["state_mean"])/norm["state_std"]
            with torch.no_grad():
                im=torch.from_numpy(img).float().unsqueeze(0).to(dev)
                sv=torch.from_numpy(sn.astype(np.float32)).unsqueeze(0).to(dev)
                pred,_=m(im,sv,training=False)
            pred=pred[0].cpu().numpy()
        a=np.asarray(pred[t%replan]*norm["act_std"]+norm["act_mean"],dtype=np.float32)
        a[:6]=np.clip(a[:6],-1,1); a[6]=np.clip(a[6],-1,1)
        if not latched:
            g2c=np.asarray(obs["gripper_to_cube_pos"],dtype=float)
            if float(np.linalg.norm(g2c[:2]))<0.022 and abs(float(g2c[2]))<0.020:
                latched=True; trig=t+1
        if latched: a[6]=1.0
        obs,_,_,_=env.step(a); steps=t+1
        lift=cube_lift(obs,cube0_z); max_lift=max(max_lift,lift)
        success,hold=is_success(obs,cube0_z,hold); max_hold=max(max_hold,hold)
        if success: break
    gw=float(np.sum(np.abs(obs["robot0_gripper_qpos"]))); gd=grasp_dist(obs)
    return dict(seed=seed,success=bool(success),steps=steps,
                locked_pose=[round(float(v),6) for v in (x,y,cube0_z,yaw)],
                visual_axx=round(axx,3),pre_rotated=do_rot,rot_info=rot_info,
                max_lift=round(max_lift,4),max_hold=max_hold,
                final_gripper_width=round(gw,4),final_grasp_dist=round(gd,4),
                failure=classify_fail(max_lift,max_hold,gw,gd,success))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--ckpt",required=True); ap.add_argument("--shape",default="rect")
    ap.add_argument("--out",required=True); ap.add_argument("--device",default="cuda:0")
    ap.add_argument("--seed0",type=int,default=72100); ap.add_argument("--n",type=int,default=30)
    ap.add_argument("--workers",type=int,default=4); ap.add_argument("--shape-scale",type=float,default=1.03)
    ap.add_argument("--axis-th",type=float,default=0.85)
    ap.add_argument("--rot-steps",type=int,default=18); ap.add_argument("--rot-a5",type=float,default=0.5)
    a=ap.parse_args(); seeds=list(range(a.seed0,a.seed0+a.n)); t0=time.time()
    with Pool(a.workers,initializer=_init,initargs=(a.shape,a.ckpt,a.device,1,a.shape_scale,a.axis_th,a.rot_steps,a.rot_a5)) as pool:
        rows=pool.map(rollout,seeds)
    n_ok=sum(r["success"] for r in rows); n_rot=sum(r["pre_rotated"] for r in rows)
    ok=[r for r in rows if r["success"]]
    out=dict(config=dict(shape=a.shape,seed0=a.seed0,n=a.n,shape_scale=a.shape_scale,
             axis_th=a.axis_th,rot_steps=a.rot_steps,rot_a5=a.rot_a5,
             rule="首帧 agentview 颜色mask PCA |axis_x|>th -> 预旋转 rot_steps*a5; 到位后 a6=+1 latch",
             note="纯视觉触发, 不读物体真值 yaw"),
        summaries=dict(n_episodes=len(rows),n_success=n_ok,success_rate=round(n_ok/len(rows),4),
             n_pre_rotated=n_rot,
             success_steps_mean=round(float(np.mean([r["steps"] for r in ok])),2) if ok else None),
        rollouts=rows,elapsed_sec=round(time.time()-t0,2))
    json.dump(out,open(a.out,"w"),indent=2,ensure_ascii=False)
    print("REORIENT_DONE n_ok=%d/%d rot=%d out=%s"%(n_ok,len(rows),n_rot,a.out),flush=True)
if __name__=="__main__":
    try: main()
    except Exception: traceback.print_exc(); raise
