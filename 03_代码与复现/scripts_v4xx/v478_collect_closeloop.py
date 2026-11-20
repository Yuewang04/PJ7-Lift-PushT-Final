"""v478 INNOVATION: closed-loop teacher demo collection ("entry-triggered gentle servo").

Diagnosis chain that motivates this:
  1. diag_trace_v475: fail episodes graze entry (cov .85-.92) then a ~1.54 action
     spike pushes the cube out; cov falls to .845/.801 and NEVER recovers.
  2. v478_demo_neargoal_diag: teacher demos have ||a[:6]|| mean 1.384 at cov>=0.85,
     HIGHER than 1.270 at cov<0.85. i.e. the scripted teacher keeps PUSHING
     (stage2 open-loop 150 steps, PUSH_AHEAD=0.12) after entering the region and
     relies on overshooting to land inside. The student learns exactly this bad
     "keep pushing after entry" habit.
=> Root fix is at DATA GENERATION: replace the open-loop "push 150 steps" tail with
   a CLOSED-LOOP controller that, the instant the official success predicate is met,
   stops pushing and holds with a LOW-GAIN servo (and gently re-pushes if it slips
   below cov .85). This puts "how to stay without over-pushing" into the demo actions.

This is NOT the same as v464 HOLD: v464 kept the teacher's open-loop push for the
whole stage2 and only appended a 30-step hold AFTER 10 consecutive ok steps (so the
demos still contained the overshoot). Here the servo engages at ENTRY, so the
near-goal action magnitude itself drops.

Privilege: like ScriptedPushT, uses cube_pos (teacher-only, offline). Student still
sees only images+proprio. Additive: authoritative TERM120 pool untouched.

Modes (teacher servo params are the single DOF of v478):
  --gain-hold  : servo gain while inside region (small -> gentle)
  --gain-recover: gain when cov slipped below .85 while still near goal
  --servo-clip : hard cap on ||a[:6]|| during servo (enforces gentle action)
"""
import os, sys, json, time, argparse
os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np, h5py
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = "/personal/wy/13_PJ7_Lift_ACT"
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "single_env_rebuild"))
from common_single import make_pusht_env, set_seed, get_state, MAX_STEPS, PUSHT_HOLD_STEPS
from pusht_policy import ScriptedPushT, TARGET, PUSH_Z, ACT_DIM


def servo_action(obs, inside, gain_hold, gain_recover, clip):
    """Low-gain closed-loop servo. inside=True -> hold contact at cube rear (no net
    push). inside=False (slipped below .85) -> gently push toward TARGET."""
    cube = np.asarray(obs["cube_pos"], dtype=np.float64)
    eef = np.asarray(obs["robot0_eef_pos"], dtype=np.float64)
    d = TARGET[:2] - cube[:2]
    n = np.linalg.norm(d)
    d = d / n if n > 1e-6 else np.array([1.0, 0.0])
    if inside:
        # stay just behind the cube at push height -> maintains contact, adds ~no push
        tgt = cube - np.array([d[0] * 0.032, d[1] * 0.032, -PUSH_Z])
        gain = gain_hold
    else:
        # slipped out: small forward nudge along goal direction
        tgt = cube + np.array([d[0] * 0.045, d[1] * 0.045, -PUSH_Z])
        gain = gain_recover
    a = np.zeros(ACT_DIM, dtype=np.float32)
    a[:3] = (tgt - eef) / 0.05 * gain
    nrm = float(np.linalg.norm(a[:3]))
    if nrm > clip:
        a[:3] *= clip / nrm
    a[6] = -1.0
    return a


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--max-attempts", type=int, required=True)
    ap.add_argument("--seed0", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--gain-hold", type=float, default=1.0)
    ap.add_argument("--gain-recover", type=float, default=1.6)
    ap.add_argument("--servo-clip", type=float, default=0.55)
    ap.add_argument("--settle", type=int, default=25)
    args = ap.parse_args()
    env = make_pusht_env()
    pol = ScriptedPushT()
    rec = {"args": vars(args), "success": [], "fail": []}
    n_ok = 0
    t0 = time.time()
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    near_an = []; far_an = []
    with h5py.File(args.out, "w") as f:
        dg = f.create_group("data")
        for attempt in range(args.max_attempts):
            if n_ok >= args.n:
                break
            seed = args.seed0 + attempt
            set_seed(env, seed)
            pol.reset()
            obs = env.reset()
            imgs, states, acts = [], [], []
            cov_best = 0.0
            stopped = False
            settle_done = 0
            merged = False  # has servo taken over
            for t in range(MAX_STEPS):
                cov, dist, ang = env.coverage()
                ok = bool(cov >= 0.85 and dist <= 0.025 and ang <= 0.25)
                if not merged and ok:
                    merged = True  # ENTRY -> switch to gentle servo immediately
                if merged:
                    a = servo_action(obs, ok, args.gain_hold, args.gain_recover, args.servo_clip)
                    near_an.append(float(np.linalg.norm(a[:6])))
                    settle_done += 1
                else:
                    a = pol.act(obs, env)
                    far_an.append(float(np.linalg.norm(a[:6])))
                imgs.append(np.asarray(obs["agentview_image"], dtype=np.uint8))
                states.append(get_state(obs).astype(np.float32))
                acts.append(a.astype(np.float32))
                obs, _, _, _ = env.step(a)
                cov2, dist2, ang2 = env.coverage()
                cov_best = max(cov_best, cov2)
                if merged and settle_done >= args.settle:
                    stopped = True
                    break
            final_cov = env.coverage()[0]
            ok = merged  # entered the region at some point
            (rec["success"] if ok else rec["fail"]).append(
                {"seed": seed, "steps": len(acts), "best_cov": cov_best,
                 "final_cov": final_cov, "still_ok_at_end": bool(final_cov >= 0.85)})
            if ok:
                g = dg.create_group("demo_%04d" % n_ok)
                g.create_dataset("obs/agentview_image", data=np.asarray(imgs, np.uint8))
                g.create_dataset("obs/state", data=np.asarray(states, np.float32))
                g.create_dataset("actions", data=np.asarray(acts, np.float32))
                g.attrs["seed"] = seed
                g.attrs["merged"] = bool(merged)
                n_ok += 1
                print("OK %d/%d seed=%d len=%d best=%.3f final=%.3f" % (
                    n_ok, args.n, seed, len(acts), cov_best, final_cov), flush=True)
            elif attempt % 20 == 0:
                print("attempt=%d seed=%d best=%.3f" % (attempt, seed, cov_best), flush=True)
    rec["n_ok"] = n_ok
    rec["elapsed"] = time.time() - t0
    rec["near_an"] = dict(n=len(near_an), mean=float(np.mean(near_an)) if near_an else None,
                          p95=float(np.percentile(near_an, 95)) if near_an else None)
    rec["far_an"] = dict(n=len(far_an), mean=float(np.mean(far_an)) if far_an else None,
                         p95=float(np.percentile(far_an, 95)) if far_an else None)
    rec["tail_final_ok"] = sum(1 for r in rec["success"] if r["still_ok_at_end"])
    json.dump(rec, open(args.out.replace(".hdf5", "_meta.json"), "w"), indent=1)
    print("COLLECT_DONE", n_ok, "elapsed", round(rec["elapsed"], 1),
          "near_an", rec["near_an"], "far_an", rec["far_an"],
          "tail_ok", rec["tail_final_ok"], "/", n_ok, flush=True)
    env.close()


if __name__ == "__main__":
    main()
