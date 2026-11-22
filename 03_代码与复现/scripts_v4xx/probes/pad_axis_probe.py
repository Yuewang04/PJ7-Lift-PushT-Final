"""Probe: which eef axis is the finger-closing axis, and where is the handle at reset?

v18 yawed the wrist so that R[:,0] of the eef pointed across the handle, but the
grip then closed EMPTY (g0 = 0.0012 = fully shut), so the assumed pad axis is
probably R[:,1] instead.  Measure both at reset (known fact: pads open along
world x) and the handle axis for the x-aligned seeds.
"""
import importlib.util, numpy as np, math
spec = importlib.util.spec_from_file_location('h18', 'scripts_v454/handover_v18.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

for seed in (60011, 60022, 60009):
    env = m.make_env(seed); obs = env.reset()
    R = m.quat_to_mat(obs["robot0_eef_quat"])
    a, h, hd = m.hammer_axis(env.sim)
    print("seed", seed)
    print("   R[:,0] =", np.round(R[:, 0], 3).tolist(), " R[:,1] =", np.round(R[:, 1], 3).tolist(),
          " R[:,2] =", np.round(R[:, 2], 3).tolist())
    print("   eef0  =", np.round(m.eef(obs, 0), 3).tolist(), " handle =", np.round(h, 3).tolist(),
          " head =", np.round(hd, 3).tolist(), " axis =", np.round(a, 3).tolist())
    print("   pad gap geom x: robot0_gripper_qpos =", np.round(obs["robot0_gripper_qpos"], 4).tolist())
    # where do the finger bodies actually sit?
    sim = env.sim
    for nm in ("robot0_rightfinger", "robot0_leftfinger"):
        try: print("   ", nm, np.round(m.geom(sim, nm), 3).tolist())
        except Exception as e: print("   ", nm, "n/a")
    env.close()
