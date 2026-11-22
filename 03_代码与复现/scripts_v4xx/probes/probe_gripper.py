import os, sys, numpy as np
os.environ['MUJOCO_GL']='egl'
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'): os.environ[k]='1'
sys.path.insert(0,'/personal/wy/13_PJ7_Lift_ACT/final_submission/03_代码与复现/scripts_v4xx')
sys.path.insert(0,'/personal/wy/13_PJ7_Lift_ACT/scripts')
from common import set_seed
from ext_lift_shape_env import make_shape
env=make_shape('rect')
for sign in (1.0,-1.0):
    set_seed(env,72101); env.reset()
    a=np.zeros(7,dtype=np.float32); a[6]=sign
    widths=[]
    for t in range(30):
        obs,_,_,_=env.step(a)
        widths.append(round(float(np.sum(np.abs(obs['robot0_gripper_qpos']))),4))
    print('sign',sign,'initial',0.0417,'final',widths[-1],'trace',widths[::5],flush=True)
env.close()
