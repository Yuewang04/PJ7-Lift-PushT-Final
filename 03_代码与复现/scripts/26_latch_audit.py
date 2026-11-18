"""v3 主方案的闭环机制审计: 抓取锁存在真实 rollout 里是否真的触发, 且与成功是否相关。

离线特征统计 (cal_variants_meta.json) 只能说明示范数据上锁存生效; 闭环策略的夹爪
动作可能与示范不同, 因此必须在真实 rollout 里直接观测 _CALL_TRACKER 的状态。

输出 04_eval/latch_audit.json:
  - 每个初态: success / latched / latch_step / 未触发原因
  - 2x2 列联表 (latched x success) 与 Fisher 精确检验
"""
import os
import sys
import json
import math
import traceback

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (make_env, set_seed, get_image, get_state_by_mode, reset_all_trackers,
                    is_success, MAX_STEPS, ACT_DIR, EVAL_DIR, TEST_SEEDS,
                    _CALL_TRACKER, _CalStaticTracker)
from importlib.machinery import SourceFileLoader

_eval = SourceFileLoader("eval_mod", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "03_eval_act.py")).load_module()


def fisher_exact(a, b, c, d):
    """2x2 双侧 Fisher 精确检验 (a,b / c,d 为行主序计数)。"""
    r1, r2 = a + b, c + d
    c1 = a + c
    n = r1 + r2

    def p_of(x):
        return (math.comb(r1, x) * math.comb(r2, c1 - x) / math.comb(n, c1))
    lo, hi = max(0, c1 - r2), min(r1, c1)
    p_obs = p_of(a)
    return round(min(1.0, sum(p_of(x) for x in range(lo, hi + 1) if p_of(x) <= p_obs + 1e-12)), 6)


def main():
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    ck = os.path.join(ACT_DIR, "act_call_n50_seed1111.pt")
    model, norm, cfg = _eval.load_model(ck, device)
    env = make_env()
    rows = []
    print(f"[latch-audit] ckpt={os.path.basename(ck)} seeds={len(TEST_SEEDS)}", flush=True)
    for seed in TEST_SEEDS:
        set_seed(env, seed)
        obs = env.reset()
        reset_all_trackers()
        # 独立的「未锁存」估计器, 只用于诊断到位误差; 与策略使用的 _CALL_TRACKER
        # 完全隔离, 避免把锁存后恒定的特征误当成原始视觉误差。
        diag_tracker = _CalStaticTracker()
        cube0_z = float(np.asarray(obs["cube_pos"])[2])
        hold = 0
        pred = None
        ok = False
        steps = 0
        min_gw, min_err, min_latched_norm = 1e9, 1e9, 1e9
        grip_in_band_frames = 0
        for t in range(MAX_STEPS):
            img = get_image(obs)
            st = get_state_by_mode(obs, "call")
            gw = float(np.abs(np.asarray(obs["robot0_gripper_qpos"])).sum())
            raw_feat, _ = diag_tracker.estimate(img, obs["robot0_eef_pos"])
            err = float(np.linalg.norm(raw_feat))            # 未锁存的原始纯视觉到位误差
            latched_norm = float(np.linalg.norm(st[16:19]))  # 策略实际看到的特征(锁存后恒定)
            min_gw = min(min_gw, gw)
            min_err = min(min_err, err)
            min_latched_norm = min(min_latched_norm, latched_norm)
            if 0.020 < gw < 0.060:
                grip_in_band_frames += 1
            st_n = (st - norm["state_mean"]) / norm["state_std"]
            pred = model.predict(img, st_n, device)
            a = np.asarray(pred[0] * norm["act_std"] + norm["act_mean"], np.float32)
            a[:6] = np.clip(a[:6], -1.0, 1.0)
            a[6] = np.clip(a[6], -1.0, 1.0)
            obs, _, _, _ = env.step(a)
            steps = t + 1
            ok, hold = is_success(obs, cube0_z, hold)
            if ok:
                break
        latched = _CALL_TRACKER.latched is not None
        lstep = _CALL_TRACKER.latch_step
        reason = ("latched" if latched else
                  "grip never in held band" if grip_in_band_frames == 0 else
                  "raw visual error never < 0.035" if min_err >= 0.035 else
                  "conditions not simultaneous")
        rows.append(dict(seed=seed, success=bool(ok), latched=bool(latched),
                         latch_step=lstep, steps=steps,
                         min_gripper_width=round(min_gw, 4),
                         min_visual_error=round(min_err, 4),
                         min_latched_feature_norm=round(min_latched_norm, 4),
                         grip_in_band_frames=grip_in_band_frames,
                         reason=reason))
        print(f"  seed={seed} {'OK ' if ok else 'FAIL'} latched={latched} "
              f"step={lstep} steps={steps} gw_min={min_gw:.3f} err_min={min_err:.3f} "
              f"{reason}", flush=True)
    env.close()

    a = sum(1 for r in rows if r["latched"] and r["success"])
    b = sum(1 for r in rows if r["latched"] and not r["success"])
    c = sum(1 for r in rows if not r["latched"] and r["success"])
    d = sum(1 for r in rows if not r["latched"] and not r["success"])
    out = dict(
        ckpt=os.path.basename(ck), test_seeds=TEST_SEEDS,
        latch_rate=round((a + b) / len(rows), 4),
        success_rate=round((a + c) / len(rows), 4),
        latch_step_mean=(round(float(np.mean([r["latch_step"] for r in rows
                                              if r["latched"]])), 2) if a + b else None),
        contingency=dict(latched_success=a, latched_fail=b,
                         no_latch_success=c, no_latch_fail=d),
        fisher_p_two_sided=fisher_exact(a, b, c, d),
        success_rate_if_latched=round(a / (a + b), 4) if a + b else None,
        success_rate_if_not_latched=round(c / (c + d), 4) if c + d else None,
        rows=rows,
        note=("锁存判据只用本体夹爪宽度 + 纯视觉目标误差, 不读物体状态; "
              "本审计只观测机制是否触发, 不改变任何评测口径。"
              "min_visual_error 来自独立的 _CalStaticTracker 实例(未锁存), "
              "不是策略锁存后恒定的特征范数; 后者另记为 min_latched_feature_norm。"
              "Fisher 检验为观测性关联, 不能作因果结论。"))
    with open(os.path.join(EVAL_DIR, "latch_audit.json"), "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("=== LATCH AUDIT ===", json.dumps(
        {k: out[k] for k in ["latch_rate", "success_rate", "latch_step_mean",
                             "contingency", "fisher_p_two_sided",
                             "success_rate_if_latched", "success_rate_if_not_latched"]},
        indent=2), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
