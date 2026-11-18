"""36: SCGR —— 自一致性的首帧视觉定标 (Self-Consistent Goal Recalibration)。

动机 (直接来自 §6.7 样本卡): 首帧目标估计误差是**初态属性** (9004 1.53cm /
9000 3.80cm), 而能否克服它是**训练种子属性**。VGE-Cal 的 p0 由首帧一次颜色
分割 + 面积-深度定标得到, 单帧分割抖动会直接污染整条轨迹的目标点。
本方法: 首帧对同一张真实相机图做 K 次确定性、标签无关的轻度增广, 各自独立
定标出 p0, 取逐维中位数作为该 episode 的目标点; 之后完全沿用原 `call` 口径
(锁存判据、策略权重、动作、评测初态、阈值一律不动)。

这是**推理侧、零重训、预注册**的原创机制, 且严格不读物体真值:
  BASE         原口径 (复现主结果, 作为 sanity check)
  SCGR_MED     K=7 增广 p0 的逐维中位数
  SCGR_MEAN    K=7 增广 p0 的逐维均值
  SCGR_JITTER  只取 1 次随机增广 (负对照: 若它也涨, 说明增益来自任意扰动)
  SCGR_TRUE(*) 用真值 cube_pos 定标 —— 仅事后上界, 不是方法, 不计入正式结论

(*) 用于量化 H1: 首帧定标误差到底值多少成功率。
"""
import os
import sys
import json
import time
import math
import argparse

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np
import torch
from PIL import Image, ImageFilter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import sys as _sys
_sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figure_style as FS
FS.apply_rc()
C = FS.C

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
from common import (make_env, set_seed, get_image, get_state_call,
                    reset_all_trackers, cube_lift, is_success, segment_cube,
                    _CalStaticTracker, TEST_SEEDS, MAX_STEPS, ACT_DIR,
                    EVAL_DIR, REPORT_DIR, LIFT_MARGIN)
from importlib.machinery import SourceFileLoader

_eval = SourceFileLoader("eval_mod", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "03_eval_act.py")).load_module()

TRAIN_SEEDS = (1111, 2222, 3333)
CONDS = ["BASE", "SCGR_MED", "SCGR_MEAN", "SCGR_JITTER", "SCGR_TRUE"]
K_BRIGHT = (1.08, 0.92)
BLUR_RADIUS = 0.6
NOISE_SIGMA = 2.0
JITTER_RNG_SEED = 20261106
DPI = 300

PREREG = dict(
    written_before="运行 36_scgr_eval.py 之前写入；评测后不修改预测与判定标准",
    hypothesis="H1: 首帧视觉定标误差是闭环失败的瓶颈之一；多增广自一致性定标可降低"
               "该误差并提升成功率，SCGR_TRUE 给出该瓶颈的事后上界",
    conditions=CONDS,
    train_seeds=list(TRAIN_SEEDS),
    test_seeds=TEST_SEEDS,
    frozen_evaluation="成功阈值/时长/20 个测试初态/权重/动作/锁存判据自 v1 起不变；"
                      "增广参数与 K 在评测前写死；测试初态不参与任何选择",
    claim_criteria=dict(
        C1="SCGR_MED 或 SCGR_MEAN 的三训练种子平均成功率 >= BASE + 10pp",
        C2="SCGR_MED 相对 BASE 的 60 对配对 McNemar 精确双侧 p < 0.05",
        C3="SCGR_JITTER 不超过 BASE + 5pp (否则增益来自任意扰动而非自一致性)",
        C4="任一训练种子下 SCGR_MED 相对 BASE 的下降不超过 10pp"),
    honesty="SCGR_TRUE 使用物体真值, 仅作事后上界, 绝不作为方法或计入正式指标；"
            "所有负面结果保留；AI 不直接决定结论")


