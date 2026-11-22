import os,sys,numpy as np,math
os.environ['MUJOCO_GL']='egl'
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'): os.environ[k]='1'
sys.path.insert(0,'/personal/wy/13_PJ7_Lift_ACT/final_submission/03_代码与复现/scripts_v4xx')
sys.path.insert(0,'/personal/wy/13_PJ7_Lift_ACT/scripts')
from common import set_seed,get_state
from ext_lift_shape_env import make_shape
from ext_eval_lift_shape_locked import locked_xy_yaw,apply_lock
env=make_shape('rect'); env.reset()
for s in [72101,72102]:
 set_seed(env,s); env.reset(); x,y,yaw=locked_xy_yaw(s); apply_lock(env,x,y,yaw)
 obs=env._get_observations(force_update=True)
 q0=np.asarray(obs['robot0_eef_quat'],dtype=float)
 print('seed',s,'quat0',np.round(q0,3))
 for val in [0.2,-0.2,0.5,-0.5]:
  set_seed(env,s); env.reset(); apply_lock(env,x,y,yaw); obs=env._get_observations(force_update=True)
  a=np.zeros(7,dtype=np.float32); a[5]=val
  for t in range(10): obs,_,_,_=env.step(a)
  q=np.asarray(obs['robot0_eef_quat'],dtype=float)
  # yaw from quaternion (world z)
  yy=math.atan2(2*(q[3]*q[2]+q[0]*q[1]),1-2*(q[1]**2+q[2]**2))
  yy0=math.atan2(2*(q0[3]*q0[2]+q0[0]*q0[1]),1-2*(q0[1]**2+q0[2]**2))
  print('  a5',val,'yaw_delta_deg',round(math.degrees(yy-yy0),1))
env.close()
