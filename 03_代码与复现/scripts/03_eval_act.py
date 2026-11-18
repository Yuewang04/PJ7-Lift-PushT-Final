"""PJ7 必做③: 闭环 rollout 评测 + 20/50 条示范对照 + oracle 上界。

评测口径全部来自 common.py (预先固定): 抬升 >=0.10m 且夹爪贴近物体且连续保持 10 步;
所有方法共用 TEST_SEEDS 这 20 个固定初态, 测试集不参与调参。
"""
import os
import sys
import csv
import json
import time
import glob
import argparse
import traceback

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (make_env, set_seed, get_state, get_state_by_dim, get_state_by_mode,
                    mode_of_config, reset_all_trackers, get_image, is_success,
                    cube_lift, grasp_dist, TEST_SEEDS, MAX_STEPS, ACT_DIR, EVAL_DIR,
                    LIFT_MARGIN, HOLD_STEPS, STATE_DIM, STATE_DIM_AUG, ACT_DIM,
                    CHUNK_LEN, CAM_SIZE)
from act_model import ACT
from importlib.machinery import SourceFileLoader

_collect = SourceFileLoader("collect", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                   "01_collect_demos.py")).load_module()


def load_model(path, device):
    ck = torch.load(path, map_location=device, weights_only=False)
    cfg = ck["config"]
    model = ACT(cfg["state_dim"], cfg["act_dim"], chunk_len=cfg["chunk_len"]).to(device)
    model.load_state_dict(ck["model"])
    model.eval()
    norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}
    return model, norm, ck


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


def apply_perturb(st, t, kind, level, hist, rng):
    """可控干预: 只扰动 VGE 的 3 维视觉特征, 本体状态与图像保持原样。

    kind = noise(加高斯噪声) / delay(用 k 帧前的估计, 模拟感知延迟) /
           zero(置零, 剥夺目标信息但保留输入维度) / none
    """
    if kind == "none" or kind is None or len(st) < 19:
        return st          # 只有 19 维的 aug/vis 模式才有增广特征可扰动
    out = st.copy()
    v = out[16:19]
    if kind == "noise":
        v = v + rng.normal(0.0, level, size=3).astype(np.float32)
    elif kind == "delay":
        k = int(level)
        v = hist[max(0, t - k)][16:19].copy() if hist else v
    elif kind == "zero":
        v = np.zeros(3, dtype=np.float32)
    out[16:19] = v
    return out


