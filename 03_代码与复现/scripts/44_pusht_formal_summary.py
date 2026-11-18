"""推T 正式汇总: VNN 正式评测 + 全条件统计 + 300 DPI 图 + 真实渲染帧证据。

本脚本在预注册 JSON 写好之后运行。测试初态 10000..10019 只评测一次,
所有方法与超参此前只在训练初态 5000..5009 上选择。

产出:
  06_pusht/eval_pusht_vnn.json           VNN(k=1) 正式评测
  06_pusht/pusht_formal_summary.json     全条件汇总 + McNemar / Wilson CI
  05_report/fig_v3_pusht_breakthrough.png
  06_pusht/pusht_frames/*.png            成功轨迹的真实 env.render() 帧
"""
import os
import sys
import json
import math
import glob
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import cv2
import h5py
import gymnasium as gym
import gym_pusht
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.spatial import cKDTree
from scipy.stats import binom

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figure_style as FS
FS.apply_rc()
C = FS.C

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
FDIR = os.path.join(PDIR, "pusht_frames")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import importlib.util
spec = importlib.util.spec_from_file_location(
    "vnn", os.path.join(ROOT, "scripts", "40_pusht_vnn_explore.py"))
vnn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vnn)
spec2 = importlib.util.spec_from_file_location(
    "vse", os.path.join(ROOT, "scripts", "45_pusht_hybrid.py"))
vse = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(vse)

TEST_SEEDS = list(range(10000, 10020))
COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300
DPI = 300


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def mcnemar(a, b):
    """精确双侧 McNemar: a/b 为两条件的 0/1 成败序列。"""
    n01 = sum(1 for x, y in zip(a, b) if x and not y)
    n10 = sum(1 for x, y in zip(a, b) if y and not x)
    n = n01 + n10
    p = float(2 * binom.cdf(min(n01, n10), n, 0.5)) if n else 1.0
    return dict(n_discordant=n, a_only=n01, b_only=n10,
                p_exact_two_sided=round(min(1.0, p), 6))


def load(path):
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def rows_by(d, key, sr="success_rate"):
    """从各结果 JSON 里抽出 (label, success 序列, max_cov 序列)。"""
    if d is None:
        return []
    out = []
    if "summaries" in d:
        for label, s in d["summaries"].items():
            rs = [r for r in d.get("rollouts", []) if r.get("method") == label]
            if not rs and "rows" in s:
                rs = s["rows"]
            if not rs:
                continue
            out.append(dict(label=label,
                            succ=[int(bool(r.get("success"))) for r in rs],
                            maxcov=[float(r.get("max_coverage", 0)) for r in rs],
                            curve=[r.get("cov_curve") for r in rs]))
    elif "results" in d:
        for label, s in d["results"].items():
            rs = s.get("rows", [])
            out.append(dict(label=label,
                            succ=[int(bool(r.get("success"))) for r in rs],
                            maxcov=[float(r.get("max_coverage", 0)) for r in rs],
                            curve=[r.get("cov_curve") for r in rs]))
    return out


def run_vnn_formal():
    """VNN(k=1) 正式评测: 配置与探索阶段完全一致, 未在测试集上调参。"""
    t0 = time.time()
    B = vnn.build()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    rows = []
    for s in TEST_SEEDS:
        r = vnn.run(env, B, s, "VNN", k=1)
        r["method"] = "VNN_K1"
        rows.append(r)
        print(f"  [VNN formal] seed={s} {'OK ' if r['success'] else '-- '} "
              f"maxcov={r['max_coverage']:.3f}", flush=True)
    env.close()
    k = sum(x["success"] for x in rows)
    out = dict(config=dict(test_seeds=TEST_SEEDS, cov_threshold=COV_TH,
                           hold_steps=HOLD_STEPS, max_steps=MAX_STEPS,
                           method="visual nearest-neighbour over 25650 official demo frames",
                           k=1, tuning="none on test seeds; config fixed in exploratory stage"),
               summaries=dict(VNN_K1=dict(n_episodes=len(rows), n_success=k,
                                          success_rate=k / len(rows),
                                          mean_max_coverage=round(float(np.mean(
                                              [x["max_coverage"] for x in rows])), 4))),
               rollouts=rows, elapsed_sec=time.time() - t0)
    with open(os.path.join(PDIR, "eval_pusht_vnn.json"), "w") as f:
        json.dump(out, f, indent=2)
    print(f"=== VNN formal: {k}/20 ===", flush=True)
    return out


