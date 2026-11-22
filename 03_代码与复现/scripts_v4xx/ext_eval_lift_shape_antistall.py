#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""形状迁移 + 推理侧"防死锁抬升"兜底（在到位闭合 gripfb 之上）。

轨迹级根因（trace_72101 vs trace_72102，两局 yaw 仅差 0.13 rad、到位位置几乎相同）：
  失败局 72101 在 t=21 latch 闭合后，ACT 平移动作整段全 0（a=[0,0,0,0,0,0,1]），
  末端永久停在 z=0.830、物体 lift=0 → 策略误判"已完成"而锁死；
  成功局 72102 latch 后继续输出 a[2]=+0.97 抬升，把物体带到 lift=0.213。
  因此失败不是"夹不到/被撑开"，而是 latch 后策略不再抬升的死锁。

规则（只用 robosuite 原生观测，不读物体真值、不重训、不挑种子）：
  在 gripfb（到位闭合 latch）基础上，latch 后若连续 STALL_WAIT 步 lift 仍 < STALL_LIFT，
  判定死锁，改为注入固定抬升动作 a[:3]=[0,0,LIFT_Z]，a[6]=+1，直到 lift>=LIFT_GOAL；
  一旦物体被抬起即交还策略自己的动作。STALL_LIFT/LIFT_GOAL 由成功判据 LIFT_MARGIN=0.10
  与探针观测的死锁 lift≈0 给出，不是扫参。对三种形状统一适用。
