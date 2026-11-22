"""Record a full successful two-arm handover rollout frame-by-frame as demo evidence."""
import json
import numpy as np
import robosuite as suite
import sys
sys.path.insert(0, "/personal/wy/13_PJ7_Lift_ACT/scripts_v454")
import handover_v4 as H


def record(seed=60001, out="/personal/wy/13_PJ7_Lift_ACT/results/ext_handover/demo_trajectory_60001.json"):
    env = H.make_env(seed); obs = env.reset(); sim = env.sim
    traj = []
    def snap(stage):
        ti = env._get_task_info()
        traj.append({"stage": stage,
                     "hammer_pos": [float(x) for x in obs["hammer_pos"]],
                     "arm0_eef": [float(x) for x in H.eef(obs, 0)],
                     "arm1_eef": [float(x) for x in H.eef(obs, 1)],
                     "g0": H.grip(obs, 0), "g1": H.grip(obs, 1),
                     "h_rel": float(ti[2] - ti[3]),
                     "a0_grasp": bool(ti[0]), "a1_handle": bool(ti[1])})
    snap("reset")
    def step_wrap(a, stage, n=1):
        nonlocal obs
        for _ in range(n):
            obs, done = H.step_safe(env, a)
            if done: break
        snap(stage)
    def servo_w(target, arm, gp, ogp, ms, tol=0.006, mss=0.015, stage="servo"):
        nonlocal obs
        for _ in range(ms):
            cur = H.eef(obs, arm); err = np.asarray(target)-cur; d = np.linalg.norm(err)
            if d < tol: break
            sd = err/max(d,1e-6)*min(d,mss)
            a = np.zeros(14); H.set_action(a, arm, sd, gp); a[(1-arm)*7+6] = ogp
            obs, done = H.step_safe(env, a)
            if done: break
        snap(stage)
    # arm0 grasp head
    obs,_=H.servo(env, obs, 0, H.geom(sim,"hammer_head")+np.array([0,0,0.06]), -1,-1,100)
    snap("arm0_approach_head")
    obs,_=H.servo(env, obs, 0, H.geom(sim,"hammer_head")+np.array([0,0,0.003]), -1,-1,60,0.004)
    snap("arm0_descend_head")
    a=np.zeros(14);a[6]=1.0;a[13]=-1.0; step_wrap(a,"arm0_grasp_head",30)
    # lift + move
    obs,_=H.servo(env, obs, 0, H.eef(obs,0)+np.array([0,0,0.10]), 1.0,-1.0,80,0.006,0.008); snap("arm0_lift")
    c=H.eef(obs,0); obs,_=H.servo(env, obs, 0, np.array([c[0],-0.05,c[2]]), 1.0,-1.0,120,0.006,0.008); snap("arm0_to_handover")
    # arm1 grasp handle
    obs,_=H.servo(env, obs, 1, H.geom(sim,"hammer_handle")+np.array([0,0,0.06]), -1,1.0,100); snap("arm1_approach_handle")
    obs,_=H.servo(env, obs, 1, H.geom(sim,"hammer_handle")+np.array([0,0,0.002]), -1,1.0,80,0.004); snap("arm1_descend_handle")
    a=np.zeros(14);a[6]=1.0;a[13]=1.0; step_wrap(a,"dual_grasp",35)
    # arm0 release + retract
    a=np.zeros(14);a[6]=-1.0;a[13]=1.0; step_wrap(a,"arm0_release",25)
    obs,_=H.servo(env, obs, 0, H.eef(obs,0)+np.array([0,-0.08,0.03]), -1,1.0,50); snap("arm0_retract")
    # arm1 lift
    obs,_=H.servo(env, obs, 1, H.eef(obs,1)+np.array([0,0,0.12]), 1.0,-1.0,80,0.006,0.008); snap("arm1_lift")
    success = bool(env._check_success())
    a=np.zeros(14);a[6]=1.0;a[13]=1.0; step_wrap(a,"hold_final",30)
    success_hold = bool(env._check_success())
    env.close()
    meta = {"seed": seed, "success": success, "success_hold": success_hold,
            "n_frames": len(traj), "protocol": "scripted two-arm handover (full successful trajectory)"}
    json.dump({"meta": meta, "trajectory": traj}, open(out,"w"), indent=2)
    print("RECORDED", meta, flush=True)

if __name__ == "__main__":
    record()
