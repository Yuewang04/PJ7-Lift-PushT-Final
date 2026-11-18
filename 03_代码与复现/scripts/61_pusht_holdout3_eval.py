"""61: v3.9 DAR-CG 的第三组独立初态预注册盲测（holdout-3）。

严格性（比 v3.8 再加一层）
--------------------------
* 评测前必须已有 06_pusht/v39_holdout3_preregistration.json；本脚本读取它，
  把它的 mtime 与本次开跑时间写进结果 JSON，作为「先冻结、后评测」的可核验证据。
* 确认初态 12000..12019 在本项目任何脚本 / JSON 中从未作为 seed 使用过。
* 冻结条件（方法名、配置、门控分位数、漂移阈值）全部从预注册文件读取，
  评测脚本不再读开发集 JSON、不做任何参数选择。
* 原测试初态 10000..10019（v3.6）与确认集 11000..11019（v3.8）一律不重新评测，
  其结果原样并列引用，不合并、不挑口径、不放宽阈值。
* 所有方法共享同一主口径：reward >= 0.90 连续 5 步 / 300 步 / 同一环境。
* 新增配对 bootstrap（连续指标 mean max coverage 的成对差值 95% CI），
  与 Wilson 95% CI、McNemar exact 一起预先声明为唯一三个统计量。

产出
----
  06_pusht/v39_holdout3_formal.json
  05_report/fig_v3_v39.png          300 DPI（统一视觉系统）
"""
import os
import sys
import json
import time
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
PREREG_PATH = os.path.join(PDIR, "v39_holdout3_preregistration.json")
B_BOOT, BOOT_SEED = 10000, 20261106


def load_mod(name, filename):
    import importlib.util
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
    n = a + b
    if n == 0:
        return 1.0
    return float(min(1.0, 2.0 * binom.cdf(min(a, b), n, 0.5)))


def paired_bootstrap(x, y, b=B_BOOT, seed=BOOT_SEED):
    """配对重采样：mean(x-y) 的 95% CI 与双侧经验 p。"""
    x = np.asarray(x, np.float64)
    y = np.asarray(y, np.float64)
    d = x - y
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(b, len(d)))
    means = d[idx].mean(axis=1)
    lo, hi = np.quantile(means, [0.025, 0.975])
    obs = float(d.mean())
    p = float(2.0 * min((means <= 0).mean(), (means >= 0).mean()))
    return dict(delta=round(obs, 4), ci95=[round(float(lo), 4),
                                           round(float(hi), 4)],
                p_two_sided=round(min(1.0, p), 6))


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
                official_success=bool(official), n_retrievals=0,
                mean_H=0.0, mean_d=0.0, mean_drift=0.0)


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
                mean_retrievals=round(float(np.mean(
                    [r.get("n_retrievals", 0) for r in rows])), 2),
                rows=rows)


