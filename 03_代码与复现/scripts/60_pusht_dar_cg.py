"""60: v3.9 DAR-CG — Delta-Action Replay with Confidence-Gated drift re-retrieval.

从 v3.8 的诚实结论出发
----------------------
SR-H40 在训练初态 5000..5009 达到 4/10、mean max coverage 0.7269，
但在独立确认集 11000..11019 只有 2/20、0.4151，McNemar p=0.5。
我们不去调这个已用过的确认集，而是提出一个可证伪的机制解释：

  PushT 的动作是 [0,512]^2 里的**绝对 agent 目标点**。
  SR-H 把检索命中帧起连续 H 个绝对动作原样回放；一旦命中帧的 agent
  位置与真实初态有偏差（新初态上必然更常见），整段 40 步动作整体平移，
  开环回放又没有任何反馈纠偏，偏差一路累积。

三个正交、各自可单独关闭的组件
------------------------------
  DAR (Delta-Action Replay)
      a_t = agent_now + (a_demo[idx+t] - state_demo[idx])
      把示范片段转成相对当前 agent 的位移序列。只读观测里的 agent_pos。
  CG  (Confidence Gating)
      用检索距离 d 作对齐置信度代理：d 小 -> 回放长片段，d 大 -> 缩短片段。
      标定分位数完全来自本脚本在开发初态上的 SR_H40_FIXED 轨迹。
  DR  (Drift Re-retrieval)
      片段内每步比较当前观测与示范对应帧的视觉距离，超阈值提前重检索，
      把纯开环变成带视觉反馈的准闭环。不读任何仿真真值。

严格性
------
* 只使用全新开发初态 DEV_SEEDS = 7000..7039；本项目的 5000..50xx /
  10000..10019 / 11000..11019 / 9000..9019 一律不碰。
* 检索索引与 v3.8 逐字节共用 58 号脚本的 build()，保证单变量对照。
* 门控分位数、漂移阈值都在开发集上标定并落盘，确认集上不再调任何参数。
* 不产生任何测试集 / 确认集成功率数字；正式盲测见 61 号脚本。

用法：
  .venv_pusht/bin/python scripts/60_pusht_dar_cg.py
"""
import os
import sys
import json
import time
import importlib.util

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import h5py
import gymnasium as gym
import gym_pusht

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
sys.path.insert(0, SDIR)

COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300
DEV_SEEDS = list(range(7000, 7040))
H_BASE, H_MID, H_SHORT = 40, 20, 5
MIN_CHUNK = 4


