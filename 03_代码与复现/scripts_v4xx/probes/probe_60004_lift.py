import numpy as np
import handover_v18 as h

env = h.make_env(60004)
obs = env.reset()
sim = env.sim
h.DELIVER_OFF = 0.025

# 1. grasp0
a_, hh, _ = h.hammer_axis(sim)
pt = hh + h.GRASP_OFF * a_
obs, _ = h.servo(env, obs, 0, pt + np.array([0, 0, 0.075]), -1.0, -1.0, max_steps=90)
obs, _ = h.servo(env, obs, 0, pt + np.array([0, 0, 0.002]), -1.0, -1.0, max_steps=70, tol=0.004)
obs = h.hold(env, obs, 1.0, -1.0, 32)
obs, _ = h.servo(env, obs, 0, h.eef(obs, 0) + np.array([0, 0, 0.10]), 1.0, -1.0, max_steps=80, mss=0.008)
obs, fl, ok_al = h.align_flip(env, obs, verbose=False)
obs, ok_home, _ = h.servo_pose(env, obs, 1, h.HOME1, -1.0, 1.0, max_steps=120, tol=0.010,
                               mss=0.012, other_target=h.eef(obs, 0), use_axis=False)

yaw_dir = int(fl.get("flip_dir", 0))
obs, ok_hi, _ = h.deliver(env, obs, h.STAGE_HI, cycles=35, steps=10, hold_other=h.eef(obs, 1),
                          verbose=False, off=h.DELIVER_OFF, yaw_dir=yaw_dir,
                          pos_gain=0.85, mss=0.010, rot_clip=0.20, tol=0.020, align=True)
obs, okd, tail = h.deliver(env, obs, h.STAGE_TAIL, cycles=30, steps=8, hold_other=h.eef(obs, 1),
                           verbose=False, off=h.DELIVER_OFF, yaw_dir=yaw_dir,
                           pos_gain=0.60, mss=0.006, rot_clip=0.0, tol=0.020, align=False)

aa, hh, _ = h.hammer_axis(sim)
tail_now = hh + h.DELIVER_OFF * aa
above = tail_now + np.array([0.0, 0.0, h.PAD_DZ + 0.065])
obs, okA, _ = h.servo_pose(env, obs, 1, above, -1.0, 1.0, max_steps=90, tol=0.008,
                           mss=0.010, other_target=h.eef(obs, 0), use_axis=False)
pad = tail_now + np.array([0.0, 0.0, h.PAD_DZ])
obs, okB, _ = h.servo_pose(env, obs, 1, pad, -1.0, 1.0, max_steps=70, tol=0.006,
                           mss=0.005, other_target=h.eef(obs, 0), use_axis=False)
obs = h.hold(env, obs, 1.0, 1.0, 40)
print("After close1:", env._get_task_info(), "g1=", h.grip(obs, 1))

obs = h.hold(env, obs, -1.0, 1.0, 35)
print("After release0:", env._get_task_info(), "g1=", h.grip(obs, 1))

tgt0 = h.eef(obs, 0) + np.array([0.16, 0.0, 0.12])
obs, _ = h.servo(env, obs, 0, tgt0, -1.0, 1.0, max_steps=90, mss=0.010, other_target=h.eef(obs, 1))
print("After retract0:", env._get_task_info(), "g1=", h.grip(obs, 1))

tgt1 = h.eef(obs, 1) + np.array([0, 0, 0.16])
for step in range(30):
    cur1 = h.eef(obs, 1)
    err = tgt1 - cur1
    if np.linalg.norm(err) < 0.006: break
    a = np.zeros(14)
    a[7:10] = np.clip(h.base_map(1, h._delta(err, 0.008)) / h.GAIN, -1, 1)
    a[13] = 1.0
    a[6] = -1.0
    obs, _ = h.step_safe(env, a)
    if step % 5 == 0:
        ti = env._get_task_info()
        print(f"lift step {step}: ti={ti}, g1={h.grip(obs, 1):.4f}, eef1_z={cur1[2]:.3f}")

print("FINAL:", env._check_success(), env._get_task_info())
env.close()
