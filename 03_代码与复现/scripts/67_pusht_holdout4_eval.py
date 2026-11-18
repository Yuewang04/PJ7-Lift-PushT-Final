"""67 · v3.10 — fourth independent seed block, pre-registered blind test.

Strictness (inherits v3.8 / v3.9 and adds another layer)
--------------------------------------------------------
* 06_pusht/v310_holdout4_preregistration.json must exist BEFORE this runs;
  its mtime and this run's start time are both written to the result JSON.
* Seeds 13000..13019 hard-asserted novel by 66 (scans all scripts + JSONs).
* The frozen condition, its config, the ablation control and every prior
  control are read VERBATIM from the frozen protocol; nothing is tuned here.
* Same main criterion, same env, same 300 steps for every condition.
* Original test, holdout-2, holdout-3 are NOT re-evaluated, reported unchanged.

Outputs
-------
  06_pusht/v310_holdout4_formal.json
  05_report/fig_v3_v310.png   300 DPI, unified visual system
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
PREREG_PATH = os.path.join(PDIR, "v310_holdout4_preregistration.json")
FORMAL_NAME = "v310_holdout4_formal.json"
FIG_NAME = "fig_v3_v310.png"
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
    x, y = np.asarray(x, np.float64), np.asarray(y, np.float64)
    d = x - y
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(b, len(d)))
    means = d[idx].mean(axis=1)
    lo, hi = np.quantile(means, [0.025, 0.975])
    obs = float(d.mean())
    p = float(2 * min((means <= 0).mean(), (means >= 0).mean()))
    return dict(delta=round(obs, 4), ci95=[round(float(lo), 4),
                                           round(float(hi), 4)],
                p_bootstrap=round(min(1.0, p), 4), n_boot=b)


def summarize(rows):
    n = len(rows)
    k = sum(r["success"] for r in rows)
    return dict(n=n, n_success=k, success_rate=k / n,
                wilson95=list(wilson(k, n)),
                mean_max_coverage=float(np.mean(
                    [r["max_coverage"] for r in rows])),
                n_reached_090=sum(bool(r.get(
                    "reached_090", r["max_coverage"] >= COV_TH))
                    for r in rows),
                rows=rows)


def run_random(env, seed):
    rng = np.random.default_rng(int(seed))
    obs, info = env.reset(seed=seed)
    hold = max_hold = 0
    max_cov = 0.0
    official = False
    for t in range(MAX_STEPS):
        obs, r, term, trunc, info = env.step(
            rng.uniform(0, 512, size=2).astype(np.float32))
        cov = float(r)
        max_cov = max(max_cov, cov)
        official = official or bool(info.get("is_success", False))
        hold = hold + 1 if cov >= COV_TH else 0
        max_hold = max(max_hold, hold)
        if hold >= HOLD_STEPS or term or trunc:
            return dict(seed=seed, success=bool(hold >= HOLD_STEPS),
                        steps=t + 1, max_coverage=round(max_cov, 4),
                        max_hold=max_hold, official_success=official,
                        reached_090=bool(max_cov >= COV_TH))
    return dict(seed=seed, success=False, steps=MAX_STEPS,
                max_coverage=round(max_cov, 4), max_hold=max_hold,
                official_success=official,
                reached_090=bool(max_cov >= COV_TH))


def figure(dev, conds, stats, frozen_name, ceiling, out):
    rate = ceiling["main_criterion_pass_rate"]
    fig = plt.figure(figsize=(14.4, 9.2), dpi=FS.DPI, facecolor="white")
    gs = fig.add_gridspec(2, 2, height_ratios=[1.02, 1.0],
                          hspace=0.52, wspace=0.26,
                          left=0.072, right=0.982, top=0.858, bottom=0.105)

    # ---- 左上：DEV 候选池（探索性，不是确认集） ----
    ax = fig.add_subplot(gs[0, 0])
    top = sorted(dev.items(), key=lambda kv: -kv[1]["mean_max_coverage"])[:8]
    order = [k for k, _ in top]
    vals = [dev[k]["mean_max_coverage"] for k in order]
    cols = [C["teal"] if k == frozen_name else
            (C["red"] if k.startswith("GSBC") else C["blue2"])
            for k in order]
    b = ax.bar(range(len(order)), vals, color=cols, width=0.62, zorder=2)
    FS.bar_value_labels(ax, b, vals, fmt="{:.3f}", dy=0.012, size=8.8)
    ax.set_xticks(range(len(order)))
    ax.set_xticklabels(order, rotation=28, ha="right", fontsize=8.6)
    ax.set_ylabel("Mean max coverage")
    ax.set_ylim(0, max(vals) * 1.30 + 0.02)
    FS.headline(ax, "Exploratory DEV pool (8000–8039), not a confirmatory set",
                "top 8 of 3 families by coverage  ·  frozen by the "
                "pre-declared SUCCESS-RATE rule = " + frozen_name)
    FS.style_axes(ax)

    # ---- 右上：holdout-4 成功率 + Wilson CI ----
    ax2 = fig.add_subplot(gs[0, 1])
    keys = list(conds)
    lbl = [("FROZEN" if k == frozen_name else k)
           for k in keys]
    rates = [conds[k]["success_rate"] for k in keys]
    los = [conds[k]["wilson95"][0] for k in keys]
    his = [conds[k]["wilson95"][1] for k in keys]
    ax2.bar(range(len(keys)), rates,
            color=[C["teal"] if k == frozen_name else C["blue2"]
                   for k in keys], width=0.56, zorder=2)
    ax2.errorbar(range(len(keys)), rates,
                 yerr=[[r - lo for r, lo in zip(rates, los)],
                       [hi - r for r, hi in zip(rates, his)]],
                 fmt="none", ecolor=C["dark"], elinewidth=1.2,
                 capsize=3.5, lw=1.2, zorder=3)
    ytop = max(0.55, max(his) * 1.20)
    for i, k in enumerate(keys):
        ax2.text(i, min(ytop - 0.02, his[i] + 0.022),
                 f"{conds[k]['n_success']}/{conds[k]['n']}",
                 ha="center", fontsize=9.5, fontweight="bold")
    ax2.set_xticks(range(len(keys)))
    ax2.set_xticklabels(lbl, rotation=22, ha="right", fontsize=9)
    ax2.set_ylabel("Success rate")
    ax2.set_ylim(0, ytop)
    FS.headline(ax2, "Holdout-4: pre-registered blind test",
                "seeds 13000–13019, never used before  ·  Wilson 95% CI")
    FS.style_axes(ax2)

    # ---- 下：连续指标 + 天花板 ----
    ax3 = fig.add_subplot(gs[1, :])
    mmc = [conds[k]["mean_max_coverage"] for k in keys]
    ax3.bar(range(len(keys)), mmc,
            color=[C["teal"] if k == frozen_name else C["blue2"]
                   for k in keys], width=0.50, zorder=2)
    for i, v in enumerate(mmc):
        ax3.text(i, v + 0.012, f"{v:.4f}", ha="center",
                 fontsize=10, fontweight="bold")
    ax3.set_xticks(range(len(keys)))
    ax3.set_xticklabels(lbl, rotation=16, ha="right", fontsize=9.5)
    ax3.set_ylabel("Mean max coverage")
    ax3.set_ylim(0, max(mmc) * 1.32 + 0.02)
    bs = stats["paired_bootstrap_frozen_vs_drbh"]
    ci = bs["ci95"]
    FS.headline(
        ax3, "Continuous metric and the expert-demonstration ceiling",
        f"FROZEN minus DR_BH = {bs['delta']:+.4f}  ·  95% CI "
        f"[{ci[0]:+.4f}, {ci[1]:+.4f}]  ·  McNemar p = "
        f"{stats['mcnemar_frozen_vs_drbh']['p_exact_two_sided']}  ·  "
        f"expert demos satisfying main criterion: "
        f"{ceiling['episodes_with_5_consecutive_ge_090']}/"
        f"{ceiling['n_episodes']} ({rate*100:.1f}%)")
    FS.style_axes(ax3)

    fig.text(0.012, 0.958, "PJ7 · v3.10 OCVC / ELDR / GSBC pool",
             fontsize=9, color=C["blue"], fontweight="bold", va="top")
    fig.text(0.982, 0.958,
             "holdout-4 pre-registered  /  all earlier seed blocks "
             "reported unchanged, never merged",
             fontsize=9, color=C["sub"], ha="right", va="top")
    FS.save(fig, out, pad=0.11)


def main():
    if "--figures-only" in sys.argv:
        d = J(FORMAL_NAME)
        figure(d["dev_ablation"], d["conditions"], d["statistics"],
               d["frozen_condition"]["name"], J("v310_demo_ceiling.json"),
               os.path.join(RDIR, FIG_NAME))
        print("[holdout4] figures-only: re-drew", FIG_NAME,
              "from on-disk JSON; zero confirmation episodes re-run",
              flush=True)
        return

    assert os.path.isfile(PREREG_PATH), "pre-registration MUST exist first"
    with open(PREREG_PATH, encoding="utf-8") as f:
        prereg = json.load(f)
    prereg_mtime = os.path.getmtime(PREREG_PATH)
    started = time.time()
    assert prereg_mtime < started, "pre-registration must predate evaluation"
    SEEDS = prereg["confirmation_seeds"]
    frozen = prereg["frozen_condition"]
    fk = frozen["name"]
    spec = prereg["conditions_spec"]
    cal = prereg["prior_calibration"]
    print("[pre-reg] mtime", datetime.fromtimestamp(prereg_mtime).isoformat(),
          "| eval start", datetime.fromtimestamp(started).isoformat(),
          "| seeds", SEEDS[0], "..", SEEDS[-1],
          "| frozen", fk, "from", frozen["source"], flush=True)

    mods = {}
    for fn in ("65_pusht_gsbc.py", "68_pusht_ocvc.py",
               "69_pusht_eldr.py", "45_pusht_hybrid.py"):
        mods[fn] = load_mod("m" + fn[:2], fn)
    g65, ocvc, eldr, vse45 = (mods["65_pusht_gsbc.py"],
                              mods["68_pusht_ocvc.py"],
                              mods["69_pusht_eldr.py"],
                              mods["45_pusht_hybrid.py"])

    need_65 = any(x["source"] == "65" for x in spec)
    need_68 = any(x["source"] == "68" for x in spec)
    need_69 = any(x["source"] == "69" for x in spec)
    need_vse = any(x["source"] == "vse" for x in spec)

    model = None
    if need_65:
        S, A, E = g65.build_dataset()
        AG = S[:, 4:6] * 512.0
        md = J("v310_gsbc_dev.json")["model"]
        model = g65.RFFRidge(md["D"], md["gamma"], md["lam"],
                             md["target"]).fit(S, A, AG)
    B = ocvc.build_full() if need_68 else None
    D = eldr.build() if need_69 else None
    Bv = vse45.vnn.build() if need_vse else None

    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")

    def make_fn(x):
        src, cfg = x["source"], x["config"]
        if src == "65":
            return lambda s: g65.run(env, model, s, cfg)
        if src == "68":
            return lambda s: ocvc.run(env, B, s, cfg, cal)
        if src == "69":
            return lambda s: eldr.run(env, D, s, cfg)
        if src == "vse":
            return lambda s: vse45.run(env, Bv, s, k=1, stale_limit=12,
                                       escape_steps=15, hold_still=True,
                                       escape=True)
        if src == "random":
            return lambda s: run_random(env, s)
        raise ValueError("unknown source " + src)

    jobs = [(x["name"], make_fn(x)) for x in spec]
    assert [n for n, _ in jobs] == prereg["conditions_order"], \
        "condition order must match the frozen protocol"
    assert fk in [n for n, _ in jobs], "frozen condition must be present"

    conds = {}
    for label, fn in jobs:
        rows = [fn(s) for s in SEEDS]
        conds[label] = summarize(rows)
        print("[holdout4] %-16s %2d/%d  mmc=%.4f  reached090=%2d  CI=%s"
              % (label, conds[label]["n_success"], len(SEEDS),
                 conds[label]["mean_max_coverage"],
                 conds[label]["n_reached_090"],
                 conds[label]["wilson95"]), flush=True)
    env.close()

    def mcn(a, b):
        ra = [r["success"] for r in conds[a]["rows"]]
        rb = [r["success"] for r in conds[b]["rows"]]
        n01 = sum(1 for x, y in zip(ra, rb) if x and not y)
        n10 = sum(1 for x, y in zip(ra, rb) if y and not x)
        return dict(vs=b, a_only=n01, b_only=n10,
                    p_exact_two_sided=round(mcnemar_exact(n01, n10), 6))

    def pbs(a, b):
        return paired_bootstrap(
            [r["max_coverage"] for r in conds[a]["rows"]],
            [r["max_coverage"] for r in conds[b]["rows"]])

    stats = dict(
        mcnemar_frozen_vs_drbh=mcn(fk, "DR_BH"),
        mcnemar_frozen_vs_vse=mcn(fk, "VSE"),
        mcnemar_frozen_vs_srh40=mcn(fk, "SR_H40"),
        paired_bootstrap_frozen_vs_drbh=pbs(fk, "DR_BH"),
        paired_bootstrap_frozen_vs_vse=pbs(fk, "VSE"),
        statistic_note="Wilson 95% CI, McNemar exact, paired bootstrap on "
                       "per-seed max coverage; all three declared before "
                       "any holdout-4 episode")

    dev_ablation = {}
    for s in ("65", "68", "69"):
        p = os.path.join(PDIR, {"65": "v310_gsbc_dev.json",
                                "68": "v310_ocvc_dev.json",
                                "69": "v310_eldr_dev.json"}[s])
        if not os.path.isfile(p):
            continue
        for k, v in J(os.path.basename(p))["conditions"].items():
            dev_ablation.setdefault(k, dict(
                mean_max_coverage=v["mean_max_coverage"],
                success_rate=v["success_rate"], n=v["n"]))
    better = all(conds[fk]["success_rate"] >= conds[k]["success_rate"]
                 for k in ("DR_BH", "SR_H40", "VSE"))
    honest = dict(
        original_test_seeds_untouched=True,
        holdout2_seeds_untouched=True,
        holdout3_seeds_untouched=True,
        no_hyperparameter_tuning_on_confirmation_seeds=True,
        freeze_read_from_preregistration=True,
        no_threshold_relaxation=True,
        negative_results_retained=True,
        frozen_at_least_as_good_as_all_prior_controls=bool(better),
        significance_claim_allowed=False,
        conclusion_note="Significance judged only by the pre-declared "
                        "Wilson / McNemar / paired-bootstrap statistics. "
                        "The expert-demonstration ceiling is background "
                        "evidence and never replaces the main criterion. "
                        "The DEV pool selection is exploratory; this single "
                        "blind run is the only confirmatory evidence.")

    ceiling = J("v310_demo_ceiling.json")
    out = dict(
        protocol="v3.10 pre-registered independent confirmation (holdout-4)",
        preregistration_file="06_pusht/" + os.path.basename(PREREG_PATH),
        preregistration_mtime=datetime.fromtimestamp(prereg_mtime).isoformat(),
        evaluation_started=datetime.fromtimestamp(started).isoformat(),
        confirmation_seeds=SEEDS,
        metric=dict(max_steps=MAX_STEPS,
                    rule="reward>=0.90 for 5 consecutive steps"),
        frozen_condition=frozen,
        conditions=conds, dev_ablation=dev_ablation, statistics=stats,
        expert_ceiling=dict(
            n_demo_episodes=ceiling["n_episodes"],
            demo_main_criterion_pass_rate=ceiling[
                "main_criterion_pass_rate"],
            demo_max_reward_over_all_episodes=max(
                e["max_reward"] for e in ceiling["episodes"]),
            demo_official_success_episodes=ceiling[
                "episodes_official_success"]),
        prior_results_reported_unchanged=dict(
            original_test="10000..10019, v3.6 VSE 2/20",
            holdout2="11000..11019, v3.8 SR-H40 2/20, mmc=0.4151",
            holdout3="12000..12019, v3.9 DR_BH 5/20, mmc=0.4061"),
        honesty=honest)
    with open(os.path.join(PDIR, FORMAL_NAME), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    figure(dev_ablation, conds, stats, fk, ceiling,
           os.path.join(RDIR, FIG_NAME))
    print("[holdout4] wrote", FORMAL_NAME, "+", FIG_NAME, flush=True)
    print("[holdout4] McNemar:", stats["mcnemar_frozen_vs_drbh"],
          "| bootstrap:", stats["paired_bootstrap_frozen_vs_drbh"], flush=True)


if __name__ == "__main__":
    main()
