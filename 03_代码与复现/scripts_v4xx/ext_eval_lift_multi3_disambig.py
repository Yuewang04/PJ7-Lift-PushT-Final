"""v486: 同色红块消歧版评测 —— 只改视觉目标点估计, 其余与 multi2 逐字相同。
规则(预注册 SHA f160817c): 红色 mask 与 segment_cube 逐像素相同, 用 ndimage.label
取连通域, 选质心离画面中心(42,42)最近者, 质心/面积照常进 raw_p0 + cal3 修正。
只用视觉观测, 不读 cube_pos; 单点修复, 不动主成绩/判据/权重。

原始 multi2 说明:
Lift 多物体强化评测（布局可配 / 可加同色干扰）。

在 ext_eval_lift_multi.py 基础上只改三处：
  - 环境换成 ext_lift_multi_env2.make_multi(n, layout, n_red)；
  - 新增 --layout / --n-red / --tag 参数，写进 JSON config；
  - 输出额外记录每个 episode 的失败分类，便于"干扰变难后失败长什么样"。
判据、cal3、replan、权重全部与 v456 权威评测一致，不重训、不调参。
"""
import argparse
import json
import os
import sys
import time
import traceback
from multiprocessing import Pool

os.environ.setdefault("MUJOCO_GL", "egl")
for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[_k] = "1"

import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/personal/wy/13_PJ7_Lift_ACT/scripts")
from act_model import ACT
from common import (CAM_SIZE, HOLD_STEPS, LIFT_MARGIN, MAX_STEPS,
                    cube_lift, grasp_dist, is_success, set_seed)
import v450_cal2 as c3
from v449_eval_parallel import classify_fail
from ext_lift_multi_env2 import make_multi

# ---- v486 消歧注入: 只覆盖 c3.corrected_p0, rollout 其余逻辑不变 ----
from scipy import ndimage as _ndi

def _red_blobs(im):
    a = np.asarray(im, dtype=np.int16)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mask = (r > 55) & (r > g + 25) & (r > b + 15) & (g < 170)
    lab, n = _ndi.label(mask)
    out = []
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        if len(xs) < 3:
            continue
        out.append((float(xs.mean()), float(ys.mean()), len(xs)))
    return out

def _corrected_p0_disambig(img):
    blobs = _red_blobs(img)
    if not blobs:
        return None, None
    if len(blobs) == 1:
        u, v, a = blobs[0]
    else:
        u, v, a = min(blobs, key=lambda t: (t[0] - 42.0) ** 2 + (t[1] - 42.0) ** 2)
    from v450_cal2 import raw_p0, _feats
    p = raw_p0(u, v, a) + _feats(u, v, a) @ c3._W
    return p, (u, v, a)

c3.corrected_p0 = _corrected_p0_disambig

_WORKER = {}


def dual_img(obs):
    av = np.asarray(obs["agentview_image"], dtype=np.float32) / 255.0
    wr = np.asarray(obs["robot0_eye_in_hand_image"], dtype=np.float32) / 255.0
    return np.ascontiguousarray(np.concatenate([av, wr], axis=2).transpose(2, 0, 1))


def load_model(ckpt, device):
    ck = torch.load(ckpt, map_location=device, weights_only=False)
    cfg = ck["config"]
    m = ACT(cfg["state_dim"], cfg["act_dim"], chunk_len=cfg["chunk_len"],
            img_channels=int(cfg.get("img_channels", 6))).to(device)
    m.load_state_dict(ck["model"])
    m.eval()
    return m, {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}, cfg


def _init(n, layout, n_red, ckpt, device, replan):
    torch.set_num_threads(1)
    dev = torch.device(device if torch.cuda.is_available() else "cpu")
    m, norm, cfg = load_model(ckpt, dev)
    env = make_multi(n, layout, n_red)
    env.reset()
    _WORKER.update(model=m, norm=norm, cfg=cfg, device=dev, env=env, replan=replan)


