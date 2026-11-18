"""111 · Unified frozen-spec evaluator for the v3.21 LBX mechanism.

One evaluator, two uses:
  * DEV  : exploratory, seeds 18000..18039, UAP component ablations + controls.
  * BLIND: confirmatory, seeds 19000..19019, read from an immutable
           pre-registration written by 88 BEFORE any episode is run.

Every condition goes through the SAME env / SAME 300 steps / SAME criterion,
and every runner is imported from its ORIGINAL script
(73/74/68/58/45/81/86/92/97); no result is copied from an earlier JSON.
This removes the DEV-vs-blind implementation drift that would otherwise be
an uncontrolled variable.  87 (v3.14) and 93 (v3.15) are left UNTOUCHED so
their DEV results remain bit-for-bit reproducible.

Inputs are read verbatim from the spec: no tuning, no threshold relaxation.
"""
import os
import sys
import json
import time
import hashlib
import importlib.util
import argparse
import types
from datetime import datetime

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import gymnasium as gym
import gym_pusht
from scipy.stats import binom

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300
B_BOOT, BOOT_SEED = 10000, 20261106


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SDIR, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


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
    return 1.0 if n == 0 else float(
        min(1.0, 2.0 * binom.cdf(min(a, b), n, 0.5)))


def paired_bootstrap(x, y, b=B_BOOT, seed=BOOT_SEED):
    d = np.asarray(x, np.float64) - np.asarray(y, np.float64)
    rng = np.random.default_rng(seed)
    means = d[rng.integers(0, len(d), size=(b, len(d)))].mean(axis=1)
    lo, hi = np.quantile(means, [0.025, 0.975])
    return dict(delta=round(float(d.mean()), 4),
                ci95=[round(float(lo), 4), round(float(hi), 4)],
                p_bootstrap=round(float(2 * min((means <= 0).mean(),
                                                (means >= 0).mean())), 4),
                n_boot=b)