def run_policy(env, policy_kind, model, norm, device, seed, save_frames=False,
               trace=False, replan_every=32, state_mode="base", perturb=None):
    """返回单个 episode 的完整记录。"""
    set_seed(env, seed)
    obs = env.reset()
    reset_all_trackers()         # 每个 episode 清空所有带状态的视觉估计器(vis3d / cal)
    cube0_z = float(np.asarray(obs["cube_pos"])[2])
    oracle = _collect.ScriptedLift(verbose=False)
    oracle.reset(np.asarray(obs["cube_pos"]))

    pred = None
    hold = 0
    max_hold = 0
    max_lift = 0.0
    official = False
    success = False
    steps = 0
    frames = []
    hist = []
    pkind = (perturb or {}).get("kind", "none")
    plevel = (perturb or {}).get("level", 0)
    prng = np.random.default_rng(int(seed) + 777)

    for t in range(MAX_STEPS):
        img = get_image(obs)
        st_raw = get_state_by_mode(obs, state_mode)
        hist.append(st_raw.copy())
        st = apply_perturb(st_raw, t, pkind, plevel, hist, prng)
        if save_frames and (t % 20 == 0 or t < 3):
            from PIL import Image
            frames.append((t, Image.fromarray(np.ascontiguousarray(img))))

        if policy_kind == "oracle":
            a = oracle.act(obs)
        else:
            # replan_every < chunk_len 即「缩短动作块执行长度」: 更密的闭环重规划
            if t % replan_every == 0:
                st_n = (st - norm["state_mean"]) / norm["state_std"]
                with torch.no_grad():
                    pred = model.predict(img, st_n, device)
            a = pred[t % replan_every] * norm["act_std"] + norm["act_mean"]
            a = np.asarray(a, dtype=np.float32)
            a[:6] = np.clip(a[:6], -1.0, 1.0)
            a[6] = np.clip(a[6], -1.0, 1.0)

        if trace and t % 20 == 0:
            g = float(np.sum(np.abs(np.asarray(obs["robot0_gripper_qpos"]))))
            print(f"      [trace] t={t:3d} eef_z={np.asarray(obs['robot0_eef_pos'])[2]:.3f} "
                  f"cube_z={np.asarray(obs['cube_pos'])[2]:.3f} lift={cube_lift(obs, cube0_z):+.3f} "
                  f"gwidth={g:.3f} gd={grasp_dist(obs):.3f} "
                  f"a_xyz={a[:3].round(2).tolist()} a_grip={a[6]:+.2f} "
                  f"chunk_dz_mean={float(pred[:,2].mean()) if pred is not None else 0:.2f}", flush=True)
        obs, rew, done, info = env.step(a)
        steps = t + 1
        lift = cube_lift(obs, cube0_z)
        max_lift = max(max_lift, lift)
        if hasattr(env, "_check_success") and env._check_success():
            official = True
        success, hold = is_success(obs, cube0_z, hold)
        max_hold = max(max_hold, hold)
        if success:
            break
        if policy_kind == "oracle" and oracle.stage > 3:
            break

    gwidth = float(np.sum(np.abs(np.asarray(obs["robot0_gripper_qpos"]))))
    gdist = grasp_dist(obs)
    rec = dict(seed=seed, policy=policy_kind, success=bool(success),
               steps=steps, max_lift=round(max_lift, 4),
               final_lift=round(cube_lift(obs, cube0_z), 4),
               max_hold=max_hold, official_success=bool(official),
               final_gripper_width=round(gwidth, 4), final_grasp_dist=round(gdist, 4),
               replan_every=replan_every,
               failure=classify_fail(max_lift, max_hold, gwidth, gdist, success))
    return rec, frames


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpts", nargs="*", default=None)
    ap.add_argument("--oracle", action="store_true", default=True)
    ap.add_argument("--no-oracle", dest="oracle", action="store_false")
    ap.add_argument("--seeds", nargs="*", type=int, default=None)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--save-example-frames", action="store_true")
    ap.add_argument("--trace", action="store_true")
    ap.add_argument("--replan-list", nargs="*", type=int, default=[32],
                    help="动作块执行长度(重规划间隔)列表, 如 32 8 1")
    ap.add_argument("--perturb-kind", default="none",
                    choices=["none", "noise", "delay", "zero"],
                    help="可控干预: 只扰动 19 维状态里的 3 维增广特征")
    ap.add_argument("--perturb-level", type=float, default=0.0)
    ap.add_argument("--out-prefix", default="eval_summary",
                    help="输出文件名前缀, 便于把干预实验与主评测分开存")
    args = ap.parse_args()

    os.makedirs(EVAL_DIR, exist_ok=True)
    device = torch.device(args.device if torch.cuda.is_available() else "cpu")
    seeds = args.seeds if args.seeds else TEST_SEEDS
    ckpts = args.ckpts if args.ckpts else sorted(glob.glob(os.path.join(ACT_DIR, "act*_n*_seed*.pt")))
    env = make_env()
    all_rows = []
    summaries = {}
    t0 = time.time()

    jobs = []
    if args.oracle:
        jobs.append(("oracle", None, None, None, 0, "base"))
    for p in ckpts:
        m, n, ck = load_model(p, device)
        mode = mode_of_config(ck["config"])
        prefix = {"base": "ACT_", "aug": "ACT_aug_", "vis": "ACT_vis_",
                  "vis3d": "ACT_v3d_", "cal": "ACT_cal_",
                  "cals": "ACT_cals_", "call": "ACT_call_"}[mode]
        if ck["config"].get("shuffle_vis"):
            prefix = {"vis": "ACT_shuf_", "vis3d": "ACT_v3dshuf_",
                      "cal": "ACT_calshuf_"}.get(mode, prefix)
        for replan in args.replan_list:
            base = f"{prefix}n{ck['config']['n_demos']}"
            label = base if (replan == CHUNK_LEN and len(args.replan_list) == 1) else f"{base}_r{replan}"
            jobs.append((label, m, n, p, replan, mode))

    for label, model, norm, path, replan, mode in jobs:
        if args.perturb_kind != "none" and label != "oracle":
            label = f"{label}_p{args.perturb_kind}{args.perturb_level}"
        rows = []
        print(f"=== {label} ===", flush=True)
        for i, seed in enumerate(seeds):
            kind = "oracle" if label == "oracle" else "act"
            rec, frames = run_policy(env, kind, model, norm, device, seed,
                                     save_frames=args.save_example_frames and i in (0, 1),
                                     trace=args.trace,
                                     replan_every=(replan if replan else CHUNK_LEN),
                                     state_mode=mode,
                                     perturb=dict(kind=args.perturb_kind, level=args.perturb_level))
            rec["method"] = label
            rows.append(rec)
            all_rows.append(rec)
            print(f"  seed={seed} {'OK ' if rec['success'] else 'FAIL'} steps={rec['steps']:3d} "
                  f"max_lift={rec['max_lift']:+.3f} max_hold={rec['max_hold']:2d} "
                  f"{rec['failure']}", flush=True)
            if args.save_example_frames and i in (0, 1) and frames:
                from PIL import Image
                thumbs = [im.resize((168, 168)) for _, im in frames[:8]]
                sheet = Image.new("RGB", (168 * len(thumbs), 168), "white")
                for j, im in enumerate(thumbs):
                    sheet.paste(im, (j * 168, 0))
                sheet.save(os.path.join(EVAL_DIR, f"frames_{label}_seed{seed}.png"))
        n_ok = sum(r["success"] for r in rows)
        succ_steps = [r["steps"] for r in rows if r["success"]]
        summaries[label] = dict(
            n_episodes=len(rows), n_success=n_ok, success_rate=n_ok / len(rows),
            mean_steps_to_success=float(np.mean(succ_steps)) if succ_steps else None,
            median_steps_to_success=float(np.median(succ_steps)) if succ_steps else None,
            mean_max_lift=float(np.mean([r["max_lift"] for r in rows])),
            official_success_rate=float(np.mean([r["official_success"] for r in rows])),
            replan_every=(rows[0]["replan_every"] if rows else None),
            failure_counts={k: sum(1 for r in rows if r["failure"] == k) for k in
                            sorted(set(r["failure"] for r in rows))},
            ckpt=path,
        )
        print(f"  -> {label}: {n_ok}/{len(rows)} = {n_ok/len(rows):.3f}\n", flush=True)

    env.close()
    out = dict(config=dict(test_seeds=seeds, lift_margin=LIFT_MARGIN, hold_steps=HOLD_STEPS,
                           max_steps=MAX_STEPS, chunk_len=CHUNK_LEN, cam_size=CAM_SIZE,
                           replan_list=args.replan_list,
                           perturb_kind=args.perturb_kind, perturb_level=args.perturb_level,
                           official_threshold="cube_height > table_height + 0.04"),
               summaries=summaries, rollouts=all_rows, elapsed_sec=time.time() - t0)
    with open(os.path.join(EVAL_DIR, f"{args.out_prefix}.json"), "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    with open(os.path.join(EVAL_DIR, f"{args.out_prefix}.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)
    print("[done]", json.dumps({k: v["success_rate"] for k, v in summaries.items()}, indent=2), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
