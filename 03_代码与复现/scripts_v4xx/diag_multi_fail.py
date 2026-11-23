"""诊断：干扰变多后失败的 12 局到底发生了什么。

对给定配置的失败 seed 逐局复跑，记录：
  - 夹爪最终离目标红块、离每个干扰物的距离（判断"抓错物体"还是"没抓到"）；
  - 每个干扰物相对初始位置移动了多远（被碰倒 / 被推开 / 完全没动）；
  - 目标红块的最大抬升（判断是否根本没碰目标）；
  - 每帧的 cal3 红块质心（判断视觉分割是否被绿色干扰影响）。
判据与评测脚本完全一致，不重训、不改参数。
"""
import argparse
import json
import os
import sys

os.environ.setdefault("MUJOCO_GL", "egl")
for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[_k] = "1"

import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/personal/wy/13_PJ7_Lift_ACT/scripts")
from act_model import ACT
from common import (HOLD_STEPS, LIFT_MARGIN, MAX_STEPS,
                    cube_lift, grasp_dist, is_success, set_seed)
import v450_cal2 as c3
from ext_lift_multi_env2 import make_multi
from ext_eval_lift_multi2 import dual_img, load_model


def obj_xyz(env, name):
    adr = env.sim.model.get_joint_qpos_addr(name + "_joint0")
    if isinstance(adr, (tuple, list)):
        adr = adr[0]
    return np.asarray(env.sim.data.qpos[adr:adr + 3], dtype=np.float64).copy()


def run(seed, n, layout, n_red, ckpt, device="cuda:0"):
    dev = torch.device(device if torch.cuda.is_available() else "cpu")
    m, norm, cfg = load_model(ckpt, dev)
    env = make_multi(n, layout, n_red)
    set_seed(env, seed)
    obs = env.reset()
    c3.reset_cal3()
    names = ["distractor%d" % i for i in range(n)] + ["redherring%d" % i for i in range(n_red)]
    init = {nm: obj_xyz(env, nm) for nm in names}
    cube0 = np.asarray(obs["cube_pos"], dtype=np.float64).copy()
    cube0_z = float(cube0[2])

    pred = None
    hold = max_hold = 0
    max_lift = 0.0
    success = False
    grip_closed_at = None
    steps = 0
    for t in range(MAX_STEPS):
        img = dual_img(obs)
        st = c3.cal3_state(obs)
        st_n = (st - norm["state_mean"]) / norm["state_std"]
        with torch.no_grad():
            im = torch.from_numpy(img).float().unsqueeze(0).to(dev)
            sv = torch.from_numpy(np.asarray(st_n, dtype=np.float32)).unsqueeze(0).to(dev)
            pred, _ = m(im, sv, training=False)
        pred = pred[0].cpu().numpy()
        a = np.asarray(pred[0] * norm["act_std"] + norm["act_mean"], dtype=np.float32)
        a[:6] = np.clip(a[:6], -1.0, 1.0)
        a[6] = np.clip(a[6], -1.0, 1.0)
        obs, _, _, _ = env.step(a)
        steps = t + 1
        gw = float(np.sum(np.abs(np.asarray(obs["robot0_gripper_qpos"]))))
        if grip_closed_at is None and gw < 0.02:
            grip_closed_at = t
        max_lift = max(max_lift, cube_lift(obs, cube0_z))
        success, hold = is_success(obs, cube0_z, hold)
        max_hold = max(max_hold, hold)
        if success:
            break

    eef = np.asarray(obs["robot0_eef_pos"], dtype=np.float64)
    cube_end = np.asarray(obs["cube_pos"], dtype=np.float64)
    d = dict(
        seed=int(seed), success=bool(success), steps=steps,
        max_lift=round(max_lift, 4), max_hold=max_hold,
        grasp_dist=round(float(grasp_dist(obs)), 4),
        d_eef_cube=round(float(np.linalg.norm(eef - cube_end)), 4),
        d_eef_cube0=round(float(np.linalg.norm(eef - cube0)), 4),
        cube_moved=round(float(np.linalg.norm(cube_end - cube0)), 5),
        grip_closed_at=grip_closed_at,
        distractor_dist={},
        distractor_moved={},
    )
    for nm in names:
        p = obj_xyz(env, nm)
        d["distractor_dist"][nm] = round(float(np.linalg.norm(eef - p)), 4)
        d["distractor_moved"][nm] = round(float(np.linalg.norm(p - init[nm])), 5)
    env.close()
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--json", required=True, help="已有评测结果（取失败 seed）")
    ap.add_argument("--out", required=True)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--limit", type=int, default=0, help="只诊断前 N 个失败 seed（0=全部）")
    args = ap.parse_args()
    src = json.load(open(args.json, encoding="utf8"))
    c = src["config"]
    fails = [r["seed"] for r in src["rollouts"] if not r["success"]]
    if args.limit:
        fails = fails[:args.limit]
    print("failing seeds:", fails, flush=True)
    rows = []
    for s in fails:
        r = run(s, c["n_distract"], c["layout"], c["n_red"], args.ckpt, args.device)
        print("seed %d -> eef-cube %.3f  moved %s  closed_at %s" % (
            s, r["d_eef_cube"], r["distractor_moved"], r["grip_closed_at"]), flush=True)
        rows.append(r)
    json.dump(dict(source=args.json, config=c, rows=rows), open(args.out, "w"),
              indent=2, ensure_ascii=False)
    print("WROTE", args.out)


if __name__ == "__main__":
    main()
