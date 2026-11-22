import robosuite as suite
import numpy as np

env = suite.make(env_name="TwoArmHandover", robots=["Panda", "Panda"],
                 has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False)
obs = env.reset()

sim = env.sim
idx = np.asarray(env.robots[0]._ref_joint_pos_indexes)
print("Arm 0 joint names & limits:")
for k, adr in enumerate(idx):
    jid = int(np.where(sim.model.jnt_qposadr == adr)[0][0])
    name = sim.model.joint_id2name(jid)
    lo, hi = sim.model.jnt_range[jid]
    q = sim.data.qpos[adr]
    print(f"  [{k}] {name:20s}: q={q:+.3f}, range=[{lo:+.3f}, {hi:+.3f}]")

# Let's test rotating around world Z axis for Arm 0
print("\nTesting rot_z on Arm 0:")
for step in range(5):
    a = np.zeros(14)
    a[5] = 0.5
    obs, _, _, _ = env.step(a)
    q_all = [sim.data.qpos[adr] for adr in idx]
    print(f"  step {step}: q = {[round(x, 3) for x in q_all]}")

env.close()