def rollout(seed):
    m, norm, cfg = _WORKER["model"], _WORKER["norm"], _WORKER["cfg"]
    device, env, replan = _WORKER["device"], _WORKER["env"], _WORKER["replan"]
    set_seed(env, seed)
    obs = env.reset()
    c3.reset_cal3()
    cube0_z = float(np.asarray(obs["cube_pos"])[2])
    pred = None
    hold = max_hold = 0
    max_lift = 0.0
    success = False
    steps = 0
    for t in range(MAX_STEPS):
        img = dual_img(obs)
        st = c3.cal3_state(obs)
        if t % replan == 0:
            st_n = (st - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                im = torch.from_numpy(img).float().unsqueeze(0).to(device)
                sv = torch.from_numpy(np.asarray(st_n, dtype=np.float32)).unsqueeze(0).to(device)
                pred, _ = m(im, sv, training=False)
            pred = pred[0].cpu().numpy()
        a = np.asarray(pred[t % replan] * norm["act_std"] + norm["act_mean"], dtype=np.float32)
        a[:6] = np.clip(a[:6], -1.0, 1.0)
        a[6] = np.clip(a[6], -1.0, 1.0)
        obs, _, _, _ = env.step(a)
        steps = t + 1
        lift = cube_lift(obs, cube0_z)
        max_lift = max(max_lift, lift)
        success, hold = is_success(obs, cube0_z, hold)
        max_hold = max(max_hold, hold)
        if success:
            break
    gwidth = float(np.sum(np.abs(np.asarray(obs["robot0_gripper_qpos"]))))
    gdist = grasp_dist(obs)
    return dict(seed=seed, success=bool(success), steps=steps,
                max_lift=round(max_lift, 4), max_hold=max_hold,
                final_gripper_width=round(gwidth, 4), final_grasp_dist=round(gdist, 4),
                failure=classify_fail(max_lift, max_hold, gwidth, gdist, success))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--n-distract", type=int, required=True)
    ap.add_argument("--layout", default="row")
    ap.add_argument("--n-red", type=int, default=0)
    ap.add_argument("--tag", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--replan", type=int, default=1)
    ap.add_argument("--seed0", type=int, default=74100)
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--workers", type=int, default=2)
    args = ap.parse_args()
    seeds = list(range(args.seed0, args.seed0 + args.n))
    t0 = time.time()
    with Pool(args.workers, initializer=_init,
              initargs=(args.n_distract, args.layout, args.n_red,
                        args.ckpt, args.device, args.replan)) as pool:
        rows = pool.map(rollout, seeds)
    n_ok = sum(r["success"] for r in rows)
    ok = [r for r in rows if r["success"]]
    out = dict(
        config=dict(ckpt=args.ckpt, n_distract=args.n_distract, n_red=args.n_red,
                    layout=args.layout, tag=args.tag, replan=args.replan,
                    dual_camera=True, img_channels=6, lift_margin=LIFT_MARGIN,
                    hold_steps=HOLD_STEPS, max_steps=MAX_STEPS, cam_size=CAM_SIZE,
                    seed0=args.seed0, n=args.n,
                    note="v456 weights zero-shot; layout=%s, green/red distractors, "
                         "red cube(name=cube) is target" % args.layout),
        summaries=dict(n_episodes=len(rows), n_success=n_ok,
                       success_rate=round(n_ok / len(rows), 4),
                       success_steps_mean=round(float(np.mean([r["steps"] for r in ok])), 2) if ok else None,
                       success_steps_min=min([r["steps"] for r in ok]) if ok else None,
                       success_steps_max=max([r["steps"] for r in ok]) if ok else None,
                       mean_max_lift=round(float(np.mean([r["max_lift"] for r in rows])), 5),
                       failure_counts={k: sum(1 for r in rows if r["failure"] == k)
                                       for k in sorted(set(r["failure"] for r in rows))}),
        rollouts=rows, elapsed_sec=round(time.time() - t0, 2))
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("EVAL_DONE layout=%s n_distract=%d n_red=%d n_ok=%d/%d rate=%.3f out=%s" % (
        args.layout, args.n_distract, args.n_red, n_ok, len(rows),
        n_ok / len(rows), args.out), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        raise
