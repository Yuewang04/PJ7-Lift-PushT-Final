import os,sys,json
import numpy as np
os.environ['MUJOCO_GL']='egl'
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS','OPENBLAS_NUM_THREADS'): os.environ[k]='1'
sys.path.insert(0,'/personal/wy/13_PJ7_Lift_ACT/final_submission/03_代码与复现/scripts_v4xx')
sys.path.insert(0,'/personal/wy/13_PJ7_Lift_ACT/scripts')
import torch
from act_model import ACT
from common import MAX_STEPS,cube_lift,get_image,get_state,is_success,set_seed
import v450_cal2 as c3
from ext_lift_shape_env import make_shape
from ext_eval_lift_shape_locked import locked_xy_yaw,apply_lock,ShapeStaticTrackerV3
from ext_eval_lift_shape_gripfb import dual_img,load_model
CK='/personal/wy/13_PJ7_Lift_ACT/final_submission/03_代码与复现/single_env_rebuild/act_lift_v456_cam16k_s1111.pt'
dev=torch.device('cuda:0' if torch.cuda.is_available() else 'cpu')
ck=torch.load(CK,map_location=dev,weights_only=False); cfg=ck['config']
m=ACT(cfg['state_dim'],cfg['act_dim'],chunk_len=cfg['chunk_len'],img_channels=int(cfg.get('img_channels',6))).to(dev)
m.load_state_dict(ck['model']); m.eval()
norm={k:np.asarray(v,np.float32) for k,v in ck['norm'].items()}
env=make_shape('rect'); env.reset(); trk=ShapeStaticTrackerV3(1.03)
for seed in (72101,72109,72219,72210):
 set_seed(env,seed); env.reset(); x,y,yaw=locked_xy_yaw(seed); apply_lock(env,x,y,yaw)
 obs=env._get_observations(force_update=True); trk.reset(); cz0=float(np.asarray(obs['cube_pos'])[2])
 pred=None; hold=0; acts=[]; latched=False; trig=None
 for t in range(MAX_STEPS):
  img=dual_img(obs); st=np.concatenate([get_state(obs),trk.estimate(get_image(obs),obs['robot0_eef_pos'])])
  sn=(st-norm['state_mean'])/norm['state_std']
  with torch.no_grad():
   im=torch.from_numpy(img).float().unsqueeze(0).to(dev); sv=torch.from_numpy(sn.astype(np.float32)).unsqueeze(0).to(dev)
   pred,_=m(im,sv,training=False)
  pred=pred[0].cpu().numpy()
  a=np.asarray(pred[0]*norm['act_std']+norm['act_mean'],np.float32); a[:6]=np.clip(a[:6],-1,1); a[6]=np.clip(a[6],-1,1)
  g2c=np.asarray(obs['gripper_to_cube_pos'],float)
  if not latched and np.linalg.norm(g2c[:2])<0.022 and abs(g2c[2])<0.020: latched=True; trig=t+1
  if latched: a[6]=1.0
  lift=cube_lift(obs,cz0)
  if latched and t+1>=trig and t+1<=trig+15:
   acts.append((t+1-trig,round(float(np.abs(a[:3]).sum()),4),round(float(a[2]),3),round(lift,4)))
  obs,_,_,_=env.step(a); lift=cube_lift(obs,cz0); succ,hold=is_success(obs,cz0,hold)
  if succ: break
 print('===',seed,'trig',trig,'success',succ,'final_lift',round(lift,3))
 print('  (since_latch, |a[:3]|sum, a[2], lift):',acts[:15])
env.close()
