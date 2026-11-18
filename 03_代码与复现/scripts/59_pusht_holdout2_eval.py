"""59: SR-H 的独立确认集正式评测（v3.8，预注册驱动）。

严格性
------
* 评测前必须先有 06_pusht/srh_holdout2_preregistration.json；本脚本读取它、
  把它的 mtime 与本次开跑时间写进结果 JSON，作为「先冻结、后评测」的可核验证据。
* 确认初态 11000..11019 在本项目任何脚本中从未使用过。
* 原测试初态 10000..10019 的 v3.6 结果原样保留、并列呈现，
  不重新评测、不合并、不挑口径。
* 所有方法共享同一主口径：reward >= 0.90 连续 5 步 / 300 步 / 同一环境。
* 超参 H=40 只在训练初态 5000..5009 上选定，确认集上不再调任何参数。

产出
----
  06_pusht/srh_holdout2_formal.json
  05_report/fig_v3_srh.png          300 DPI（统一视觉系统）
"""
import os
import sys
import json
import time
import importlib.util
from datetime import datetime

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import gymnasium as gym
import gym_pusht
from scipy.stats import binom
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
SDIR = os.path.join(ROOT, "scripts")
sys.path.insert(0, SDIR)
import figure_style as FS
FS.apply_rc()
C = FS.C

COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300
PREREG_PATH = os.path.join(PDIR, "srh_holdout2_preregistration.json")