def summarize(rows):
    n = len(rows)
    k = sum(bool(r["success"]) for r in rows)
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
    obs, _ = env.reset(seed=seed)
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
            break
    return dict(seed=int(seed), success=bool(hold >= HOLD_STEPS),
                steps=t + 1, max_coverage=round(max_cov, 4),
                max_hold=max_hold, official_success=official,
                reached_090=bool(max_cov >= COV_TH))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    spec_path = args.spec if os.path.isabs(args.spec) else os.path.join(
        PDIR, args.spec)
    assert os.path.isfile(spec_path), "frozen spec must exist first"
    spec_mtime = os.path.getmtime(spec_path)
    started = time.time()
    assert spec_mtime < started, "spec must predate evaluation"
    with open(spec_path, encoding="utf-8") as f:
        spec = json.load(f)
    SEEDS = list(map(int, spec["seeds"]))
    kind = spec["kind"]
    order = spec["conditions_order"]
    frozen = spec.get("frozen_condition")
    cal = spec["prior_calibration"]
    if kind == "confirmation":
        assert spec.get("preregistration_verified_by_88") is True
        assert frozen is not None
    print("[spec-eval] kind=%s seeds=%d..%d (%d) frozen=%s "
          "spec_mtime=%s start=%s sha=%s"
          % (kind, SEEDS[0], SEEDS[-1], len(SEEDS),
             frozen["name"] if frozen else "DEV-only",
             datetime.fromtimestamp(spec_mtime).isoformat(),
             datetime.fromtimestamp(started).isoformat(),
             sha256(spec_path)[:16]), flush=True)

    bcp = load("ev86", "86_pusht_bcp.py")
    ace = load("ev97", "97_pusht_ace.py")
    rhe = load("ev101", "101_pusht_rhe.py")
    bpe = load("ev105", "105_pusht_bpe.py")
    lbx = load("ev110", "110_pusht_lbx.py")
    uap = load("ev92", "92_pusht_uap.py")
    cap = load("ev81", "81_pusht_cap.py")
    dcfv = load("ev74", "74_pusht_dcf_vision.py")
    dcf = load("ev73", "73_pusht_dcf.py")
    ocvc = load("ev68", "68_pusht_ocvc.py")
    vse45 = load("ev45", "45_pusht_hybrid.py")
    srh = load("ev58", "58_pusht_srh.py")
    for m in (cap.b71, cap.b73.b71, cap.b74.b71, cap.b74.b73.b71,
              dcfv.b71, dcfv.b73.b71, dcf.b71,
              bcp.b71, bcp.b73.b71, bcp.b74.b71, bcp.b74.b73.b71,
              bcp.b81.b71, bcp.b81.b73.b71, bcp.b81.b74.b71,
              bcp.b81.b74.b73.b71,
              uap.plus.bcp.b71, uap.plus.bcp.b73.b71,
              uap.plus.bcp.b74.b71, uap.plus.bcp.b74.b73.b71,
              uap.plus.bcp.b81.b71, uap.plus.bcp.b81.b73.b71,
              uap.plus.bcp.b81.b74.b71,
              uap.plus.bcp.b81.b74.b73.b71,
              ace.bcp.b71, ace.bcp.b73.b71, ace.bcp.b74.b71,
              ace.bcp.b74.b73.b71, ace.bcp.b81.b71,
              ace.bcp.b81.b73.b71, ace.bcp.b81.b74.b71,
              ace.bcp.b81.b74.b73.b71):
        m.SFC_ON = True

    # 101 imports 97 under its OWN module name, so it owns a separate
    # SFC_ON global.  Force it along the whole import chain explicitly.
    _SFC_ATTRS = ("b71", "b73", "b74", "b81", "b75", "b58",
                 "plus", "rhe", "uap", "ace", "bcp", "cap", "dcfv",
                 "dcf", "srh", "ocvc", "vse45", "vnn", "b53")

    def _force_rhe_sfc(root):
        seen, stack = set(), [root]
        while stack:
            m = stack.pop()
            if not isinstance(m, types.ModuleType) or id(m) in seen:
                continue
            seen.add(id(m))
            if hasattr(m, "SFC_ON"):
                m.SFC_ON = True
            for k in _SFC_ATTRS:
                v = getattr(m, k, None)
                if isinstance(v, types.ModuleType) and id(v) not in seen:
                    stack.append(v)

    _force_rhe_sfc(rhe)
    _force_rhe_sfc(bpe)
    _force_rhe_sfc(lbx)

    B_srh = srh.build()
    DEMO_C = np.asarray(np.load(os.path.join(
        PDIR, "v310_geom_dataset.npz"))["S"][:, :2], np.float64) * 512.0
    B_ocvc = ocvc.build_full()
    Bv = vse45.vnn.build() if any(
        x["source"] == "vse" for x in spec["conditions_spec"]) else None
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    sim = gym.make("gym_pusht/PushT-v0", obs_type="state",
                   render_mode="rgb_array")
    sim.reset(seed=0)

    def make_fn(x):
        src, cfg = x["source"], x.get("config", {})
        if src == "110":
            return lambda s: lbx.run(
                env, sim, B_srh, DEMO_C, s,
                dds=bool(cfg.get("dds", True)),
                polish=bool(cfg.get("polish", True)),
                div=bool(cfg.get("div", True)),
                cp=bool(cfg.get("cp", True)),
                rot_fam=bool(cfg.get("rotfam", True)),
                adapt=bool(cfg.get("adapt", True)),
                mp=bool(cfg.get("mp", True)),
                park=bool(cfg.get("park", True)),
                rotgain=bool(cfg.get("rotgain", True)),
                hedge=bool(cfg.get("hedge", True)),
                cliff=bool(cfg.get("cliff", True)),
                full_horizon=bool(cfg.get("full_horizon", False)),
                single=cfg.get("single", None),
                random_weights=bool(cfg.get("random_weights", False)),
                diagnose=bool(cfg.get("diagnose", False)),
                teacher=bool(cfg.get("teacher", False)),
                eta=float(cfg.get("eta", lbx.HEDGE_ETA)),
                alpha=float(cfg.get("alpha", lbx.HEDGE_ALPHA)),
                loss_clip=float(cfg.get(
                    "loss_clip", lbx.HEDGE_LOSS_CLIP)),
                lookahead=bool(cfg.get("lookahead", True)),
                lb_B=int(cfg.get("lb_B", 2)),
                lb_gamma=float(cfg.get("lb_gamma", 0.70)),
                lb_n2=int(cfg.get("lb_n2", 12)),
                knn=int(cfg.get("k", 6)),
                m_diverse=int(cfg.get("m_diverse", 6)),
                horizon=int(cfg.get("horizon", 32)),
                exec_steps=int(cfg.get("exec", 16)),
                rot_stall=int(cfg.get("rot_stall", 1)))
        if src == "105":
            return lambda s: bpe.run(
                env, sim, B_srh, DEMO_C, s,
                dds=bool(cfg.get("dds", True)),
                polish=bool(cfg.get("polish", True)),
                div=bool(cfg.get("div", True)),
                mp=bool(cfg.get("mp", True)),
                park=bool(cfg.get("park", True)),
                adapt=bool(cfg.get("adapt", True)),
                bandit=bool(cfg.get("bandit", True)),
                mask=bool(cfg.get("mask", True)),
                greedy=bool(cfg.get("greedy", False)),
                cliff=bool(cfg.get("cliff", True)),
                full_horizon=bool(cfg.get("full_horizon", False)),
                single=cfg.get("single", None),
                diagnose=bool(cfg.get("diagnose", False)),
                teacher=bool(cfg.get("teacher", False)),
                gamma=float(cfg.get("gamma", bpe.EXP3_GAMMA)),
                knn=int(cfg.get("k", 6)),
                m_diverse=int(cfg.get("m_diverse", 6)),
                horizon=int(cfg.get("horizon", 32)),
                exec_steps=int(cfg.get("exec", 16)),
                rot_stall=int(cfg.get("rot_stall", 1)))
        if src == "101":
            return lambda s: rhe.run(
                env, sim, B_srh, DEMO_C, s,
                dds=bool(cfg.get("dds", True)),
                polish=bool(cfg.get("polish", True)),
                div=bool(cfg.get("div", True)),
                cp=bool(cfg.get("cp", True)),
                rot_fam=bool(cfg.get("rotfam", True)),
                adapt=bool(cfg.get("adapt", True)),
                mp=bool(cfg.get("mp", True)),
                park=bool(cfg.get("park", True)),
                rotgain=bool(cfg.get("rotgain", True)),
                hedge=bool(cfg.get("hedge", True)),
                cliff=bool(cfg.get("cliff", True)),
                full_horizon=bool(cfg.get("full_horizon", False)),
                single=cfg.get("single", None),
                active=([rhe.EXPERT_NAMES.index(n)
                         for n in cfg["active"]]
                        if cfg.get("active") else None),
                random_weights=bool(cfg.get("random_weights", False)),
                diagnose=bool(cfg.get("diagnose", False)),
                teacher=bool(cfg.get("teacher", False)),
                eta=float(cfg.get("eta", rhe.HEDGE_ETA)),
                alpha=float(cfg.get("alpha", rhe.HEDGE_ALPHA)),
                loss_clip=float(cfg.get(
                    "loss_clip", rhe.HEDGE_LOSS_CLIP)),
                knn=int(cfg.get("k", 6)),
                m_diverse=int(cfg.get("m_diverse", 6)),
                horizon=int(cfg.get("horizon", 32)),
                exec_steps=int(cfg.get("exec", 16)),
                rot_stall=int(cfg.get("rot_stall", 1)))
        if src == "97":
            return lambda s: ace.run(
                env, sim, B_srh, DEMO_C, s,
                dds=bool(cfg.get("dds", True)),
                polish=bool(cfg.get("polish", True)),
                div=bool(cfg.get("div", True)),
                cp=bool(cfg.get("cp", True)),
                rot_fam=bool(cfg.get("rot", True)),
                adapt=bool(cfg.get("adapt", True)),
                rotgain=bool(cfg.get("rotgain", False)),
                td=bool(cfg.get("td", True)),
                aa=bool(cfg.get("aa", True)),
                mp=bool(cfg.get("mp", True)),
                park=bool(cfg.get("park", True)),
                diagnose=bool(cfg.get("diagnose", False)),
                knn=int(cfg.get("k", 6)),
                m_diverse=int(cfg.get("m_diverse", 6)),
                horizon=int(cfg.get("horizon", 32)),
                exec_steps=int(cfg.get("exec", 16)),
                rot_stall=int(cfg.get("rot_stall", 1)),
                teacher=bool(cfg.get("teacher", False)))
        if src == "92":
            return lambda s: uap.run(
                env, sim, B_srh, DEMO_C, s,
                dds=bool(cfg.get("dds", True)),
                polish=bool(cfg.get("polish", True)),
                div=bool(cfg.get("div", True)),
                cp=bool(cfg.get("cp", True)),
                rot=bool(cfg.get("rot", True)),
                adapt=bool(cfg.get("adapt", True)),
                rotgain=bool(cfg.get("rotgain", False)),
                mp=bool(cfg.get("mp", True)),
                park=bool(cfg.get("park", True)),
                knn=int(cfg.get("k", 6)),
                m_diverse=int(cfg.get("m_diverse", 6)),
                horizon=int(cfg.get("horizon", 32)),
                exec_steps=int(cfg.get("exec", 16)),
                rot_stall=int(cfg.get("rot_stall", 1)),
                teacher=bool(cfg.get("teacher", False)))
        if src == "86":
            return lambda s: bcp.run(
                env, sim, B_srh, DEMO_C, s,
                cp=bool(cfg.get("cp", True)),
                gain=bool(cfg.get("gain", True)),
                mp=bool(cfg.get("mp", True)),
                park=bool(cfg.get("park", True)),
                unit=bool(cfg.get("unit", True)),
                knn=int(cfg.get("k", 6)),
                horizon=int(cfg.get("horizon", 32)),
                exec_steps=int(cfg.get("exec", 24)),
                teacher=bool(cfg.get("teacher", False)))
        if src == "81":
            return lambda s: cap.run(
                env, sim, B_srh, DEMO_C, s,
                k=int(cfg.get("k", 6)),
                dwell=bool(cfg.get("dwell", True)),
                park=bool(cfg.get("park", True)),
                park_mode=str(cfg.get("park_mode", "withdraw")),
                restart=bool(cfg.get("restart", True)),
                horizon=int(cfg.get("horizon", 32)),
                exec_steps=int(cfg.get("exec", 24)),
                refine=bool(cfg.get("refine", False)),
                fallback=bool(cfg.get("fallback", False)),
                patience=int(cfg.get("patience", 3)),
                refine_n=int(cfg.get("refine_n", 12)),
                refine_iters=int(cfg.get("refine_iters", 1)),
                refine_sigma=float(cfg.get("refine_sigma", 14.0)))
        if src == "74":
            return lambda s: dcfv.run(
                env, sim, B_srh, s,
                cem=not cfg.get("no_cem", False),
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
        raise ValueError("unknown source " + str(src))

    by_name = {x["name"]: make_fn(x) for x in spec["conditions_spec"]}
    assert order == [x["name"] for x in spec["conditions_spec"]], \
        "condition order MUST match the frozen spec verbatim"
    conds = {}
    for label in order:
        t1 = time.time()
        rows = [by_name[label](s) for s in SEEDS]
        conds[label] = summarize(rows)
        print("[spec-eval] %-16s %2d/%d  mmr=%.4f  reached090=%2d  "
              "CI=%s  %.1fs"
              % (label, conds[label]["n_success"], len(SEEDS),
                 conds[label]["mean_max_coverage"],
                 conds[label]["n_reached_090"],
                 [round(v, 3) for v in conds[label]["wilson95"]],
                 time.time() - t1), flush=True)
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

    stats, declared = {}, spec["statistics_declared"]
    for name in declared.get("comparisons", []):
        if name in conds and frozen:
            stats["mcnemar_" + name] = mcn(frozen["name"], name)
            stats["bootstrap_" + name] = pbs(frozen["name"], name)

    gain = {}
    for label in order:
        seg = [r.get("gain_prediction") for r in conds[label]["rows"]
               if r.get("gain_prediction")]
        if seg:
            rs = [x["pearson_r"] for x in seg
                  if x.get("pearson_r") is not None]
            gain[label] = dict(
                n_segments=sum(x["n_segments"] for x in seg),
                mean_pearson_r=round(float(np.mean(rs)), 4) if rs else None)

    dwell = {}
    for label in order:
        seg = [r.get("dwell_prediction") for r in conds[label]["rows"]
               if r.get("dwell_prediction")]
        if seg:
            rs = [x["pearson_r"] for x in seg
                  if x.get("pearson_r") is not None]
            dwell[label] = dict(
                n_segments=sum(x["n_segments"] for x in seg),
                mean_pearson_r=round(float(np.mean(rs)), 4) if rs else None,
                mean_predicted_dwell=round(float(np.mean(
                    [x["mean_predicted_dwell"] for x in seg
                     if x.get("mean_predicted_dwell") is not None])), 4)
                if any(x.get("mean_predicted_dwell") is not None for x in seg)
                else None,
                mean_realised_dwell=round(float(np.mean(
                    [x["mean_realised_dwell"] for x in seg
                     if x.get("mean_realised_dwell") is not None])), 4)
                if any(x.get("mean_realised_dwell") is not None for x in seg)
                else None)

    out = dict(
        protocol=spec["protocol"], kind=kind,
        spec_file=os.path.relpath(spec_path, ROOT),
        spec_sha256=sha256(spec_path),
        spec_mtime=datetime.fromtimestamp(spec_mtime).isoformat(),
        evaluation_started=datetime.fromtimestamp(started).isoformat(),
        evaluation_finished=datetime.fromtimestamp(time.time()).isoformat(),
        seeds=[SEEDS[0], SEEDS[-1]], n_seeds=len(SEEDS),
        metric=dict(max_steps=MAX_STEPS,
                    rule="reward>=0.90 for 5 consecutive steps"),
        frozen_condition=frozen,
        conditions_order=list(conds),
        conditions=conds, statistics=stats,
        statistics_declared=declared,
        dwell_prediction_diagnostics=dwell,
        gain_prediction_diagnostics=gain,
        honesty=spec["honesty"],
        prior_results_reported_unchanged=spec.get(
            "prior_results_reported_unchanged", {}),
        note="Every condition was executed by this evaluator from the "
             "original runner scripts; no number is copied from a previous "
             "evaluation. DEV is exploratory, the confirmation run is the "
             "only confirmatory evidence.")
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("[spec-eval] wrote", args.out, flush=True)
    if frozen and declared.get("comparisons"):
        for name in declared["comparisons"]:
            if name in conds:
                print("[spec-eval] %s vs %s: %s | %s"
                      % (frozen["name"], name,
                         stats["mcnemar_" + name],
                         stats["bootstrap_" + name]), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