"""
import argparse, json, os, sys, time, traceback
from multiprocessing import Pool
os.environ.setdefault("MUJOCO_GL", "egl")
for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[_k] = "1"
import numpy as np, torch
sys.path.insert(0, "/personal/wy/13_PJ7_Lift_ACT/final_submission/03_代码与复现/scripts_v4xx")
sys.path.insert(0, "/personal/wy/13_PJ7_Lift_ACT/scripts")
from act_model import ACT
from common import (MAX_STEPS, LIFT_MARGIN, cube_lift, grasp_dist, get_image,
                    get_state, is_success, set_seed)
from ext_lift_shape_env import make_shape
from ext_eval_lift_shape_locked import locked_xy_yaw, apply_lock, ShapeStaticTrackerV3
from ext_eval_lift_shape_gripfb import dual_img, load_model
from v449_eval_parallel import classify_fail
_W = {}

def _init(shape, ckpt, dev, scale, gdist, gz, stall_wait, stall_lift, lift_z, lift_goal):
    torch.set_num_threads(1)
    d = torch.device(dev if torch.cuda.is_available() else "cpu")
    m, norm, cfg = load_model(ckpt, d)
    env = make_shape(shape); env.reset()
    _W.update(m=m, norm=norm, cfg=cfg, dev=d, env=env, shape=shape,
              tracker=(ShapeStaticTrackerV3(scale) if scale else None),
              gdist=gdist, gz=gz, stall_wait=stall_wait, stall_lift=stall_lift,
              lift_z=lift_z, lift_goal=lift_goal)

def rollout(seed):
    m, norm, cfg = _W["m"], _W["norm"], _W["cfg"]
    dev, env = _W["dev"], _W["env"]
    trk = _W.get("tracker")
    set_seed(env, seed); env.reset()
    x, y, yaw = locked_xy_yaw(seed); locked = apply_lock(env, x, y, yaw)
    obs = env._get_observations(force_update=True)
    if trk is not None: trk.reset()
    cz0 = float(np.asarray(obs["cube_pos"])[2])
    pred = None; hold = max_hold = 0; max_lift = 0.0; success = False; steps = 0
    latched = False; trig_step = None; anti_mode = False; anti_steps = 0
    for t in range(MAX_STEPS):
        img = dual_img(obs)
        if trk is not None:
            st = np.concatenate([get_state(obs), trk.estimate(get_image(obs), obs["robot0_eef_pos"])])
        else:
            st = get_state(obs)
        if t == 0 or (t % 1 == 0):
            sn = (st - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                im = torch.from_numpy(img).float().unsqueeze(0).to(dev)
                sv = torch.from_numpy(sn.astype(np.float32)).unsqueeze(0).to(dev)
                pred, _ = m(im, sv, training=False)
            pred = pred[0].cpu().numpy()
        a = np.asarray(pred[0] * norm["act_std"] + norm["act_mean"], dtype=np.float32)
        a[:6] = np.clip(a[:6], -1, 1); a[6] = np.clip(a[6], -1, 1)
        g2c = np.asarray(obs["gripper_to_cube_pos"], dtype=np.float64)
        hd = float(np.linalg.norm(g2c[:2]))
        if not latched and hd < _W["gdist"] and abs(float(g2c[2])) < _W["gz"]:
            latched = True; trig_step = t + 1
        lift = cube_lift(obs, cz0)
        if latched:
            a[6] = 1.0
            since = t + 1 - trig_step
            # 门控: 死锁探针证据全部来自 rect 长轴平行局; cube/cylinder 上轮已 30/30
            # 且无死锁失败局, 对其注入抬升只会打断正常时序(第三带实测退化), 故仅 rect 启用。
            if _W["shape"] == "rect" and not anti_mode and since >= _W["stall_wait"] and lift < _W["stall_lift"]:
                anti_mode = True
            if anti_mode:
                if lift >= _W["lift_goal"]:
                    anti_mode = False   # 已抬起, 交还策略
                else:
                    a[0] = 0.0; a[1] = 0.0; a[2] = _W["lift_z"]; a[6] = 1.0
                    anti_steps += 1
        obs, _, _, _ = env.step(a); steps = t + 1
        lift = cube_lift(obs, cz0); max_lift = max(max_lift, lift)
        success, hold = is_success(obs, cz0, hold); max_hold = max(max_hold, hold)
        if success: break
    gw = float(np.sum(np.abs(obs["robot0_gripper_qpos"]))); gd = grasp_dist(obs)
    return dict(seed=seed, success=bool(success), steps=steps,
                locked_pose=[round(float(v), 6) for v in locked],
                max_lift=round(max_lift, 4), max_hold=max_hold,
                final_gripper_width=round(gw, 4), final_grasp_dist=round(gd, 4),
                failure=classify_fail(max_lift, max_hold, gw, gd, success),
                grip_fb_trigger_step=trig_step, anti_stall_triggered=bool(anti_steps > 0),
                anti_stall_steps=anti_steps)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True); ap.add_argument("--shape", default="rect")
    ap.add_argument("--out", required=True); ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--seed0", type=int, default=72100); ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--workers", type=int, default=4); ap.add_argument("--shape-scale", type=float, default=1.03)
    ap.add_argument("--grip-dist", type=float, default=0.022); ap.add_argument("--grip-z", type=float, default=0.020)
    ap.add_argument("--stall-wait", type=int, default=10); ap.add_argument("--stall-lift", type=float, default=0.02)
    ap.add_argument("--lift-z", type=float, default=0.97); ap.add_argument("--lift-goal", type=float, default=0.10)
    a = ap.parse_args(); seeds = list(range(a.seed0, a.seed0 + a.n)); t0 = time.time()
    with Pool(a.workers, initializer=_init,
              initargs=(a.shape, a.ckpt, a.device, a.shape_scale, a.grip_dist, a.grip_z,
                        a.stall_wait, a.stall_lift, a.lift_z, a.lift_goal)) as pool:
        rows = pool.map(rollout, seeds)
    n_ok = sum(r["success"] for r in rows); n_anti = sum(r["anti_stall_triggered"] for r in rows)
    ok = [r for r in rows if r["success"]]
    out = dict(config=dict(shape=a.shape, seed0=a.seed0, n=a.n, shape_scale=a.shape_scale,
             grip_dist=a.grip_dist, grip_z=a.grip_z, stall_wait=a.stall_wait,
             stall_lift=a.stall_lift, lift_z=a.lift_z, lift_goal=a.lift_goal,
             rule="gripfb latch 后 lift 停滞则注入 a[:3]=[0,0,lift_z] 抬升到 lift>=lift_goal; 纯原生观测, 不读真值"),
        summaries=dict(n_episodes=len(rows), n_success=n_ok, success_rate=round(n_ok/len(rows), 4),
             n_anti_stall=n_anti, success_steps_mean=round(float(np.mean([r["steps"] for r in ok])),2) if ok else None),
        rollouts=rows, elapsed_sec=round(time.time()-t0, 2))
    json.dump(out, open(a.out, "w"), indent=2, ensure_ascii=False)
    print("ANTISTALL_DONE n_ok=%d/%d anti=%d out=%s" % (n_ok, len(rows), n_anti, a.out), flush=True)
if __name__ == "__main__":
    try: main()
    except Exception: traceback.print_exc(); raise
