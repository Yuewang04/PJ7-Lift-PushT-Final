"""62: v3.9 BH-SR — Band-Hold Sequence Replay（2×2 消融，DEV-only）。

动机：把 v3.7 的「终止悬崖」从诊断变成控制律
------------------------------------------------
v3.7 源码级审计 + 真实轨迹证明：
    reward = clip(coverage / 0.95, 0, 1)
    terminated = is_success = (coverage > 0.95)
主口径要求 reward >= 0.90 **连续 5 步**。于是存在一条极窄的合法带
coverage ∈ [0.855, 0.95]：推得太准（>0.95）会立刻终止、只累计 1 步；
推到 0.86~0.94 但继续施力，也会在几步内越过 0.95 而终止。
v3.8 的 SR-H 是纯开环回放，完全没有 reward 反馈，因此大量 episode
「到达过高覆盖却没稳住 5 步」。

BH-SR 的两个反馈组件（只读环境返回的标量 reward，完全可部署）
------------------------------------------------------------
  BH (Band Hold)
      r >= 0.90 时锁存上一动作，重复执行直到满足 5 步；
      0.80 <= r < 0.90 时按 (0.90-r)/0.10 插值减速，抑制过冲。
  DR (Drift Re-retrieval)
      片段内当前观测与示范对应帧的视觉距离超阈值 -> 提前重检索
      （与 60 号脚本完全同一实现、同一标定阈值）。

2×2 消融，唯一变量是 DR / BH 两个开关：
    SR_H40_FIXED (off,off) / DR_ONLY (on,off)
    BH_ONLY      (off,on) / DR_BH    (on,on)

严格性
------
* 只使用与 60 号脚本同一批全新开发初态 7000..7039。
* 检索索引复用 58::build()，漂移阈值复用 60 在开发集上标定的 q75，
  不在本脚本里重新标定任何参数。
* BAND_HI = 0.90 就是课程主口径阈值本身，HOLD_LOCK = 5 就是主口径步数；
  没有放宽阈值、没有新口径、没有挑种子。
* 不产生任何确认集 / 测试集数字；正式盲测见 61 号脚本。
"""
import os
import sys
import json
import time
import importlib.util

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import gymnasium as gym
import gym_pusht

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
sys.path.insert(0, SDIR)

COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300
DEV_SEEDS = list(range(7000, 7040))
H_BASE, MIN_CHUNK = 40, 4
BAND_LO, BAND_HI = 0.80, 0.90