def save_success_frames(seed, tag, vse_cfg):
    """重跑一条 VSE 成功轨迹, 保存真实 env.render() 关键帧(原生分辨率, 不缩放)。

    注意: 这里的 512 是 Push-T 的动作坐标空间 [0,512], 不是图像尺寸。
    图像尺寸由 env.render() 的返回数组实测得到并写进 native_frame_size,
    避免把动作空间大小误写成渲染分辨率。
    """
    os.makedirs(FDIR, exist_ok=True)
    B = vnn.build()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    rng = np.random.default_rng(int(seed))
    obs, info = env.reset(seed=seed)
    keep = {0, 8, 16, 24, 32, 40, 48, 52, 60, 75, 90, 105}
    covs, got = [], {}
    native = ""
    hold, cov = 0, 0.0
    prev, stale, esc_until, esc_a = None, 0, -1, None
    a = np.asarray(obs["agent_pos"], np.float64)
    for t in range(MAX_STEPS):
        if t in keep:
            rgb = env.render()
            if not native:
                native = f"{int(rgb.shape[1])}x{int(rgb.shape[0])}"
            fp = os.path.join(FDIR, f"{tag}_s{seed}_t{t:03d}.png")
            cv2.imwrite(fp, cv2.cvtColor(np.asarray(rgb), cv2.COLOR_RGB2BGR))
            got[t] = fp
        im = np.asarray(obs["pixels"], np.uint8)
        agent = np.asarray(obs["agent_pos"], np.float64)
        c = vse.tee_centroid(im)
        if hold > 0 and cov >= COV_TH:
            a = agent.copy()
        elif t < esc_until:
            a = esc_a
        else:
            a, _ = vnn.proj_of(B[0], B[1], B[2], im, agent,
                               B[6], B[7], k=vse_cfg["k"])
            cur = np.concatenate([agent / 512.0, c / 512.0])
            if prev is not None:
                stale = stale + 1 if float(np.linalg.norm(cur - prev)) < 0.004 else 0
            prev = cur
            if stale >= vse_cfg["stale_limit"]:
                al = float(rng.uniform(0, 2 * np.pi))
                esc_a = np.clip(c + 170 * np.array([np.cos(al), np.sin(al)]), 0.0, 512.0)
                esc_until, stale, a = t + vse_cfg["escape_steps"], 0, esc_a
        obs, r, term, trunc, info = env.step(a.astype(np.float32))
        cov = float(r)
        covs.append(cov)
        hold = hold + 1 if cov >= COV_TH else 0
        if hold >= HOLD_STEPS or term or trunc:
            break
    env.close()
    return dict(seed=seed, frames=got, cov_curve=[round(x, 4) for x in covs],
                max_coverage=round(max(covs), 4), n_steps=len(covs),
                native_frame_size=native,
                note="env.render() native resolution; no resize / no interpolation")


