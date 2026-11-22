import numpy as np
import robosuite as suite
import handover_v18 as h

env = h.make_env(60002)
obs = env.reset()
sim = env.sim

def get_h():
    ti = env._get_task_info()
    hpos = sim.data.geom_xpos[sim.model.geom_name2id("hammer_head")]
    hdl = sim.data.geom_xpos[sim.model.geom_name2id("hammer_handle")]
    return f"head_z={hpos[2]:.3f}, hdl_z={hdl[2]:.3f}, a0={ti[0]}, a1={ti[1]}, h_rel={ti[2]-ti[3]:.3f}"

print("0. reset:", get_h())

# 1. grasp0
a_, hh, _ = h.hammer_axis(sim)
pt = hh + h.GRASP_OFF * a_
obs, _ = h.servo(env, obs, 0, pt + np.array([0, 0, 0.075]), -1.0, -1.0, max_steps=90)
obs, _ = h.servo(env, obs, 0, pt + np.array([0, 0, 0.002]), -1.0, -1.0, max_steps=70, tol=0.004)
obs = h.hold(env, obs, 1.0, -1.0, 32)
print("1. grasp0:", get_h())

# 2. lift
obs, _ = h.servo(env, obs, 0, h.eef(obs, 0) + np.array([0, 0, 0.10]), 1.0, -1.0, max_steps=80, mss=0.008)
print("2. lift0:", get_h())

# 2b. flip
obs, fl, ok_al = h.align_flip(env, obs, verbose=False)
print("2b. flip:", get_h())

# 3. home1
obs, ok_home, _ = h.servo_pose(env, obs, 1, h.HOME1, -1.0, 1.0, max_steps=120, tol=0.010,
                               mss=0.012, other_target=h.eef(obs, 0), use_axis=False)
print("3. home1:", get_h())

# 4. stage
yaw_dir = int(fl.get("flip_dir", 0))
obs, ok_hi, _ = h.deliver(env, obs, h.STAGE_HI, cycles=35, steps=10, hold_other=h.eef(obs, 1),
                          verbose=False, off=h.DELIVER_OFF, yaw_dir=yaw_dir,
                          pos_gain=0.85, mss=0.010, rot_clip=0.20, tol=0.020, align=True)
print("4a. stage_hi:", get_h())

obs, okd, tail = h.deliver(env, obs, h.STAGE_TAIL, cycles=30, steps=8, hold_other=h.eef(obs, 1),
                           verbose=False, off=h.DELIVER_OFF, yaw_dir=yaw_dir,
                           pos_gain=0.60, mss=0.006, rot_clip=0.0, tol=0.020, align=False)
print("4b. stage_tail:", get_h())

# 5. arm1 approach & grasp
aa, hh, _ = h.hammer_axis(sim)
tail_now = hh + h.DELIVER_OFF * aa
above = tail_now + np.array([0.0, 0.0, h.PAD_DZ + 0.065])
obs, okA, _ = h.servo_pose(env, obs, 1, above, -1.0, 1.0, max_steps=90, tol=0.008,
                           mss=0.010, other_target=h.eef(obs, 0), use_axis=False)
print("5a. above1:", get_h())

aa, hh, _ = h.hammer_axis(sim)
tail_now = hh + h.DELIVER_OFF * aa
pad = tail_now + np.array([0.0, 0.0, h.PAD_DZ])
obs, okB, _ = h.servo_pose(env, obs, 1, pad, -1.0, 1.0, max_steps=70, tol=0.006,
                           mss=0.005, other_target=h.eef(obs, 0), use_axis=False)
print("5b. pad1:", get_h())

obs = h.hold(env, obs, 1.0, 1.0, 40)
print("5c. close1:", get_h(), "g1=", h.grip(obs, 1))

# 6. release & lift
obs = h.hold(env, obs, -1.0, 1.0, 35)
print("6a. release0:", get_h())

# Retract SIDEWAYS (+x) and UP (+z) so we do not collide with hammer along y-axis!
tgt0 = h.eef(obs, 0) + np.array([0.16, 0.0, 0.12])
obs, _ = h.servo(env, obs, 0, tgt0, -1.0, 1.0, max_steps=90, mss=0.010, other_target=h.eef(obs, 1))
print("6b. retract0:", get_h())

obs, _ = h.servo(env, obs, 1, h.eef(obs, 1) + np.array([0, 0, 0.16]), 1.0, -1.0, max_steps=90, mss=0.008)
print("6c. lift1:", get_h(), "success=", env._check_success())

env.close()