def load_mod(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SDIR, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


srh = load_mod("srh58", "58_pusht_srh.py")
dar = load_mod("dar60", "60_pusht_dar_cg.py")


def build_full():
    """与 60 / 58 完全同一个检索索引。"""
    return dar.build_full()


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def run(env, B, seed, cfg, cal):
    use_dr = bool(cfg.get("drift", False))
    use_bh = bool(cfg.get("band_hold", False))
    H = int(cfg.get("H", H_BASE))
    drift_thr = cal["drift_q75"]

    obs, info = env.reset(seed=seed)
    seq, cursor, idx0 = None, 0, -1
    n_retr, hs, drifts = 0, [], []
    hold = max_hold = 0
    max_cov = cov = 0.0
    official = success = False
    terminated = False
    lock_left = 0
    last_a = None
    band_hits = 0
    decel_steps = 0

    for t in range(MAX_STEPS):
        if lock_left > 0:
            # 锁存：只重复上一动作，不再检索、不再回放、不再做漂移检查
            a = last_a
            lock_left -= 1
            replay_a = a
        else:
            if seq is None or cursor >= len(seq):
                im = np.asarray(obs["pixels"], np.uint8)
                agent = np.asarray(obs["agent_pos"], np.float64)
                idx, idxs, ds = srh.retrieve(B, im, agent, k=1)
                seq = srh.chunk_at(B, idx, H, 1, idxs, ds)
                idx0, cursor, n_retr = int(idx), 0, n_retr + 1
                hs.append(int(len(seq)))
            replay_a = np.asarray(seq[cursor], np.float64)
            cursor += 1
            # 减速带：接近主口径阈值时把新回放动作向上一动作插值
            if use_bh and last_a is not None and BAND_LO <= cov < BAND_HI:
                alpha = float(np.clip((BAND_HI - cov) / (BAND_HI - BAND_LO),
                                     0.25, 1.0))
                a = last_a * (1.0 - alpha) + replay_a * alpha
                decel_steps += 1
            else:
                a = replay_a

        a = np.clip(a, 0.0, 512.0)
        last_a = a.copy()
        obs, r, term, trunc, info = env.step(a.astype(np.float32))
        cov = float(r)
        max_cov = max(max_cov, cov)
        official = official or bool(info.get("is_success", False))
        hold = hold + 1 if cov >= COV_TH else 0
        max_hold = max(max_hold, hold)
        if cov >= BAND_HI:
            band_hits += 1
        if use_bh and cov >= BAND_HI and lock_left == 0 and hold < HOLD_STEPS:
            lock_left = HOLD_STEPS

        if lock_left == 0 and use_dr:
            im = np.asarray(obs["pixels"], np.uint8)
            agent = np.asarray(obs["agent_pos"], np.float64)
            j = min(idx0 + cursor, len(B["AP"]) - 1)
            dr = float(np.linalg.norm(dar.qvec(B, im, agent) - B["AP"][j]))
            drifts.append(dr)
            if cursor >= MIN_CHUNK and dr > drift_thr:
                seq = None
        if lock_left == 0 and idx0 + cursor >= int(B["ep_end"][idx0]):
            seq = None

        if hold >= HOLD_STEPS:
            success = True
            break
        if term or trunc:
            terminated = True
            break

    return dict(seed=int(seed), success=bool(success), steps=t + 1,
                max_coverage=round(max_cov, 4), final_coverage=round(cov, 4),
                max_hold=int(max_hold), official_success=bool(official),
                n_retrievals=n_retr,
                mean_H=round(float(np.mean(hs)), 2) if hs else 0.0,
                mean_d=0.0,
                mean_drift=round(float(np.mean(drifts)), 4) if drifts else 0.0,
                n_band_hits=int(band_hits), n_decel_steps=int(decel_steps),
                lock_triggered=bool(band_hits > 0),
                terminated=bool(terminated))


def main():
    t0 = time.time()
    dev = J("dar_cg_dev.json")
    cal = dev["calibration"]
    B = build_full()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    modes = {
        "SR_H40_FIXED": dict(drift=False, band_hold=False),
        "DR_ONLY": dict(drift=True, band_hold=False),
        "BH_ONLY": dict(drift=False, band_hold=True),
        "DR_BH": dict(drift=True, band_hold=True),
    }
    out = dict(
        method="BH-SR (Band-Hold Sequence Replay) x Drift Re-retrieval; "
               "2x2 factorial ablation",
        kind="DEV-only on never-used seeds 7000..7039; "
             "NOT a confirmation/test evaluation",
        motivation="v3.7 termination cliff: the main metric needs reward>=0.90 "
                   "for 5 consecutive steps inside coverage [0.855,0.95); "
                   "pure open-loop SR-H has no reward feedback and often "
                   "reaches high coverage without holding it",
        dev_seeds=DEV_SEEDS, metric="reward>=0.90 for 5 consecutive steps",
        max_steps=MAX_STEPS, deployable=True,
        reads="RGB 96x96 + agent_pos + scalar reward (no simulator truth)",
        band=dict(BAND_LO=BAND_LO, BAND_HI=BAND_HI,
                  HOLD_LOCK=HOLD_STEPS,
                  note="BAND_HI and HOLD_LOCK ARE the official metric; "
                       "no new threshold, no relaxation"),
        reused_calibration=cal,
        baseline_index="58_pusht_srh.py::build() reused verbatim",
        conditions={})
    for name, cfg in modes.items():
        rows = [run(env, B, s, cfg, cal) for s in DEV_SEEDS]
        ns = sum(r["success"] for r in rows)
        mmc = float(np.mean([r["max_coverage"] for r in rows]))
        reached = sum(r["n_band_hits"] > 0 for r in rows)
        out["conditions"][name] = dict(
            config=cfg, n=len(rows), n_success=ns,
            success_rate=round(ns / len(rows), 4),
            mean_max_coverage=round(mmc, 4),
            n_reached_band=int(reached),
            n_terminated=sum(bool(r["terminated"]) for r in rows),
            mean_retrievals=round(float(np.mean(
                [r["n_retrievals"] for r in rows])), 2),
            mean_decel_steps=round(float(np.mean(
                [r["n_decel_steps"] for r in rows])), 2),
            rows=rows)
        print("[bh-dev] %-14s %2d/%d  mmc=%.4f  reached_band=%2d  "
              "terminated=%2d" % (name, ns, len(rows), mmc, reached,
                                  out["conditions"][name]["n_terminated"]),
              flush=True)
    env.close()
    best = max(out["conditions"].items(),
               key=lambda kv: (kv[1]["mean_max_coverage"],
                               kv[1]["success_rate"]))
    out["best_dev_condition"] = best[0]
    out["elapsed_sec"] = round(time.time() - t0, 2)
    path = os.path.join(PDIR, "bh_sr_dev.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("[bh-dev] best:", best[0], "->", path, flush=True)


if __name__ == "__main__":
    main()