def load_mod(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SDIR, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (float(max(0.0, c - h)), float(min(1.0, c + h)))


def mcnemar_exact(a, b):
    """a: 方法A成功&B失败；b: A失败&B成功；双边精确二项检验。"""
    n = a + b
    if n == 0:
        return 1.0
    return float(min(1.0, 2.0 * binom.cdf(min(a, b), n, 0.5)))


def run_random(env, seed):
    rng = np.random.default_rng(int(seed))
    obs, info = env.reset(seed=seed)
    hold = max_hold = 0
    max_cov = cov = 0.0
    official = success = False
    for t in range(MAX_STEPS):
        a = rng.uniform(0.0, 512.0, size=2)
        obs, r, term, trunc, info = env.step(a.astype(np.float32))
        cov = float(r)
        max_cov = max(max_cov, cov)
        official = official or bool(info.get("is_success", False))
        hold = hold + 1 if cov >= COV_TH else 0
        max_hold = max(max_hold, hold)
        if hold >= HOLD_STEPS:
            success = True
            break
        if term or trunc:
            break
    return dict(seed=int(seed), success=bool(success), steps=t + 1,
                max_coverage=round(max_cov, 4), max_hold=int(max_hold),
                official_success=bool(official))


def summarize(rows):
    n = len(rows)
    k = sum(bool(r["success"]) for r in rows)
    lo, hi = wilson(k, n)
    return dict(n=n, n_success=k, success_rate=round(k / n, 4),
                wilson95=[round(lo, 4), round(hi, 4)],
                mean_max_coverage=round(float(np.mean(
                    [r["max_coverage"] for r in rows])), 4),
                n_official_success=sum(bool(r["official_success"])
                                       for r in rows),
                rows=rows)


def figure(train_scan, conds, stats, out):
    """左：训练初态 H 扫描；右上：确认集成功率；右下：机制消融。"""
    fig = plt.figure(figsize=(14.4, 9.0), dpi=FS.DPI, facecolor="white")
    gs = fig.add_gridspec(2, 2, height_ratios=[1.05, 1.0],
                          hspace=0.48, wspace=0.26,
                          left=0.072, right=0.982, top=0.875, bottom=0.095)

    # ---- 训练初态：H 扫描 ----
    ax = fig.add_subplot(gs[0, :])
    hs = [x["H"] for x in train_scan]
    mmc = [x["mmc"] for x in train_scan]
    srs = [x["sr"] for x in train_scan]
    ax.plot(hs, mmc, "o-", color=C["blue"], lw=2.3, ms=7, zorder=3,
            label="mean max coverage (TRAIN seeds 5000–5009)")
    ax.axhline(0.6832, color=C["red"], ls="--", lw=1.5, zorder=1)
    ax.text(0.995, 0.6832 + 0.012,
            "v3.7 ceiling 0.6832 (all six teacher families)",
            transform=ax.get_yaxis_transform(), ha="right", va="bottom",
            fontsize=9, color=C["red"])
    best = max(train_scan, key=lambda x: x["mmc"])
    ax.plot([best["H"]], [best["mmc"]], "o", color=C["teal"],
            ms=13, zorder=4)
    ax.annotate(f"H={best['H']}  →  {best['mmc']:.4f}  (TRAIN only)",
                xy=(best["H"], best["mmc"]),
                xytext=(68, 0.845),
                fontsize=10, fontweight="bold", color=C["teal"],
                arrowprops=dict(arrowstyle="->", color=C["teal"], lw=1.3))
    ax2 = ax.twinx()
    ax2.bar(hs, srs, width=3.2, color=C["teal2"], alpha=0.42, zorder=0)
    ax2.set_ylabel("TRAIN success rate", color=C["teal"])
    ax2.set_ylim(0, 0.62)
    ax2.tick_params(axis="y", colors=C["teal"])
    ax2.grid(False)
    ax.set_xlabel("Replay horizon H (consecutive demo actions per retrieval)")
    ax.set_ylabel("Mean max coverage")
    ax.set_ylim(0, 0.92)
    FS.headline(ax, "A real mechanism gain on TRAIN seeds, a clear transfer gap",
                "H = 1 is the single-step VNN control  ·  H = 40 frozen before "
                "confirmation  ·  the 0.6832 wall is a TRAIN-seed number only")
    FS.style_axes(ax)

    # ---- 确认集成功率 ----
    ax3 = fig.add_subplot(gs[1, 0])
    labels = [k.replace("SR_H40_K1_global", "SR-H40 (new)")
              .replace("SR_H1_K1_global", "SR-H1 = VNN")
              .replace("SR_H40_K1_follow", "SR-H40 follow")
              for k in conds]
    short = [l.replace("SR-H40 follow", "follow ablation") for l in labels]
    rates = [conds[k]["success_rate"] for k in conds]
    los = [conds[k]["wilson95"][0] for k in conds]
    his = [conds[k]["wilson95"][1] for k in conds]
    cols = [C["teal"] if k == "SR_H40_K1_global" else C["blue2"]
            for k in conds]
    bars = ax3.bar(range(len(conds)), rates, color=cols, width=0.58, zorder=2)
    ax3.errorbar(range(len(conds)), rates,
                 yerr=[[r - lo for r, lo in zip(rates, los)],
                       [hi - r for r, hi in zip(rates, his)]],
                 fmt="none", ecolor=C["dark"], elinewidth=1.2,
                 capsize=3.5, lw=1.2, zorder=3)
    for i, (k, r) in enumerate(zip(conds, rates)):
        ax3.text(i, min(0.355, his[i] + 0.025),
                 f"{conds[k]['n_success']}/{conds[k]['n']}",
                 ha="center", fontsize=10, fontweight="bold")
    ax3.set_xticks(range(len(short)))
    ax3.set_xticklabels(short, rotation=18, ha="right", fontsize=9.5)
    ax3.set_ylabel("Success rate")
    ax3.set_ylim(0, 0.38)
    FS.headline(ax3, "Independent confirmation set",
                "seeds 11000–11019, never used before  ·  Wilson 95% CI  ·  "
                "SR-H40 coverage 0.4151 vs TRAIN 0.7269")
    FS.style_axes(ax3)

    # ---- 机制消融 ----
    ax4 = fig.add_subplot(gs[1, 1])
    ab = stats["train_ablations"]
    names = ["global\nk = 1", "global\nk = 4", "local\nfollow"]
    vals = [ab["global"], ab["k4"], ab["follow"]]
    b = ax4.bar(names, vals,
                color=[C["teal"], C["blue3"], C["blue3"]],
                width=0.5, zorder=2)
    FS.bar_value_labels(ax4, b, vals, fmt="{:.4f}", dy=0.012, size=10)
    ax4.set_ylim(0, 0.86)
    ax4.set_ylabel("Mean max coverage (TRAIN)")
    FS.headline(ax4, "What actually matters",
                "global re-retrieval + one unbroken demo chunk")
    FS.style_axes(ax4)

    fig.text(0.012, 0.965, "PJ7 · v3.8 SR-H", fontsize=9,
             color=C["blue"], fontweight="bold", va="top")
    fig.text(0.982, 0.965,
             "pre-registered holdout-2  /  original test seeds reported unchanged",
             fontsize=9, color=C["sub"], ha="right", va="top")
    FS.save(fig, out, pad=0.11)


def train_scan_points():
    pts = []
    for fn in ("srh_train_tune.json", "srh_train_tune_largeH.json"):
        d = J(fn)
        for key, v in d["conditions"].items():
            pts.append(dict(H=v["H"], mmc=v["mean_max_coverage"],
                            sr=v["success_rate"], key=key))
    return sorted({p["H"]: p for p in pts}.values(), key=lambda x: x["H"])


def main():
    if "--figures-only" in sys.argv:
        d = J("srh_holdout2_formal.json")
        figure(d["train_horizon_scan"], d["conditions"], d["statistics"],
               os.path.join(RDIR, "fig_v3_srh.png"))
        print("[holdout2] figures-only: re-drew fig_v3_srh.png from on-disk "
              "JSON; zero confirmation episodes re-run", flush=True)
        return
    assert os.path.isfile(PREREG_PATH), "pre-registration MUST exist first"
    with open(PREREG_PATH, encoding="utf-8") as f:
        prereg = json.load(f)
    prereg_mtime = os.path.getmtime(PREREG_PATH)
    started = time.time()
    SEEDS = prereg["confirmation_seeds"]
    print("[pre-reg] mtime", datetime.fromtimestamp(prereg_mtime).isoformat(),
          "| eval start", datetime.fromtimestamp(started).isoformat(),
          "| seeds", SEEDS[0], "..", SEEDS[-1], flush=True)
    assert prereg_mtime < started, "pre-registration must predate evaluation"

    srh = load_mod("srh58", "58_pusht_srh.py")
    vse = load_mod("vse45", "45_pusht_hybrid.py")
    Bs, Bv = srh.build(), vse.vnn.build()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    conds = {}

    jobs = [
        ("SR_H40_K1_global", lambda s: srh.run(env, Bs, s, 40, 1, "global")),
        ("SR_H1_K1_global", lambda s: srh.run(env, Bs, s, 1, 1, "global")),
        ("VSE", lambda s: vse.run(env, Bv, s, k=1, stale_limit=12,
                                  escape_steps=15, hold_still=True,
                                  escape=True)),
        ("SR_H40_K1_follow", lambda s: srh.run(env, Bs, s, 40, 1, "follow")),
        ("random", lambda s: run_random(env, s)),
    ]
    for label, fn in jobs:
        rows = [fn(s) for s in SEEDS]
        conds[label] = summarize(rows)
        print(f"[holdout2] {label:20s} "
              f"{conds[label]['n_success']}/{len(SEEDS)}  "
              f"mmc={conds[label]['mean_max_coverage']:.4f}  "
              f"CI={conds[label]['wilson95']}", flush=True)
    env.close()

    def mcn(key_a, key_b):
        a = [r["success"] for r in conds[key_a]["rows"]]
        b = [r["success"] for r in conds[key_b]["rows"]]
        n01 = sum(1 for x, y in zip(a, b) if x and not y)
        n10 = sum(1 for x, y in zip(a, b) if y and not x)
        return dict(vs=key_b, a_only=n01, b_only=n10,
                    p_exact_two_sided=round(mcnemar_exact(n01, n10), 6))

    scan = train_scan_points()
    abl = {
        "global": float(next(p["mmc"] for p in scan if p["H"] == 40)),
        "k4": J("srh_train_ablation_k4.json")["conditions"][
            "SR_H40_K4_global"]["mean_max_coverage"],
        "follow": J("srh_train_ablation_follow.json")["conditions"][
            "SR_H40_K1_follow"]["mean_max_coverage"],
    }
    stats = dict(
        mcnemar_srh40_vs_srh1=mcn("SR_H40_K1_global", "SR_H1_K1_global"),
        mcnemar_srh40_vs_vse=mcn("SR_H40_K1_global", "VSE"),
        train_ablations=abl,
        v37_train_wall=0.6832,
        original_test_set_unchanged=dict(
            seeds="10000..10019", best_deployable="VSE 2/20 (10%)",
            wilson95=[0.0279, 0.3010], mcnemar_p=0.5))
    out = dict(
        protocol="v3.8 pre-registered independent confirmation (holdout-2)",
        preregistration_file="06_pusht/srh_holdout2_preregistration.json",
        preregistration_mtime=datetime.fromtimestamp(prereg_mtime).isoformat(),
        evaluation_started=datetime.fromtimestamp(started).isoformat(),
        confirmation_seeds=SEEDS,
        metric=dict(max_steps=MAX_STEPS,
                    rule="reward>=0.90 for 5 consecutive steps"),
        conditions=conds, train_horizon_scan=scan, statistics=stats,
        honesty=dict(
            original_test_seeds_untouched=True,
            no_hyperparameter_tuning_on_confirmation_seeds=True,
            no_threshold_relaxation=True,
            negative_results_retained=True,
            v37_wall_exceeded_on_train=bool(abl["global"] > 0.6832)))
    with open(os.path.join(PDIR, "srh_holdout2_formal.json"), "w",
              encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    figure(scan, conds, stats, os.path.join(RDIR, "fig_v3_srh.png"))
    print("[holdout2] wrote srh_holdout2_formal.json + fig_v3_srh.png",
          flush=True)
    print("[holdout2] McNemar:", stats["mcnemar_srh40_vs_srh1"],
          stats["mcnemar_srh40_vs_vse"], flush=True)


if __name__ == "__main__":
    main()
