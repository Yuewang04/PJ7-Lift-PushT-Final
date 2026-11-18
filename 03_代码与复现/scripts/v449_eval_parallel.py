"""v449 (Lift) 并行评测: 多 ckpt/多状态估计器/多 seed 一次跑完。

判定口径与 scripts/common.py 完全一致 (LIFT_MARGIN=0.10, HOLD_STEPS=10, MAX_STEPS=250),
不读任何物体状态做决策; 每个 worker 独立建环境, 单线程避免 CPU 超订。
"""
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
from common import (ACT_DIR, CAM_SIZE, CHUNK_LEN, EVAL_DIR, HOLD_STEPS,  # noqa: E402
                    LIFT_MARGIN, MAX_STEPS, cube_lift, get_image, get_state_by_mode,
                    grasp_dist, is_success, make_env, mode_of_config,
                    reset_all_trackers, set_seed)
import v449_common_ext as ext  # noqa: E402


def load_ckpt(path, device):
    ck = torch.load(path, map_location=device, weights_only=False)
    cfg = ck["config"]
    nch = int(cfg.get("img_channels", 6 if cfg.get("hist", 1) != 1 else 3))
    model = ACT(cfg["state_dim"], cfg["act_dim"], chunk_len=cfg["chunk_len"],
                img_channels=nch).to(device)
    model.load_state_dict(ck["model"])
    model.eval()
    norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}
    return model, norm, cfg, nch


def classify_fail(max_lift, max_hold, final_gwidth, final_gdist, success):
    if success:
        return "success"
    if max_lift < 0.03:
        return "抓空/未抓取" if final_gwidth > 0.05 else "未抬起"
    if max_lift < LIFT_MARGIN:
        return "抬升不足"
    if max_hold >= 3:
        return "滑落/保持失败"
    return "抬起但未稳定保持"


def chw(img):
    return np.ascontiguousarray(img.transpose(2, 0, 1)).astype(np.float32) / 255.0


def rollout(env, model, norm, device, seed, tracker, replan, stable_n, nch, hist):
    from common import reset_all_trackers as _rst
    set_seed(env, seed)
    obs = env.reset()
    _rst()
    ext.reset_call2()
    ext.set_stable_n(stable_n)
    cube0_z = float(np.asarray(obs["cube_pos"])[2])

    pred = None
    hold = 0
    max_hold = 0
    max_lift = 0.0
    success = False
    steps = 0
    prev = None
    trace = []

    for t in range(MAX_STEPS):
        cur = chw(get_image(obs))
        if nch == 3:
            inp = cur
        elif hist == 2:
            inp = np.concatenate([prev if prev is not None else cur, cur], 0)
        else:
            inp = np.concatenate([cur, cur], 0)
        prev = cur

        if tracker in ("call2", "call2s"):
            st = ext.call2_state(obs)
        elif tracker == "vis3d":
            st = get_state_by_mode(obs, "vis3d")
        else:
            st = get_state_by_mode(obs, "call")

        if t % replan == 0:
            st_n = (st - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                img_t = torch.from_numpy(inp).float().unsqueeze(0).to(device)
                st_t = torch.from_numpy(np.asarray(st_n, dtype=np.float32)).unsqueeze(0).to(device)
                pred, _ = model(img_t, st_t, training=False)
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
                                  obs["robot0_gripper_qpos"])))), 4),
                              latched=bool(ext._TRACKER.latched is not None),
                              n_release=int(ext._TRACKER.n_release)))
        if success:
            break

    gwidth = float(np.sum(np.abs(np.asarray(obs["robot0_gripper_qpos"]))))
    gdist = grasp_dist(obs)
    return dict(seed=seed, success=bool(success), steps=steps,
                max_lift=round(max_lift, 4),
                max_hold=max_hold,
                final_gripper_width=round(gwidth, 4),
                final_grasp_dist=round(gdist, 4),
                failure=classify_fail(max_lift, max_hold, gwidth, gdist, success),
                n_release=int(ext._TRACKER.n_release),
                latched_at=ext._TRACKER.latch_step,
                trace=trace)


def worker(job):
    cfg = job
    try:
        device = torch.device("cpu")
        model, norm, ckcfg, nch = load_ckpt(cfg["ckpt"], device)
        hist = int(cfg.get("hist", ckcfg.get("hist", 1)))
        env = make_env()
        rows = []
        for seed in cfg["seeds"]:
            rows.append(rollout(env, model, norm, device, seed, cfg["tracker"],
                                cfg["replan"], cfg.get("stable_n", 3), nch, hist))
        env.close()
        n_ok = sum(r["success"] for r in rows)
        return dict(name=cfg["name"], rows=rows,
                    summary=dict(n_episodes=len(rows), n_success=n_ok,
                                 success_rate=n_ok / len(rows),
                                 mean_max_lift=float(np.mean([r["max_lift"] for r in rows])),
                                 mean_steps=float(np.mean([r["steps"] for r in rows if r["success"]]))
                                 if n_ok else None,
                                 failure_counts={k: sum(1 for r in rows if r["failure"] == k)
                                                 for k in sorted({r["failure"] for r in rows})},
                                 ckpt=cfg["ckpt"], tracker=cfg["tracker"],
                                 nch=nch, replan=cfg["replan"],
                                 stable_n=cfg.get("stable_n", 3)))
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
    out = dict(config=dict(source=args.configs, workers=args.workers,
                           lift_margin=LIFT_MARGIN, hold_steps=HOLD_STEPS,
                           max_steps=MAX_STEPS, chunk_len=CHUNK_LEN, cam_size=CAM_SIZE),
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
        keys = ["method", "seed", "success", "steps", "max_lift", "max_hold",
                "final_gripper_width", "final_grasp_dist", "failure", "n_release",
                "latched_at"]
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(out["rollouts"])
    print(f"[done] {round(time.time()-t0,1)}s -> {path}")
    for k, v in out["summaries"].items():
        print(f"  {k:28s} {v.get('n_success')}/{v.get('n_episodes')} "
              f"lift={v.get('mean_max_lift', 0):.3f} {v.get('failure_counts', '')}")


if __name__ == "__main__":
    main()
