"""v450 并行评测 (cal3)。判定口径与 common.py 完全一致, 不读物体状态做决策。"""
import argparse
import csv
import json
import os
import sys
import time
import traceback
from multiprocessing import Pool

os.environ.setdefault("MUJOCO_GL", "egl")
for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS",
           "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np  # noqa: E402
import torch  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from act_model import ACT  # noqa: E402
from common import (CAM_SIZE, CHUNK_LEN, EVAL_DIR, HOLD_STEPS, LIFT_MARGIN,  # noqa: E402
                    MAX_STEPS, cube_lift, get_image, grasp_dist, is_success,
                    make_env, reset_all_trackers, set_seed)
import v450_cal2 as c3  # noqa: E402
from v449_eval_parallel import classify_fail, load_ckpt  # noqa: E402


def chw(img):
    return np.ascontiguousarray(img.transpose(2, 0, 1)).astype(np.float32) / 255.0


def rollout(env, model, norm, device, seed, replan):
    set_seed(env, seed)
    obs = env.reset()
    reset_all_trackers()
    c3.reset_cal3()
    cube0_z = float(np.asarray(obs["cube_pos"])[2])
    pred = None
    hold = max_hold = 0
    max_lift = 0.0
    success = False
    steps = 0
    trace = []
    for t in range(MAX_STEPS):
        img = chw(get_image(obs))
        st = c3.cal3_state(obs)
        if t % replan == 0:
            st_n = (st - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                im = torch.from_numpy(img).float().unsqueeze(0).to(device)
                sv = torch.from_numpy(np.asarray(st_n, dtype=np.float32)).unsqueeze(0).to(device)
                pred, _ = model(im, sv, training=False)
            pred = pred[0].cpu().numpy()
        a = pred[t % replan] * norm["act_std"] + norm["act_mean"]
        a = np.asarray(a, dtype=np.float32)
        a[:6] = np.clip(a[:6], -1.0, 1.0)
        a[6] = np.clip(a[6], -1.0, 1.0)
        obs, rew, done, info = env.step(a)
        steps = t + 1
        lift = cube_lift(obs, cube0_z)
        max_lift = max(max_lift, lift)
        success, hold = is_success(obs, cube0_z, hold)
        max_hold = max(max_hold, hold)
        if t % 25 == 0:
            trace.append(dict(t=t, lift=round(lift, 4),
                              gw=round(float(np.sum(np.abs(np.asarray(
                                  obs["robot0_gripper_qpos"])))), 4)))
        if success:
            break
    gwidth = float(np.sum(np.abs(np.asarray(obs["robot0_gripper_qpos"]))))
    gdist = grasp_dist(obs)
    return dict(seed=seed, success=bool(success), steps=steps,
                max_lift=round(max_lift, 4), max_hold=max_hold,
                final_gripper_width=round(gwidth, 4),
                final_grasp_dist=round(gdist, 4),
                failure=classify_fail(max_lift, max_hold, gwidth, gdist, success),
                trace=trace)


def worker(cfg):
    try:
        device = torch.device("cpu")
        model, norm, ckcfg, nch = load_ckpt(cfg["ckpt"], device)
        env = make_env()
        rows = [rollout(env, model, norm, device, s, cfg.get("replan", 1))
                for s in cfg["seeds"]]
        env.close()
        n_ok = sum(r["success"] for r in rows)
        return dict(name=cfg["name"], rows=rows,
                    summary=dict(n_episodes=len(rows), n_success=n_ok,
                                 success_rate=n_ok / len(rows),
                                 mean_max_lift=float(np.mean([r["max_lift"] for r in rows])),
                                 mean_steps=(float(np.mean([r["steps"] for r in rows if r["success"]]))
                                             if n_ok else None),
                                 failure_counts={k: sum(1 for r in rows if r["failure"] == k)
                                                 for k in sorted({r["failure"] for r in rows})},
                                 ckpt=cfg["ckpt"], tracker="cal3",
                                 replan=cfg.get("replan", 1)))
    except Exception:
        traceback.print_exc()
        return dict(name=cfg["name"], rows=[], summary=dict(error=traceback.format_exc()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--configs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    cfgs = json.load(open(args.configs))
    os.makedirs(EVAL_DIR, exist_ok=True)
    t0 = time.time()
    with Pool(args.workers) as pool:
        results = pool.map(worker, cfgs)
    out = dict(config=dict(source=args.configs, lift_margin=LIFT_MARGIN,
                           hold_steps=HOLD_STEPS, max_steps=MAX_STEPS,
                           chunk_len=CHUNK_LEN, cam_size=CAM_SIZE),
               summaries={}, rollouts=[], elapsed_sec=round(time.time() - t0, 1))
    for r in results:
        out["summaries"][r["name"]] = r["summary"]
        for row in r["rows"]:
            row["method"] = r["name"]
        out["rollouts"].extend(r["rows"])
    path = os.path.join(EVAL_DIR, args.out)
    with open(path, "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    with open(path.replace(".json", ".csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["method", "seed", "success", "steps", "max_lift",
                                          "max_hold", "final_gripper_width",
                                          "final_grasp_dist", "failure"],
                           extrasaction="ignore")
        w.writeheader()
        w.writerows(out["rollouts"])
    print(f"[done] {round(time.time()-t0,1)}s -> {path}")
    for k, v in out["summaries"].items():
        print(f"  {k:24s} {v.get('n_success')}/{v.get('n_episodes')} "
              f"lift={v.get('mean_max_lift', 0):.3f} {v.get('failure_counts', '')}")


if __name__ == "__main__":
    main()
