"""Probe: does raising the OSC stiffness (kp 150 -> 300) fix the payload sag?

Measured on 60002/60017: at full +y extension the arm cannot hold the hammer,
eef z sags ~8 cm below target, the hammer drags on the table and the pads get
pried open (g0 0.035 -> 0.053).  If that is a stiffness/feed-forward issue rather
than a kinematics issue, kp = kp_max = 300 should remove the sag.
"""
import importlib.util, numpy as np, sys

spec = importlib.util.spec_from_file_location('h21', 'scripts_v454/handover_v21.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

KP = float(sys.argv[1]) if len(sys.argv) > 1 else 300.0
seeds = [int(x) for x in (sys.argv[2] if len(sys.argv) > 2 else "60002,60017,60009").split(",")]

_orig = m.make_env


def patched(seed=60000):
    env = _orig(seed)
    for r in env.robots:
        for name, c in r.part_controllers.items():
            if name.endswith("gripper"):
                continue
            c.kp = np.full(len(c.kp), KP)
    return env


m.make_env = patched
print("kp =", KP)
rows = []
for s in seeds:
    r = m.test_handover(s, 0.10, True)
    rows.append(r)
    print("SEED %d succ=%s hold=%s stage=%s prof=%s stage_err=%s g0=%s g1=%s h_rel=%s lost=%s" % (
        s, r.get("success"), r.get("success_hold"), r.get("stage"), r.get("profile"),
        r.get("stage_err"), r.get("g0"), r.get("g1"), r.get("h_rel"), r.get("lost_at")), flush=True)
print("SUMMARY %d/%d" % (sum(1 for r in rows if r.get("success")), len(rows)))