def augmentations(img, rng):
    """K=7 个确定性、标签无关的轻度增广；全部保持 84x84 uint8。"""
    f = img.astype(np.float32)
    out = [img.copy(),
           np.clip(f * K_BRIGHT[0], 0, 255).astype(np.uint8),
           np.clip(f * K_BRIGHT[1], 0, 255).astype(np.uint8),
           np.asarray(Image.fromarray(np.ascontiguousarray(img)).filter(
               ImageFilter.GaussianBlur(BLUR_RADIUS)), dtype=np.uint8),
           np.roll(img, 1, axis=1).copy(),
           np.roll(img, -1, axis=0).copy()]
    noise = rng.normal(0.0, NOISE_SIGMA, size=img.shape).astype(np.float32)
    out.append(np.clip(f + noise, 0, 255).astype(np.uint8))
    return out


def calibrate_one(im, eef):
    """独立跑一次静态定标, 返回 p0 (None 表示分割失败)。"""
    tr = _CalStaticTracker()
    tr.estimate(im, eef)
    return None if tr.p0 is None else np.asarray(tr.p0, dtype=np.float64).copy()


def first_frame_p0(cond, obs, img, rng):
    """返回要注入 _CALL_TRACKER.p0 的值；BASE 返回 None 表示不注入。"""
    eef = np.asarray(obs["robot0_eef_pos"], dtype=np.float64)
    if cond == "BASE":
        return None
    if cond == "SCGR_TRUE":
        return np.asarray(obs["cube_pos"], dtype=np.float64).copy()  # diagnostic only
    variants = augmentations(img, rng)
    if cond == "SCGR_JITTER":
        variants = [variants[1 + int(rng.integers(0, len(variants) - 1))]]
    p0s = [p for p in (calibrate_one(v, eef) for v in variants) if p is not None]
    if not p0s:
        return None
    A = np.stack(p0s, axis=0)
    return np.median(A, axis=0) if cond == "SCGR_MED" else A.mean(axis=0)


def run_episode(env, model, norm, device, seed, cond):
    set_seed(env, seed)
    obs = env.reset()
    reset_all_trackers()
    img = get_image(obs)
    rng = np.random.default_rng(JITTER_RNG_SEED + int(seed))
    p0 = first_frame_p0(cond, obs, img, rng)
    if p0 is not None:
        common._CALL_TRACKER.p0 = p0
    cube0_z = float(np.asarray(obs["cube_pos"])[2])
    hold = max_hold = 0
    max_lift = 0.0
    success = False
    steps = 0
    first_est_err = None
    for t in range(MAX_STEPS):
        img = get_image(obs)
        st_raw = get_state_call(obs)
        feat = np.asarray(st_raw[16:19], dtype=np.float64)
        if first_est_err is None:
            truth = np.asarray(obs["gripper_to_cube_pos"], dtype=np.float64)
            first_est_err = float(np.linalg.norm(feat - truth))
        st_n = (st_raw - norm["state_mean"]) / norm["state_std"]
        with torch.no_grad():
            pred = model.predict(img, st_n, device)
        a = pred[0] * norm["act_std"] + norm["act_mean"]
        a = np.asarray(a, dtype=np.float32)
        a[:6] = np.clip(a[:6], -1.0, 1.0)
        a[6] = np.clip(a[6], -1.0, 1.0)
        obs, _, _, _ = env.step(a)
        steps = t + 1
        max_lift = max(max_lift, cube_lift(obs, cube0_z))
        success, hold = is_success(obs, cube0_z, hold)
        max_hold = max(max_hold, hold)
        if success:
            break
    return dict(seed=int(seed), method=cond, success=bool(success), steps=steps,
                max_lift=round(max_lift, 4), max_hold=int(max_hold),
                first_est_err=round(first_est_err or 0.0, 4),
                p0_injected=None if p0 is None else p0.round(5).tolist())


def mcnemar_exact(b, c):
    """配对 McNemar 精确双侧: b=BASE 成功/MED 失败, c=BASE 失败/MED 成功。"""
    from math import comb
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(comb(n, i) for i in range(k + 1)) / (2.0 ** n)
    return float(min(1.0, 2.0 * p))


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    ph = k / n
    den = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / den
    h = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - h), min(1.0, c + h))


