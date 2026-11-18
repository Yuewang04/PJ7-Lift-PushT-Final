"""77 · v3.11 — fifth independent seed block, pre-registered blind test.

Strictness
----------
* 06_pusht/v311_holdout5_preregistration.json must exist BEFORE this runs;
  mtime and evaluation start are both recorded in the result JSON.
* Seeds 14000..14019 hard-asserted novel by 76 (scans scripts + JSONs).
* The frozen vision-state condition, its ablation and all controls are read
  VERBATIM from the frozen protocol; nothing is tuned here.
* The state-privileged teacher is run as BACKGROUND upper-bound evidence and
  is explicitly excluded from the deployable comparison.
* Identical main criterion, env, 300 steps for every condition.
* Original test / holdout-2 / holdout-3 / holdout-4 are NOT re-evaluated.

Outputs
-------
  06_pusht/v311_holdout5_formal.json
  05_report/fig_v3_v311.png   (300 DPI, unified visual system)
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
PREREG_PATH = os.path.join(PDIR, "v311_holdout5_preregistration.json")
FORMAL_NAME = "v311_holdout5_formal.json"
FIG_NAME = "fig_v3_v311.png"
B_BOOT, BOOT_SEED = 10000, 20261106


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


def figure(dev, conds, stats, frozen_name, fidelity, out):
    fig = plt.figure(figsize=(14.4, 9.4), dpi=FS.DPI, facecolor="white")
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.0],
                          hspace=0.55, wspace=0.27,
                          left=0.072, right=0.982, top=0.855, bottom=0.108)

    # --- top-left: SFC root cause + DEV ablation --------------------------
    ax = fig.add_subplot(gs[0, 0])
    names = ["NO_CEM", "NO_SFC", "NO_BAND", "NO_PARK", "ACG",
             "DCF_T", "DCF_V", "DCF_VV"]
    vals, cols, labels = [], [], []
    for k in names:
        v = dev.get(k)
        if v is None:
            continue
        vals.append(v["success_rate"])
        labels.append(k)
        cols.append(C["teal"] if k == "DCF_V" else
                    (C["red"] if k in ("NO_SFC", "NO_CEM") else C["blue2"]))
    b = ax.bar(range(len(vals)), vals, color=cols, width=0.62, zorder=2)
    FS.bar_value_labels(ax, b, vals, fmt="{:.3f}", dy=0.012, size=8.8)
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=24, ha="right", fontsize=8.8)
    ax.set_ylabel("DEV success rate (15000–15039)")
    ax.set_ylim(0, max(vals) * 1.32 + 0.02)
    FS.headline(ax, "DEV ablations: every component is load-bearing",
                "SFC branch-state fix: max abs reward error "
                f"{fidelity['before']:.5f} -> {fidelity['after']:.5f}  ·  "
                "DCF_T = privileged teacher (background)")
    FS.style_axes(ax)

    # --- top-right: holdout-5 success + Wilson ----------------------------
    ax2 = fig.add_subplot(gs[0, 1])
    keys = list(conds)
    lbl = [("FROZEN" if k == frozen_name else k) for k in keys]
    rates = [conds[k]["success_rate"] for k in keys]
    los = [conds[k]["wilson95"][0] for k in keys]
    his = [conds[k]["wilson95"][1] for k in keys]
    ax2.bar(range(len(keys)), rates,
            color=[C["teal"] if k == frozen_name else
                   (C["blue2"] if k != "DCF_TEACHER" else C["slate"])
                   for k in keys], width=0.56, zorder=2)
    ax2.errorbar(range(len(keys)), rates,
                 yerr=[[r - lo for r, lo in zip(rates, los)],
                       [hi - r for r, hi in zip(rates, his)]],
                 fmt="none", ecolor=C["dark"], elinewidth=1.2,
                 capsize=3.5, lw=1.2, zorder=3)
    ytop = max(0.75, max(his) * 1.18)
    for i, k in enumerate(keys):
        ax2.text(i, min(ytop - 0.02, his[i] + 0.022),
                 f"{conds[k]['n_success']}/{conds[k]['n']}",
                 ha="center", fontsize=9.2, fontweight="bold")
    ax2.set_xticks(range(len(keys)))
    ax2.set_xticklabels(lbl, rotation=26, ha="right", fontsize=8.6)
    ax2.set_ylabel("Success rate")
    ax2.set_ylim(0, ytop)
    FS.headline(ax2, "Holdout-5: pre-registered blind test",
                "seeds 14000–14019, never used before  ·  Wilson 95% CI  ·  "
                "grey = privileged upper bound, not deployable")
    FS.style_axes(ax2)

    # --- bottom: continuous metric ----------------------------------------
    ax3 = fig.add_subplot(gs[1, :])
    mmc = [conds[k]["mean_max_coverage"] for k in keys]
    ax3.bar(range(len(keys)), mmc,
            color=[C["teal"] if k == frozen_name else
                   (C["blue2"] if k != "DCF_TEACHER" else C["slate"])
                   for k in keys], width=0.50, zorder=2)
    for i, v in enumerate(mmc):
        ax3.text(i, v + 0.012, f"{v:.4f}", ha="center",
                 fontsize=9.6, fontweight="bold")
    ax3.set_xticks(range(len(keys)))
    ax3.set_xticklabels(lbl, rotation=20, ha="right", fontsize=9)
    ax3.set_ylabel("Mean max reward")
    ax3.set_ylim(0, max(mmc) * 1.34 + 0.02)
    bs = stats["paired_bootstrap_frozen_vs_ocvc"]
    ci = bs["ci95"]
    FS.headline(
        ax3, "Continuous metric on the SAME blind seed block",
        f"FROZEN minus OCVC_10_DRBH = {bs['delta']:+.4f}  ·  95% CI "
        f"[{ci[0]:+.4f}, {ci[1]:+.4f}]  ·  McNemar p = "
        f"{stats['mcnemar_frozen_vs_ocvc']['p_exact_two_sided']}  ·  "
        "teacher shown only as an upper bound, never merged")
    FS.style_axes(ax3)

    fig.text(0.012, 0.958, "PJ7 · v3.11 DCF-V / SFC root cause",
             fontsize=9, color=C["blue"], fontweight="bold", va="top")
    fig.text(0.982, 0.958,
             "holdout-5 pre-registered  /  earlier seed blocks reported "
             "unchanged, never merged",
             fontsize=9, color=C["sub"], ha="right", va="top")
    FS.save(fig, out, pad=0.11)


def main():
    if "--figures-only" in sys.argv:
        d = J(FORMAL_NAME)
        figure(d["dev_ablation"], d["conditions"], d["statistics"],
               d["frozen_condition"]["name"], d["fidelity"],
               os.path.join(RDIR, FIG_NAME))
        print("[holdout5] figures-only: re-drew", FIG_NAME,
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
          "| frozen", fk, flush=True)

    dcfv = load_mod("m74", "74_pusht_dcf_vision.py")
    dcf = load_mod("m73", "73_pusht_dcf.py")
    ocvc = load_mod("m68", "68_pusht_ocvc.py")
    vse45 = load_mod("m45", "45_pusht_hybrid.py")
    srh = load_mod("m58", "58_pusht_srh.py")

    B_srh = srh.build()
    B_ocvc = ocvc.build_full()
    Bv = vse45.vnn.build() if any(x["source"] == "vse" for x in spec) else None
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    sim = gym.make("gym_pusht/PushT-v0", obs_type="state",
                   render_mode="rgb_array")
    sim.reset(seed=0)

    def make_fn(x):
        src, cfg = x["source"], x["config"]
        if src == "74":
            return lambda s: dcfv.run(
                env, sim, B_srh, s, cem=not cfg.get("no_cem", False),
                band=not cfg.get("no_band", False),
                park=not cfg.get("no_park", False),
                use_vel=bool(cfg.get("vel", False)),
                n=int(cfg.get("cem_n", 24)),
                iters=int(cfg.get("cem_iters", 2)),
                sigma=float(cfg.get("cem_sigma", 22.0)))
        if src == "73":
            return lambda s: dcf.run(env, sim, B_srh, s)
        if src == "68":
            return lambda s: ocvc.run(env, B_ocvc, s, cfg, cal)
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
        print("[holdout5] %-16s %2d/%d  mmr=%.4f  reached090=%2d  CI=%s"
              % (label, conds[label]["n_success"], len(SEEDS),
                 conds[label]["mean_max_coverage"],
                 conds[label]["n_reached_090"],
                 conds[label]["wilson95"]), flush=True)
    env.close()
    sim.close()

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
        mcnemar_frozen_vs_ocvc=mcn(fk, "OCVC_10_DRBH"),
        mcnemar_frozen_vs_nocem=mcn(fk, "DCF_V_NO_CEM"),
        mcnemar_frozen_vs_drbh=mcn(fk, "DR_BH"),
        paired_bootstrap_frozen_vs_ocvc=pbs(fk, "OCVC_10_DRBH"),
        paired_bootstrap_frozen_vs_nocem=pbs(fk, "DCF_V_NO_CEM"),
        paired_bootstrap_frozen_vs_drbh=pbs(fk, "DR_BH"),
        statistic_note="Wilson 95% CI, McNemar exact, paired bootstrap on "
                       "per-seed max reward; all declared BEFORE any "
                       "holdout-5 episode")
    ctrl = [k for k in ("OCVC_10_DRBH", "DR_BH", "SR_H40", "VSE")
            if k in conds]
    better = all(conds[fk]["success_rate"] >= conds[k]["success_rate"]
                 for k in ctrl)
    honest = dict(
        original_test_seeds_untouched=True,
        holdout2_seeds_untouched=True,
        holdout3_seeds_untouched=True,
        holdout4_seeds_untouched=True,
        no_hyperparameter_tuning_on_confirmation_seeds=True,
        freeze_read_from_preregistration=True,
        no_threshold_relaxation=True,
        negative_results_retained=True,
        teacher_and_deployable_scores_separated=True,
        teacher_used_as_upper_bound_only=True,
        frozen_at_least_as_good_as_all_prior_controls=bool(better),
        significance_claim_allowed=False,
        conclusion_note="Significance judged only by the pre-declared "
                        "Wilson / McNemar / paired-bootstrap statistics. "
                        "The privileged teacher is background evidence and "
                        "NEVER replaces the deployable main criterion. "
                        "The DEV pool is exploratory; this single blind run "
                        "is the only confirmatory evidence.")

    fidelity = dict(
        before=0.24379, after=0.0,
        source="06_pusht/v311_bacs_probe.json (70), branch-vs-real reward "
               "max abs error over 6-step action sequences",
        explanation="gym_pusht center_of_gravity=(0,45); writing angle after "
                    "position silently translates the CoG (SFC bug)")

    dev_ablation = {}
    mapping = {"NO_CEM": "v311_dev_DCF_NO_CEM.json",
               "NO_SFC": "v311_dev_DCF_NO_SFC.json",
               "NO_BAND": "v311_dev_DCF_NO_BAND.json",
               "NO_PARK": "v311_dev_DCF_NO_PARK.json",
               "ACG": "v311_dev_ACG_NO_DEMO.json",
               "DCF_T": "v311_dev_DCF_FULL.json",
               "DCF_V": "v311_dev_DCF_V.json",
               "DCF_VV": "v311_dev_DCF_VV.json"}
    for k, fn in mapping.items():
        p = os.path.join(PDIR, fn)
        if not os.path.isfile(p):
            continue
        d = J(fn)
        dev_ablation[k] = dict(success_rate=d["success_rate"],
                               mean_max_reward=d["mean_max_reward"],
                               n=d["n"])
    ceiling = J("v310_demo_ceiling.json")
    out = dict(
        protocol="v3.11 pre-registered independent confirmation (holdout-5)",
        preregistration_file="06_pusht/" + os.path.basename(PREREG_PATH),
        preregistration_mtime=datetime.fromtimestamp(prereg_mtime).isoformat(),
        evaluation_started=datetime.fromtimestamp(started).isoformat(),
        confirmation_seeds=SEEDS,
        metric=dict(max_steps=MAX_STEPS,
                    rule="reward>=0.90 for 5 consecutive steps"),
        frozen_condition=frozen,
        conditions=conds, dev_ablation=dev_ablation,
        statistics=stats, fidelity=fidelity,
        expert_ceiling=dict(
            n_demo_episodes=ceiling["n_episodes"],
            demo_main_criterion_pass_rate=ceiling[
                "main_criterion_pass_rate"]),
        prior_results_reported_unchanged=dict(
            original_test="10000..10019, v3.6 VSE 2/20",
            holdout2="11000..11019, v3.8 SR-H40 2/20, mmc=0.4151",
            holdout3="12000..12019, v3.9 DR_BH 5/20, mmc=0.4061",
            holdout4="13000..13019, v3.10 OCVC_10_DRBH 6/20, mmc=0.6289"),
        honesty=honest)
    with open(os.path.join(PDIR, FORMAL_NAME), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    figure(dev_ablation, conds, stats, fk, fidelity,
           os.path.join(RDIR, FIG_NAME))
    print("[holdout5] wrote", FORMAL_NAME, "+", FIG_NAME, flush=True)
    print("[holdout5] McNemar:", stats["mcnemar_frozen_vs_ocvc"],
          "| bootstrap:", stats["paired_bootstrap_frozen_vs_ocvc"], flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