def load_mod(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SDIR, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


srh = load_mod("srh58", "58_pusht_srh.py")


def build_full():
    """复用 58 的 build()（检索索引必须完全相同），只补上 states。"""
    B = srh.build()
    with h5py.File(os.path.join(PDIR, "pusht_demos.hdf5"), "r") as f:
        B["states"] = f["data/states"][:].astype(np.float64)
    assert B["states"].shape == B["acts"].shape
    return B


def qvec(B, im, agent):
    """与 58::retrieve 内部完全一致的查询向量。"""
    z = (srh.feat(im) - B["mu"]) @ B["proj"]
    return np.concatenate([z, np.asarray(agent, np.float64) / 512.0 * 0.35])


def gate_H(d, q33, q66, direction):
    if direction == "off":
        return H_BASE
    if direction == "normal":
        return H_BASE if d <= q33 else (H_MID if d <= q66 else H_SHORT)
    # 反向门控：机制证伪对照（若反向也有效，说明只是「动态 H」在起作用）
    return H_SHORT if d <= q33 else (H_MID if d <= q66 else H_BASE)


def run(env, B, seed, cfg, cal, record=False):
    use_delta = bool(cfg.get("delta", False))
    gate = cfg.get("gate", "off")
    use_drift = bool(cfg.get("drift", False))
    H_fixed = int(cfg.get("H", H_BASE))
    q33, q66 = cal["q33"], cal["q66"]
    drift_thr = cal["drift_q75"]

    obs, info = env.reset(seed=seed)
    seq, cursor, idx0 = None, 0, -1
    n_retr, hs, ds_all, drifts = 0, [], [], []
    hold = max_hold = 0
    max_cov = cov = 0.0
    official = success = False

    for t in range(MAX_STEPS):
        if seq is None or cursor >= len(seq):
            im = np.asarray(obs["pixels"], np.uint8)
            agent = np.asarray(obs["agent_pos"], np.float64)
            idx, idxs, ds = srh.retrieve(B, im, agent, k=1)
            d = float(np.min(ds))
            H = gate_H(d, q33, q66, gate) if gate != "off" else H_fixed
            raw = srh.chunk_at(B, idx, H, 1, idxs, ds)
            if use_delta:
                anchor = B["states"][idx]
                seq = np.asarray(agent, np.float64) + (raw - anchor)
            else:
                seq = raw
            idx0, cursor, n_retr = int(idx), 0, n_retr + 1
            hs.append(int(len(seq)))
            ds_all.append(d)

        a = np.clip(seq[cursor], 0.0, 512.0)
        cursor += 1
        obs, r, term, trunc, info = env.step(a.astype(np.float32))
        cov = float(r)
        max_cov = max(max_cov, cov)
        official = official or bool(info.get("is_success", False))
        hold = hold + 1 if cov >= COV_TH else 0
        max_hold = max(max_hold, hold)

        # 片段走到示范 episode 末尾时必须重检索，不能跨 episode 借帧
        past_end = idx0 + cursor >= int(B["ep_end"][idx0])
        if record or use_drift:
            im = np.asarray(obs["pixels"], np.uint8)
            agent = np.asarray(obs["agent_pos"], np.float64)
            j = min(idx0 + cursor, len(B["AP"]) - 1)
            dr = float(np.linalg.norm(qvec(B, im, agent) - B["AP"][j]))
            drifts.append(dr)
            if use_drift and cursor >= MIN_CHUNK and dr > drift_thr:
                seq = None
        if past_end:
            seq = None
        if hold >= HOLD_STEPS:
            success = True
            break
        if term or trunc:
            break

    return dict(seed=int(seed), success=bool(success), steps=t + 1,
                max_coverage=round(max_cov, 4), final_coverage=round(cov, 4),
                max_hold=int(max_hold), official_success=bool(official),
                n_retrievals=n_retr,
                mean_H=round(float(np.mean(hs)), 2) if hs else 0.0,
                mean_d=round(float(np.mean(ds_all)), 4) if ds_all else 0.0,
                mean_drift=round(float(np.mean(drifts)), 4) if drifts else 0.0,
                _d=ds_all, _drift=drifts)


def strip(rows):
    return [{k: v for k, v in r.items() if not k.startswith("_")}
            for r in rows]


def main():
    t0 = time.time()
    B = build_full()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")

    # ---- Phase 1: 只用开发初态上的 v3.8 基线轨迹标定尺度 ----
    flat = dict(q33=0.0, q66=0.0, drift_q75=1e9)
    cal_rows = [run(env, B, s, {"H": H_BASE, "gate": "off"},
                    flat, record=True) for s in DEV_SEEDS]
    all_d = np.concatenate([r["_d"] for r in cal_rows if r["_d"]])
    all_dr = np.concatenate([r["_drift"] for r in cal_rows if r["_drift"]])
    cal = dict(q33=float(np.quantile(all_d, 0.33)),
               q66=float(np.quantile(all_d, 0.66)),
               drift_q75=float(np.quantile(all_dr, 0.75)),
               n_retrieval_distances=int(len(all_d)),
               n_drift_samples=int(len(all_dr)),
               d_quantiles={str(q): round(float(np.quantile(all_d, q)), 4)
                            for q in (0.1, 0.25, 0.33, 0.5, 0.66, 0.75, 0.9)},
               drift_quantiles={str(q): round(float(np.quantile(all_dr, q)), 4)
                                for q in (0.25, 0.5, 0.75, 0.9)})
    print("[cal] q33=%.4f q66=%.4f drift_q75=%.4f  n_d=%d n_drift=%d"
          % (cal["q33"], cal["q66"], cal["drift_q75"],
             cal["n_retrieval_distances"], cal["n_drift_samples"]),
          flush=True)

    # ---- Phase 2: 全部组件 + 单变量消融，同一批开发初态 ----
    modes = {
        "SR_H40_FIXED": dict(H=H_BASE, delta=False, gate="off", drift=False),
        "SR_H1_FIXED": dict(H=1, delta=False, gate="off", drift=False),
        "DAR_ONLY": dict(delta=True, gate="off", drift=False),
        "CG_ONLY": dict(delta=False, gate="normal", drift=False),
        "DR_ONLY": dict(delta=False, gate="off", drift=True),
        "DAR_CG": dict(delta=True, gate="normal", drift=False),
        "DAR_CG_DR": dict(delta=True, gate="normal", drift=True),
        "DAR_CG_REVERSE": dict(delta=True, gate="reverse", drift=False),
    }
    out = dict(
        method="DAR-CG (Delta-Action Replay + Confidence Gating + Drift "
               "Re-retrieval)",
        kind="DEV-only development on never-used seeds 7000..7039; "
             "NOT a confirmation/test evaluation",
        motivation="v3.8 SR-H40 replays ABSOLUTE [0,512]^2 agent targets; "
                   "a retrieval misalignment shifts the whole H-step chunk",
        dev_seeds=DEV_SEEDS, metric="reward>=0.90 for 5 consecutive steps",
        max_steps=MAX_STEPS, deployable=True,
        reads="RGB 96x96 + agent_pos only (no simulator ground truth)",
        baseline_index="58_pusht_srh.py::build() reused verbatim",
        calibration=cal, conditions={})
    for name, cfg in modes.items():
        rows = [run(env, B, s, cfg, cal) for s in DEV_SEEDS]
        ns = sum(r["success"] for r in rows)
        mmc = float(np.mean([r["max_coverage"] for r in rows]))
        out["conditions"][name] = dict(
            config=cfg, n=len(rows), n_success=ns,
            success_rate=round(ns / len(rows), 4),
            mean_max_coverage=round(mmc, 4),
            mean_retrievals=round(float(np.mean(
                [r["n_retrievals"] for r in rows])), 2),
            mean_H=round(float(np.mean([r["mean_H"] for r in rows])), 2),
            mean_drift=round(float(np.mean(
                [r["mean_drift"] for r in rows])), 4),
            rows=strip(rows))
        print("[dev] %-18s %2d/%d  mmc=%.4f  retr=%.1f  H=%.1f"
              % (name, ns, len(rows), mmc,
                 out["conditions"][name]["mean_retrievals"],
                 out["conditions"][name]["mean_H"]), flush=True)
    env.close()

    best = max(out["conditions"].items(),
               key=lambda kv: (kv[1]["mean_max_coverage"],
                               kv[1]["success_rate"]))
    out["best_dev_condition"] = best[0]
    out["elapsed_sec"] = round(time.time() - t0, 2)
    path = os.path.join(PDIR, "dar_cg_dev.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("[dev] best by mean max coverage:", best[0], "->", path, flush=True)


if __name__ == "__main__":
    main()