def figure(summaries, rows, out_path):
    fig, axes = plt.subplots(1, 3, figsize=(15.6, 4.3))
    ax = axes[0]
    xs = np.arange(len(CONDS))
    rates = [summaries[c]["overall_rate"] for c in CONDS]
    los, his = [], []
    for c in CONDS:
        s = summaries[c]
        lo, hi = wilson(s["n_success"], s["n_episodes"])
        los.append(rates[CONDS.index(c)] - lo)
        his.append(hi - rates[CONDS.index(c)])
    colors = [C["slate"], C["blue"], C["blue2"], C["amber"], C["dark"]]
    ax.bar(xs, rates, color=colors, alpha=.88,
           yerr=[los, his], capsize=4, ecolor=C["dark"], error_kw=dict(lw=1.1))
    ax.axhline(rates[0] + 0.10, color=C["red"], ls="--", lw=1.2,
               label="C1 threshold (BASE+10pp)")
    ax.set_xticks(xs)
    ax.set_xticklabels([c.replace("SCGR_", "") for c in CONDS], fontsize=9.5)
    ax.set_ylabel("success rate (3 seeds x 20 states)")
    ax.set_ylim(0, 1.05)
    ax.set_title("(a) Pre-registered conditions, Wilson 95% CI", fontsize=11.5)
    for x, r in zip(xs, rates):
        ax.text(x, r + .03, f"{r:.1%}", ha="center", fontsize=9)
    ax.legend(fontsize=9); ax.grid(axis="y", color=C["grid"], lw=0.9)

    ax = axes[1]
    w = 0.26
    for i, ts in enumerate(TRAIN_SEEDS):
        vals = [summaries[c]["by_seed"][str(ts)]["rate"] for c in CONDS[:4]]
        ax.bar(np.arange(4) + (i - 1) * w, vals, width=w,
               label=f"train seed {ts}", alpha=.9)
    ax.set_xticks(np.arange(4))
    ax.set_xticklabels([c.replace("SCGR_", "") for c in CONDS[:4]], fontsize=9.5)
    ax.set_ylabel("success rate"); ax.set_ylim(0, 1.05)
    ax.set_title("(b) Per training seed (C4: no seed may drop >10pp)", fontsize=11.5)
    ax.legend(fontsize=9); ax.grid(axis="y", color=C["grid"], lw=0.9)

    ax = axes[2]
    for c, col in zip(CONDS[:4], colors[:4]):
        e = [r["first_est_err"] for r in rows if r["method"] == c]
        ax.scatter(np.full(len(e), CONDS.index(c)) + np.random.default_rng(
            CONDS.index(c)).uniform(-.12, .12, len(e)), e,
            s=9, alpha=.35, color=col)
        ax.plot(CONDS.index(c), float(np.mean(e)), "o", color=col, ms=9,
                markeredgecolor="black", markeredgewidth=.8)
    ax.set_xticks(range(4))
    ax.set_xticklabels([c.replace("SCGR_", "") for c in CONDS[:4]], fontsize=9.5)
    ax.set_ylabel("first-frame goal estimate error (m)")
    ax.set_title("(c) Does recalibration actually reduce the error?", fontsize=11.5)
    ax.grid(axis="y", color=C["grid"], lw=0.9)
    fig.text(0.012, 0.975, "PJ7 · SCGR (PRE-REGISTERED)", fontsize=9,
             color=C["blue"], fontweight="bold", va="top")
    fig.text(0.012, 0.935,
             "Self-consistent first-frame visual goal recalibration",
             fontsize=15, fontweight="bold", color=C["ink"], va="top")
    fig.tight_layout(rect=(0, 0, 1, 0.87))
    FS.save(fig, out_path)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--conds", nargs="*", default=CONDS)
    ap.add_argument("--figures-only", action="store_true",
                    help="只从已有 eval_v3_scgr.json 重绘图，不重跑任何 rollout")
    args = ap.parse_args()
    if args.figures_only:
        with open(os.path.join(EVAL_DIR, "eval_v3_scgr.json"),
                  encoding="utf-8") as f:
            d = json.load(f)
        figure(d["summaries"], d["rollouts"],
               os.path.join(REPORT_DIR, "fig_v3_scgr.png"))
        print("[scgr] figures-only: eval JSON untouched", flush=True)
        return
    os.makedirs(EVAL_DIR, exist_ok=True)
    os.makedirs(REPORT_DIR, exist_ok=True)
    with open(os.path.join(EVAL_DIR, "scgr_preregistration.json"), "w",
              encoding="utf-8") as f:
        json.dump(PREREG, f, ensure_ascii=False, indent=2)

    device = torch.device(args.device if torch.cuda.is_available() else "cpu")
    ckpts = {s: os.path.join(ACT_DIR, f"act_call_n50_seed{s}.pt") for s in TRAIN_SEEDS}
    models = {}
    for s, p in ckpts.items():
        m, n, ck = _eval.load_model(p, device)
        models[s] = (m, n)
        print(f"[scgr] loaded {os.path.basename(p)} mode={ck['config'].get('mode')}",
              flush=True)

    env = make_env()
    rows, summaries = [], {}
    t0 = time.time()
    for cond in args.conds:
        by_seed, all_ok = {}, []
        for s in TRAIN_SEEDS:
            m, n = models[s]
            rs = [run_episode(env, m, n, device, sd, cond) for sd in TEST_SEEDS]
            for r in rs:
                r["train_seed"] = int(s)
            rows.extend(rs)
            k = sum(r["success"] for r in rs)
            by_seed[str(s)] = dict(n_success=k, rate=k / len(rs))
            all_ok.extend([r["success"] for r in rs])
            print(f"[scgr] {cond:12s} seed{s}: {k}/{len(rs)}", flush=True)
        summaries[cond] = dict(by_seed=by_seed, n_success=int(sum(all_ok)),
                               n_episodes=len(all_ok),
                               overall_rate=float(np.mean(all_ok)))
    env.close()

    # 配对 McNemar (按 train_seed + test_seed 严格配对)
    pairs = {(r["train_seed"], r["seed"]): {} for r in rows}
    for r in rows:
        pairs[(r["train_seed"], r["seed"])][r["method"]] = r["success"]
    b = sum(1 for v in pairs.values()
            if v.get("BASE") and not v.get("SCGR_MED"))
    c = sum(1 for v in pairs.values()
            if not v.get("BASE") and v.get("SCGR_MED"))
    p_med = mcnemar_exact(b, c)
    base = summaries["BASE"]["overall_rate"]
    criteria = dict(
        C1=any(summaries[k]["overall_rate"] >= base + 0.10
               for k in ("SCGR_MED", "SCGR_MEAN") if k in summaries),
        C2=p_med < 0.05,
        C3=("SCGR_JITTER" not in summaries or
            summaries["SCGR_JITTER"]["overall_rate"] <= base + 0.05),
        C4=all(summaries["SCGR_MED"]["by_seed"][str(s)]["rate"] >=
               summaries["BASE"]["by_seed"][str(s)]["rate"] - 0.10
               for s in TRAIN_SEEDS) if "SCGR_MED" in summaries else False)
    out = dict(preregistration=PREREG,
               config=dict(test_seeds=TEST_SEEDS, train_seeds=list(TRAIN_SEEDS),
                           k_augmentations=7, replan_every=1, max_steps=MAX_STEPS,
                           note="SCGR_TRUE uses cube_pos and is a post-hoc upper bound only"),
               summaries=summaries, mcnemar_med_vs_base=dict(
                   b_base_only=b, c_med_only=c, p_exact_two_sided=p_med),
               criteria=criteria, rollouts=rows, elapsed_sec=time.time() - t0)
    with open(os.path.join(EVAL_DIR, "eval_v3_scgr.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    figure(summaries, rows, os.path.join(REPORT_DIR, "fig_v3_scgr.png"))
    print("[scgr] rates", {k: round(v["overall_rate"], 4)
                           for k, v in summaries.items()}, flush=True)
    print("[scgr] mcnemar b/c/p", b, c, p_med, "criteria", criteria, flush=True)
    print(f"[scgr] {time.time()-t0:.1f}s -> eval_v3_scgr.json + fig_v3_scgr.png", flush=True)


if __name__ == "__main__":
    main()
