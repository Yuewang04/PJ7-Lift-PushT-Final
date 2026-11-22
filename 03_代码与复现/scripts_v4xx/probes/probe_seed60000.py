import math
import numpy as np
import robosuite as suite
import handover_v17 as h

env = h.make_env(60000)
obs = env.reset()
sim = env.sim

# do grasp0 and lift
a_, hh, _ = h.hammer_axis(sim)
pt = hh + h.GRASP_OFF * a_
obs, _ = h.servo(env, obs, 0, pt + np.array([0, 0, 0.075]), -1.0, -1.0, max_steps=90)
obs, _ = h.servo(env, obs, 0, pt + np.array([0, 0, 0.002]), -1.0, -1.0, max_steps=70, tol=0.004)
obs = h.hold(env, obs, 1.0, -1.0, 32)
obs, _ = h.servo(env, obs, 0, h.eef(obs, 0) + np.array([0, 0, 0.10]), 1.0, -1.0, max_steps=80, mss=0.008)

q6, s6 = h.wrist6(env, 0)
a_, _, _ = h.hammer_axis(sim)
phi_a = math.atan2(a_[1], a_[0])
phi_t = math.atan2(h.AXIS_T[1], h.AXIS_T[0])
d = (phi_t - phi_a + math.pi) % (2.0 * math.pi) - math.pi
print(f"After lift: q6={q6:.3f}, slack6={s6:.3f}, axis={np.round(a_, 3)}, d={d:.3f} rad ({math.degrees(d):.1f} deg)")

# Test rotating with positive vs negative wz
for test_dir in [+0.4, -0.4]:
    env_clone = h.make_env(60000)
    # just test 10 steps of test_dir
    pass
env.close()