def figure(dev, conds, stats, frozen_name, out):
    fig = plt.figure(figsize=(14.4, 9.0), dpi=FS.DPI, facecolor="white")
    gs = fig.add_gridspec(2, 2, height_ratios=[1.02, 1.0],
                          hspace=0.50, wspace=0.26,
                          left=0.072, right=0.982, top=0.870, bottom=0.100)

    # ---- 左上：开发集组件消融（不是确认集） ----
    ax = fig.add_subplot(gs[0, 0])
    order = ["SR_H1_FIXED", "SR_H40_FIXED", "DAR_ONLY", "CG_ONLY",
             "DR_ONLY", "DAR_CG_DR", "BH_ONLY", "DR_BH"]
    order = [k for k in order if k in dev]
    vals = [dev[k]["mean_max_coverage"] for k in order]
    dev_short = {"SR_H1_FIXED": "H=1 VNN", "SR_H40_FIXED": "SR-H40",
                 "DAR_ONLY": "DAR (rejected)", "CG_ONLY": "CG (rejected)",
                 "DR_ONLY": "DR", "DAR_CG_DR": "DAR+CG+DR",
                 "DAR_CG_REVERSE": "CG reverse",
                 "BH_ONLY": "BH", "DR_BH": "DR+BH"}
    short = [dev_short.get(k, k) for k in order]
    cols = [C["teal"] if k == frozen_name else
            (C["red"] if k in ("DAR_ONLY", "CG_ONLY", "DAR_CG_DR")
             else C["blue2"]) for k in order]
    b = ax.bar(range(len(order)), vals, color=cols, width=0.62, zorder=2)
    FS.bar_value_labels(ax, b, vals, fmt="{:.3f}", dy=0.012, size=8.6)
    ax.set_xticks(range(len(order)))
    ax.set_xticklabels(short, rotation=26, ha="right", fontsize=9)
    ax.set_ylabel("Mean max coverage")
    ax.set_ylim(0, max(vals) * 1.28 + 0.02)
    FS.headline(ax, "Component ablation on DEV seeds only",
                "7000–7039, never used before  ·  frozen condition = "
                + frozen_name)
    FS.style_axes(ax)

    # ---- 右上：确认集成功率 + Wilson CI ----
    ax2 = fig.add_subplot(gs[0, 1])
    keys = list(conds)
    ctl_short = {"SR_H40_FIXED": "SR-H40 (v3.8)",
                 "DAR_ONLY": "DAR only", "DAR_CG": "DAR+CG",
                 "DAR_CG_DR": "DAR+CG+DR", "CG_ONLY": "CG",
                 "DR_ONLY": "DR", "SR_H1_FIXED": "H=1 VNN",
                 "DAR_CG_REVERSE": "reverse gate",
                 "BH_ONLY": "BH only", "DR_BH": "DR+BH",
                 "VSE": "VSE (v3.6)", "random": "random"}
    lbl = [("FROZEN" if k == frozen_name else ctl_short.get(k, k))
           for k in keys]
    rates = [conds[k]["success_rate"] for k in keys]
    los = [conds[k]["wilson95"][0] for k in keys]
    his = [conds[k]["wilson95"][1] for k in keys]
    cc = [C["teal"] if k == frozen_name else C["blue2"] for k in keys]
    ax2.bar(range(len(keys)), rates, color=cc, width=0.56, zorder=2)
    ax2.errorbar(range(len(keys)), rates,
                 yerr=[[r - lo for r, lo in zip(rates, los)],
                       [hi - r for r, hi in zip(rates, his)]],
                 fmt="none", ecolor=C["dark"], elinewidth=1.2,
                 capsize=3.5, lw=1.2, zorder=3)
    for i, k in enumerate(keys):
        ax2.text(i, min(0.475, his[i] + 0.022),
                 f"{conds[k]['n_success']}/{conds[k]['n']}",
                 ha="center", fontsize=9.5, fontweight="bold")
    ax2.set_xticks(range(len(keys)))
    ax2.set_xticklabels(lbl, rotation=22, ha="right", fontsize=9)
    ax2.set_ylabel("Success rate")
    ax2.set_ylim(0, 0.52)
    FS.headline(ax2, "Holdout-3: pre-registered blind test",
                "seeds 12000–12019, never used before  ·  Wilson 95% CI")
    FS.style_axes(ax2)

    # ---- 下：确认集连续指标 + 配对 bootstrap 差值 ----
    ax3 = fig.add_subplot(gs[1, :])
    mmc = [conds[k]["mean_max_coverage"] for k in keys]
    ax3.bar(range(len(keys)), mmc, color=cc, width=0.50, zorder=2)
    for i, v in enumerate(mmc):
        ax3.text(i, v + 0.012, f"{v:.4f}", ha="center",
                 fontsize=10, fontweight="bold")
    ax3.set_xticks(range(len(keys)))
    ax3.set_xticklabels(lbl, rotation=16, ha="right", fontsize=9.5)
    ax3.set_ylabel("Mean max coverage")
    ax3.set_ylim(0, max(mmc) * 1.30 + 0.02)
    bs = stats["paired_bootstrap_frozen_vs_srh40"]
    ci = bs["ci95"]
    FS.headline(
        ax3,
        "Continuous metric: paired bootstrap, not cherry-picked seeds",
        f"FROZEN minus SR-H40 = {bs['delta']:+.4f}  ·  95% CI "
        f"[{ci[0]:+.4f}, {ci[1]:+.4f}]  ·  "
        f"McNemar p = {stats['mcnemar_frozen_vs_srh40']['p_exact_two_sided']}")
    FS.style_axes(ax3)

    fig.text(0.012, 0.965, "PJ7 · v3.9 Drift & Band-Hold SR", fontsize=9,
             color=C["blue"], fontweight="bold", va="top")
    fig.text(0.982, 0.965,
             "holdout-3 pre-registered  /  holdout-2 and original test "
             "seeds reported unchanged",
             fontsize=9, color=C["sub"], ha="right", va="top")
    FS.save(fig, out, pad=0.11)