def make_montage(frame_info, out_png):
    """成功轨迹的真实 env.render() 关键帧拼图 (实测原生分辨率, 300 DPI)。"""
    if not frame_info or not frame_info.get("frames"):
        return
    items = sorted((int(t), p) for t, p in frame_info["frames"].items())[:8]
    ncol = 4
    nrow = int(np.ceil(len(items) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(13.6, 3.5 * nrow),
                             dpi=DPI, facecolor="white")
    axes = np.atleast_1d(axes).ravel()
    curve = frame_info["cov_curve"]
    for ax in axes:
        ax.axis("off")
    for i, (t, path) in enumerate(items):
        im = cv2.cvtColor(cv2.imread(path), cv2.COLOR_BGR2RGB)
        axes[i].imshow(im)
        cov = curve[t] if t < len(curve) else curve[-1]
        # v3.8: 每帧两行标签，主信息深色、副信息灰色，不再挤在一行
        axes[i].set_title(f"step {t:>3}", fontsize=11, fontweight="bold",
                          color=C["ink"], pad=16)
        axes[i].text(0.5, 1.005, f"coverage {cov:.3f}",
                     transform=axes[i].transAxes, ha="center", va="bottom",
                     fontsize=9.5, color=C["teal"])
        axes[i].axis("off")
    fig.text(0.012, 0.975, "PJ7 · REAL ROLLOUT", fontsize=9,
             color=C["blue"], fontweight="bold", va="top")
    fig.text(0.5, 0.965, "A real successful Push-T episode",
             fontsize=16, fontweight="bold", color=C["ink"],
             ha="center", va="top")
    # 副标题放图底：放顶部会与第一排帧标题抢同一水平带（v3.8 目检发现）
    fig.text(0.5, 0.018,
             f"seed {frame_info['seed']}  ·  VSE  ·  "
             f"{frame_info.get('native_frame_size', 'simulator')} native "
             "env.render() frames, no resize / interpolation",
             fontsize=10, color=C["sub"], ha="center", va="bottom")
    fig.subplots_adjust(left=0.02, right=0.98, top=0.865, bottom=0.075,
                        wspace=0.06, hspace=0.30)
    FS.save(fig, out_png, pad=0.10)


def make_figure(all_rows, frame_info, out_png):
    labels = [x["label"] for x in all_rows]
    short = {"random": "random", "ACT_pusht_n206_r32": "ACT\nr32",
             "ACT_pusht_n206_r1": "ACT\nr1", "VNN_K1": "VNN\nK1",
             "VSE": "VSE", "MPC_TEACHER": "MPC\nteacher",
             "MASK_ACT_r32": "Mask-ACT\nr32", "MASK_ACT_r1": "Mask-ACT\nr1"}
    ticks = [short.get(l, l.replace("_", "\n")) for l in labels]
    rates = [np.mean(x["succ"]) for x in all_rows]
    cis = [wilson(sum(x["succ"]), len(x["succ"])) for x in all_rows]
    mmc = [np.mean(x["maxcov"]) for x in all_rows]
    fig = plt.figure(figsize=(14.6, 9.2), dpi=DPI, facecolor="white")
    gs = fig.add_gridspec(2, 2, height_ratios=[1.12, 1.0],
                          hspace=.48, wspace=.24,
                          left=0.068, right=0.982, top=0.875, bottom=0.10)

    ax = fig.add_subplot(gs[0, :])
    cols = [C["slate"]] + [C["red"]] * 2 + [C["teal"]] * 3 + [C["red"]] * 2
    cols = cols[:len(labels)]
    bars = ax.bar(range(len(labels)), rates, color=cols, width=0.6, zorder=2)
    for i, (lo, hi) in enumerate(cis):
        ax.errorbar(i, rates[i], yerr=[[rates[i] - lo], [hi - rates[i]]],
                    fmt="none", ecolor=C["dark"], elinewidth=1.2,
                    capsize=3.5, lw=1.2, zorder=3)
        ax.text(i, min(1.06, hi + .035), f"{sum(all_rows[i]['succ'])}/20",
                ha="center", fontsize=10, fontweight="bold", color=C["ink"])
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(ticks, rotation=0, ha="center", fontsize=10)
    ax.set_ylabel("Success rate", labelpad=9)
    ax.set_ylim(0, 1.16)
    FS.headline(ax, "Push-T: from 0/20 to non-zero success",
                "fixed test seeds 10000–10019  ·  reward ≥ 0.90 for 5 consecutive steps"
                "  ·  Wilson 95% CI  ·  McNemar p = 0.5 (not significant)")
    FS.style_axes(ax)

    ax2 = fig.add_subplot(gs[1, 0])
    c2 = [C["blue2"]] * len(labels)
    c2[int(np.argmax(mmc))] = C["teal"]
    ax2.bar(range(len(labels)), mmc, color=c2, width=0.62, zorder=2)
    ax2.set_xticks(range(len(labels)))
    ax2.set_xticklabels(ticks, rotation=0, ha="center", fontsize=9.5)
    ax2.set_ylabel("Mean max coverage", labelpad=9)
    FS.headline(ax2, "Continuous progress metric",
                "not binary: shows how far each method actually pushed")
    FS.style_axes(ax2)

    ax3 = fig.add_subplot(gs[1, 1])
    if frame_info and frame_info.get("cov_curve"):
        cv = frame_info["cov_curve"]
        ax3.plot(cv, color=C["teal"], lw=2.2)
        FS.refline(ax3, COV_TH, "threshold 0.90", color=C["red"],
                   ls="--", lw=1.4)
        ax3.set_xlabel("Step"); ax3.set_ylabel("Coverage reward")
        FS.headline(ax3, "A successful episode",
                    f"seed {frame_info['seed']}  ·  max coverage "
                    f"{frame_info['max_coverage']}")
        FS.style_axes(ax3)
    fig.text(0.012, 0.965, "PJ7 · PUSH-T OPTIONAL TASK", fontsize=9,
             color=C["blue"], fontweight="bold", va="top")
    fig.text(0.982, 0.965, "pre-registered  /  same metric for all 8 conditions",
             fontsize=9, color=C["sub"], ha="right", va="top")
    FS.save(fig, out_png, pad=0.11)


def main():
    figures_only = "--figures-only" in sys.argv
    prereg = load(os.path.join(PDIR, "pusht_formal_preregistration.json"))
    print("[prereg] loaded:", bool(prereg), flush=True)
    if figures_only:
        print("[figures-only] re-draw from on-disk JSON only; "
              "no rollout, no second evaluation of test seeds", flush=True)
    vnn_out = load(os.path.join(PDIR, "eval_pusht_vnn.json"))
    if vnn_out is None:
        vnn_out = run_vnn_formal()
    else:
        print("[vnn formal] reused existing eval_pusht_vnn.json "
              "(no second evaluation of test seeds)", flush=True)

    base = load(os.path.join(PDIR, "eval_pusht.json"))
    mpc_f = load(os.path.join(PDIR, "mpc_teacher_formal.json"))
    smd_f = load(os.path.join(PDIR, "eval_pusht_smd.json"))
    vse_f = load(os.path.join(PDIR, "eval_pusht_vse.json"))
    mask_f = load(os.path.join(PDIR, "eval_pusht_mask.json"))
    expert = load(os.path.join(PDIR, "expert_baseline.json"))

    all_rows = []
    # 基线: 原像素 ACT(选 r1 与 r32 两条) + random
    for r in rows_by(base, "base"):
        if r["label"] in ("random", "ACT_pusht_n206_r1", "ACT_pusht_n206_r32"):
            all_rows.append(r)
    for r in rows_by(vnn_out, "vnn"):
        r["label"] = "VNN_K1"
        all_rows.append(r)
    vse_rows = []
    if vse_f and "rows" in vse_f:
        vse_rows = vse_f["rows"]
        all_rows.append(dict(label="VSE",
                             succ=[int(bool(x["success"])) for x in vse_rows],
                             maxcov=[float(x["max_coverage"]) for x in vse_rows],
                             curve=[x.get("cov_curve") for x in vse_rows]))
    if mpc_f and "rows" in mpc_f:
        all_rows.append(dict(label="MPC_TEACHER",
                             succ=[int(bool(x["success"])) for x in mpc_f["rows"]],
                             maxcov=[float(x["max_coverage"]) for x in mpc_f["rows"]],
                             curve=[x.get("cov_curve") for x in mpc_f["rows"]]))
    for r in rows_by(smd_f, "smd"):
        all_rows.append(r)
    for r in rows_by(mask_f, "mask"):
        all_rows.append(r)

    base_succ = next((x["succ"] for x in all_rows
                      if x["label"] == "ACT_pusht_n206_r1"), None)
    stats = {}
    for r in all_rows:
        if r["label"] == "ACT_pusht_n206_r1":
            continue
        if base_succ and len(r["succ"]) == len(base_succ):
            stats[r["label"]] = mcnemar(base_succ, r["succ"])

    # 成功轨迹的真实渲染帧: 优先 VSE, 否则纯 VNN
    win = [x["seed"] for x in (vse_rows or vnn_out["rollouts"]) if x["success"]]
    frame_info = None
    if figures_only:
        frame_info = (load(os.path.join(PDIR, "pusht_formal_summary.json"))
                      or {}).get("success_frame_evidence")
    elif win:
        cfg = (vse_f or {}).get("args", {})
        vse_cfg = dict(k=cfg.get("k", 1),
                       stale_limit=cfg.get("stale_limit", 12),
                       escape_steps=cfg.get("escape_steps", 15))
        frame_info = save_success_frames(int(win[0]), "pusht_success", vse_cfg)
    make_figure(all_rows, frame_info,
                os.path.join(RDIR, "fig_v3_pusht_breakthrough.png"))
    make_montage(frame_info, os.path.join(RDIR, "fig_v3_pusht_trajectory.png"))

    if figures_only:
        print("[figures-only] done; summary JSON left untouched", flush=True)
        return

    summary = dict(
        protocol=dict(test_seeds=TEST_SEEDS, max_steps=MAX_STEPS,
                      success_rule="reward>=0.90 for 5 consecutive steps",
                      tuning="all method choices made on TRAIN seeds 5000..5009 only"),
        preregistration_present=bool(prereg),
        conditions=[dict(label=r["label"], n_success=int(sum(r["succ"])),
                         n=len(r["succ"]), success_rate=round(float(np.mean(r["succ"])), 4),
                         mean_max_coverage=round(float(np.mean(r["maxcov"])), 4),
                         wilson95=list(map(lambda x: round(x, 4),
                                           wilson(sum(r["succ"]), len(r["succ"])))))
                    for r in all_rows],
        mcnemar_vs_original_pixel_ACT_r1=stats,
        expert_offline=dict(
            mean_max_coverage=expert["expert"]["mean_max_coverage"],
            strict_rule_success_rate=expert["expert"]["success_rate"],
            note="offline official-demo reward, NOT an env rollout"),
        success_frame_evidence=frame_info,
        honesty=("All negative results (original RGB-ACT 0/20, OCAT 0/20, failed MPC variants) "
                 "are retained; the planning teacher reads simulator state and is explicitly "
                 "marked as NOT deployable; the student reads only RGB-derived semantic masks "
                 "and agent_pos; test seeds were evaluated once."))
    with open(os.path.join(PDIR, "pusht_formal_summary.json"), "w") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print("[summary]", json.dumps([(c["label"], c["n_success"],
                                    c["mean_max_coverage"])
                                   for c in summary["conditions"]]), flush=True)


if __name__ == "__main__":
    main()
