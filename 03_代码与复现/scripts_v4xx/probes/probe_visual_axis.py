import os,sys,json,math
import numpy as np
os.environ['MUJOCO_GL']='egl'
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'): os.environ[k]='1'
sys.path.insert(0,'/personal/wy/13_PJ7_Lift_ACT/final_submission/03_代码与复现/scripts_v4xx')
sys.path.insert(0,'/personal/wy/13_PJ7_Lift_ACT/scripts')
from common import set_seed
from ext_lift_shape_env import make_shape
from ext_eval_lift_shape_locked import locked_xy_yaw,apply_lock
env=make_shape('rect'); env.reset()

def visual_axis(im):
    a=np.asarray(im,dtype=np.int16)
    r,g,b=a[...,0],a[...,1],a[...,2]
    mask=(r>55)&(r>g+25)&(r>b+15)&(g<170)
    ys,xs=np.nonzero(mask)
    if len(xs)<8: return None
    pts=np.stack([xs.astype(float),ys.astype(float)],axis=1)
    c=pts.mean(axis=0); X=pts-c
    cov=X.T@X/len(X)
    ev,evec=np.linalg.eigh(cov)
    v=evec[:,np.argmax(ev)]
    return abs(v[0]), len(xs), math.degrees(math.atan2(-v[1],v[0]))

rows=[]
for s in range(72100,72130):
    set_seed(env,s); env.reset(); x,y,yaw=locked_xy_yaw(s); apply_lock(env,x,y,yaw)
    obs=env._get_observations(force_update=True)
    va=visual_axis(obs['agentview_image']); vw=visual_axis(obs['robot0_eye_in_hand_image'])
    rows.append((s,round(math.cos(yaw),2),None if va is None else round(va[0],2),None if vw is None else round(vw[0],2),None if va is None else va[1]))
env.close()
old=json.load(open('shape_gripfb_oldband_rect.json',encoding='utf-8'))['rollouts']
ok={r['seed']:r['success'] for r in old}
for s,c,av,wv,n in rows:
    print(s,'cos(yaw)',c,'|axis_x| av',av,'wrist',wv,'px',n,'OK' if ok[s] else 'XX')
json.dump([{'seed':s,'cos':c,'vis_axx':a,'wrist_axx':w,'px':n,'ok':ok[s]} for s,c,a,w,n in rows],open('/d/机器学习/_audit_1123/visual_axis_probe.json','w'),indent=2)