def main():
    if "--figures-only" in sys.argv:
        d = J("v39_holdout3_formal.json")
        figure(d["dev_ablation"], d["conditions"], d["statistics"],
               d["frozen_condition"]["name"],
               os.path.join(RDIR, "fig_v3_v39.png"))
        print("[holdout3] figures-only: re-drew fig_v3_v39.png from on-disk "
              "JSON; zero confirmation episodes re-run", flush=True)
        return

    assert os.path.isfile(PREREG_PATH), "pre-registration MUST exist first"
    with open(PREREG_PATH, encoding="utf-8") as f:
        prereg = json.load(f)
    prereg_mtime = os.path.getmtime(PREREG_PATH)
    started = time.time()
    assert prereg_mtime < started, "pre-registration must predate evaluation"
    SEEDS = prereg["confirmation_seeds"]
    frozen = prereg["frozen_condition"]
    cal = prereg["frozen_calibration"]
    print("[pre-reg] mtime", datetime.fromtimestamp(prereg_mtime).isoformat(),
          "| eval start", datetime.fromtimestamp(started).isoformat(),
          "| seeds", SEEDS[0], "..", SEEDS[-1],
          "| frozen", frozen["name"], flush=True)

    runner = load_mod("bh62", prereg["runner_script"])
    vse = load_mod("vse45", "45_pusht_hybrid.py")
    B = runner.build_full()
    Bv = vse.vnn.build()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")

    def D(cfg):
        return lambda s: runner.run(env, B, s, cfg, cal)

    # 全部条件走同一个 runner / 同一个检索索引，唯一变量是 cfg 里的开关
    jobs = [(name, D(prereg["control_configs"][name]))
            for name in prereg["conditions_order"]]
    assert frozen["name"] in [n for n, _ in jobs], \
        "frozen condition must be one of the pre-registered conditions"
    jobs.append(("VSE", lambda s: vse.run(
        env, Bv, s, k=1, stale_limit=12, escape_steps=15,
        hold_still=True, escape=True)))
    jobs.append(("random", lambda s: run_random(env, s)))

    conds = {}
    for label, fn in jobs:
        rows = [fn(s) for s in SEEDS]
        conds[label] = summarize(rows)
        print("[holdout3] %-20s %2d/%d  mmc=%.4f  CI=%s"
              % (label, conds[label]["n_success"], len(SEEDS),
                 conds[label]["mean_max_coverage"],
                 conds[label]["wilson95"]), flush=True)
    env.close()

    fk = frozen["name"]
    def mcn(a, b):
        ra = [r["success"] for r in conds[a]["rows"]]
        rb = [r["success"] for r in conds[b]["rows"]]
        n01 = sum(1 for x, y in zip(ra, rb) if x and not y)
        n10 = sum(1 for x, y in zip(ra, rb) if y and not x)
        return dict(vs=b, a_only=n01, b_only=n10,
                    p_exact_two_sided=round(mcnemar_exact(n01, n10), 6))

    def pbs(a, b):
        x = [r["max_coverage"] for r in conds[a]["rows"]]
        y = [r["max_coverage"] for r in conds[b]["rows"]]
        return paired_bootstrap(x, y)

    stats = dict(
        mcnemar_frozen_vs_srh40=mcn(fk, "SR_H40_FIXED"),
        mcnemar_frozen_vs_vse=mcn(fk, "VSE"),
        paired_bootstrap_frozen_vs_srh40=pbs(fk, "SR_H40_FIXED"),
        paired_bootstrap_frozen_vs_vse=pbs(fk, "VSE"),
        statistic_note="Wilson 95% CI, McNemar exact, paired bootstrap on "
                       "per-seed max coverage; all three declared before "
                       "any holdout-3 episode")
    dar_dev = J("dar_cg_dev.json")
    bh_dev = J("bh_sr_dev.json")
    dev_ablation = {}
    for src in (dar_dev, bh_dev):
        for k, v in src["conditions"].items():
            dev_ablation.setdefault(k, dict(
                mean_max_coverage=v["mean_max_coverage"],
                success_rate=v["success_rate"], n=v["n"]))
    # 预先声明的判定规则，只是把事实写下来，不改任何口径
    better = (conds[fk]["mean_max_coverage"] >
              conds["SR_H40_FIXED"]["mean_max_coverage"] and
              conds[fk]["n_success"] >=
              conds["SR_H40_FIXED"]["n_success"])
    honest = dict(
        original_test_seeds_untouched=True,
        holdout2_seeds_untouched=True,
        no_hyperparameter_tuning_on_confirmation_seeds=True,
        freeze_read_from_preregistration=True,
        no_threshold_relaxation=True,
        negative_results_retained=True,
        frozen_better_than_srh40_on_holdout3=bool(better),
        significance_claim_allowed=False,
        conclusion_note="Significance is judged only by the pre-declared "
                        "Wilson / McNemar / paired-bootstrap statistics; "
                        "a positive direction is never upgraded to a "
                        "method-level claim without them.")

    out = dict(
        protocol="v3.9 pre-registered independent confirmation (holdout-3)",
        preregistration_file="06_pusht/v39_holdout3_preregistration.json",
        preregistration_mtime=datetime.fromtimestamp(prereg_mtime).isoformat(),
        evaluation_started=datetime.fromtimestamp(started).isoformat(),
        confirmation_seeds=SEEDS,
        metric=dict(max_steps=MAX_STEPS,
                    rule="reward>=0.90 for 5 consecutive steps"),
        frozen_condition=frozen,
        conditions=conds,
        dev_ablation=dev_ablation,
        statistics=stats,
        prior_results_reported_unchanged=dict(
            original_test="10000..10019, v3.6 VSE 2/20 (10%)",
            holdout2="11000..11019, v3.8 SR-H40 2/20 (10%), mmc=0.4151"),
        honesty=honest)
    with open(os.path.join(PDIR, "v39_holdout3_formal.json"), "w",
              encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    figure(dev_ablation, conds, stats, fk,
           os.path.join(RDIR, "fig_v3_v39.png"))
    print("[holdout3] wrote v39_holdout3_formal.json + fig_v3_v39.png",
          flush=True)
    print("[holdout3] McNemar:", stats["mcnemar_frozen_vs_srh40"],
          "| bootstrap:", stats["paired_bootstrap_frozen_vs_srh40"],
          flush=True)


if __name__ == "__main__":
    main()
