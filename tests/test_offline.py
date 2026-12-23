"""Offline unit tests for PJ7: run in seconds on CPU, no MuJoCo / robosuite required.

The closed-loop helpers (temporal ensembling, Soft-Adaptive-TE, Hyst-Medoid, perturbation injection)
are exercised through the *real* rollout functions with a fake environment and fake policies.
Run:  python -m pytest tests -q
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import torch

from pj7 import config as C
from pj7 import envs, vision
from pj7.models import ACT

REPO = Path(__file__).resolve().parents[1]
EVID = REPO / "05_关键证据"


# ----------------------------------------------------------------------------- fakes
class FakeSim:
    def __init__(self):
        self.model = SimpleNamespace(get_joint_qpos_addr=lambda name: (0, 7))
        self.data = SimpleNamespace(qpos=np.zeros(7))

    def forward(self):
        pass


class FakeLiftEnv:
    """Minimal Lift stand-in: the cube is 'lifted' 0.12 m from step `lift_at` on; every action is recorded."""

    def __init__(self, lift_at: int = 5):
        self.sim = FakeSim()
        self.cube = SimpleNamespace(joints=["cube_joint0"])
        self.lift_at = lift_at
        self.t = 0
        self.actions: list[np.ndarray] = []

    def _obs(self):
        z = 0.82 + (0.12 if self.t >= self.lift_at else 0.0)
        img = np.zeros((84, 84, 3), np.uint8)
        return {
            "agentview_image": img, "robot0_eye_in_hand_image": img,
            "robot0_joint_pos": np.zeros(7), "robot0_eef_pos": np.array([0.0, 0.0, z]),
            "robot0_eef_quat": np.array([1.0, 0, 0, 0]), "robot0_gripper_qpos": np.zeros(2),
            "cube_pos": np.array([0.0, 0.0, z]), "gripper_to_cube_pos": np.zeros(3),
        }

    def reset(self):
        self.t, self.actions = 0, []
        return self._obs()

    def _get_observations(self, force_update=False):
        return self._obs()

    def step(self, a):
        self.actions.append(np.asarray(a, dtype=np.float64))
        self.t += 1
        return self._obs(), 0.0, False, {}


class ChunkModel:
    """Fake ACT: returns chunk_fn(call_index) as a (1, 32, 7) prediction."""

    def __init__(self, chunk_fn):
        self.chunk_fn, self.calls = chunk_fn, 0

    def __call__(self, img, st, training=False):
        ch = np.asarray(self.chunk_fn(self.calls), dtype=np.float32)
        self.calls += 1
        return torch.from_numpy(ch)[None], {}


NORM = dict(state_mean=np.zeros(16), state_std=np.ones(16), act_mean=np.zeros(7), act_std=np.ones(7))


def const_chunk(x: float) -> np.ndarray:
    ch = np.zeros((C.CHUNK_LEN, 7), np.float32)
    ch[:, 0] = x
    return ch


# ----------------------------------------------------------------------------- frozen protocol
def test_frozen_protocol_constants():
    assert C.LIFT_TEST_SEEDS == list(range(9000, 9020))
    assert C.PUSHT_TEST_SEEDS == list(range(10000, 10020))
    assert C.COLOR_UNSEEN_SEEDS_50 == list(range(9600, 9650))
    assert (C.LIFT_MARGIN, C.LIFT_GRASP_DIST_MAX, C.LIFT_HOLD_STEPS) == (0.10, 0.10, 10)
    assert (C.PUSHT_SUCCESS_COV, C.PUSHT_SUCCESS_DIST, C.PUSHT_SUCCESS_ANG, C.PUSHT_HOLD_STEPS) == (0.85, 0.025, 0.25, 10)
    assert (C.CHUNK_LEN, C.ACT_DIM, C.CAM_SIZE, C.CONTROL_FREQ) == (32, 7, 84, 20)


# ----------------------------------------------------------------------------- ZeroOracleEnvProxy
class _PrivEnv:
    sim = "PRIVILEGED"

    def _obs(self):
        return {"robot0_eef_pos": 1, "robot1_joint_pos": 2, "agentview_image": 3,
                "cube_pos": 4, "robot0_gripper_to_cube_pos": 5, "hammer_pos": 6, "object-state": 7}

    def reset(self):
        return self._obs()

    def step(self, a):
        return self._obs(), 9.9, True, {"secret": 1}


def test_zero_oracle_filters_and_blocks():
    p = envs.ZeroOracleEnvProxy(_PrivEnv())
    obs = p.reset()
    assert set(obs) == {"robot0_eef_pos", "robot1_joint_pos", "agentview_image"}
    obs2, r, done, info = p.step(None)
    assert set(obs2) == set(obs) and r == 0.0 and done is True and info == {}
    for name in ("sim", "model", "_get_observations", "cube"):
        with pytest.raises(PermissionError):
            getattr(p, name)
    with pytest.raises(AttributeError):  # __slots__: cannot attach a back door attribute
        p.backdoor = 1


# ----------------------------------------------------------------------------- success criteria
def test_lift_metrics_hold_and_reset():
    lifted = {"cube_pos": np.array([0, 0, 0.93]), "gripper_to_cube_pos": np.zeros(3)}
    low = {"cube_pos": np.array([0, 0, 0.85]), "gripper_to_cube_pos": np.zeros(3)}
    far = {"cube_pos": np.array([0, 0, 0.93]), "gripper_to_cube_pos": np.array([0.2, 0, 0])}
    hold = 0
    for _ in range(9):
        ok, hold, lift, _ = envs.lift_metrics(lifted, 0.82, hold)
        assert not ok
    ok, hold, lift, _ = envs.lift_metrics(lifted, 0.82, hold)
    assert ok and hold == 10 and lift == pytest.approx(0.11)
    assert envs.lift_metrics(low, 0.82, 9)[1] == 0      # not high enough -> counter resets
    assert envs.lift_metrics(far, 0.82, 9)[1] == 0      # cube not in gripper -> counter resets
    # fallback when gripper_to_cube_pos is absent (zero-oracle obs): uses eef vs cube distance
    no_g2c = {"cube_pos": np.array([0, 0, 0.93]), "robot0_eef_pos": np.array([0, 0, 0.95])}
    assert envs.lift_metrics(no_g2c, 0.82, 0)[1] == 1


def test_pusht_metrics_thresholds():
    env = SimpleNamespace(coverage=lambda: (0.86, 0.02, 0.2))
    ok, hold, *_ = envs.pusht_metrics(env, 9)
    assert ok and hold == 10
    for bad in [(0.84, 0.02, 0.2), (0.86, 0.03, 0.2), (0.86, 0.02, 0.3)]:
        env.coverage = lambda b=bad: b
        assert envs.pusht_metrics(env, 9)[1] == 0


def test_set_seed_syncs_samplers_and_is_deterministic():
    s1, s2 = SimpleNamespace(), SimpleNamespace()
    env = SimpleNamespace(placement_initializer=SimpleNamespace(samplers={"a": s1, "b": s2}))
    envs.set_seed(env, 9000)
    a = env.rng.random(5)
    assert env.placement_initializer.rng is env.rng and s1.rng is env.rng and s2.rng is env.rng
    envs.set_seed(env, 9000)
    assert np.array_equal(a, env.rng.random(5))


def test_proprio_state_is_16d_in_documented_order():
    obs = {"robot0_joint_pos": np.arange(7), "robot0_eef_pos": np.arange(7, 10),
           "robot0_eef_quat": np.arange(10, 14), "robot0_gripper_qpos": np.arange(14, 16)}
    assert np.array_equal(envs.get_proprio_state(obs), np.arange(16, dtype=np.float32))


# ----------------------------------------------------------------------------- vision / augmentation
def test_coordconv_grid():
    g = vision.COORD2_NP
    assert g.shape == (2, 84, 84) and g.dtype == np.float32
    assert np.allclose(g[0][:, 0], -1) and np.allclose(g[0][:, -1], 1)   # xx varies along columns
    assert np.allclose(g[1][0, :], -1) and np.allclose(g[1][-1, :], 1)   # yy varies along rows
    obs = {"agentview_image": np.full((84, 84, 3), 255, np.uint8), "robot0_eye_in_hand_image": np.zeros((84, 84, 3), np.uint8)}
    x = vision.dual_cam_coord_8ch(obs)
    assert x.shape == (8, 84, 84) and np.all(x[:3] == 1.0) and np.all(x[3:6] == 0.0)


def _red_cube_cam():
    cam = np.full((3, 20, 20), 0.5, np.float32)          # neutral grey table
    cam[:, 5:10, 5:15] = np.array([0.8, 0.1, 0.1])[:, None, None]   # lit face
    cam[:, 10:15, 5:15] = np.array([0.4, 0.05, 0.05])[:, None, None]  # shaded face
    return cam


def test_lambertian_recolor_keeps_background_and_shading_ratio():
    cam = _red_cube_cam()
    target = np.array([0.2, 0.3, 0.9], np.float32)
    out = vision._recolor_cube_lambertian(cam, target)
    assert np.array_equal(out[:, 0:5, :], cam[:, 0:5, :])            # background untouched
    lit, shade = out[:, 7, 7], out[:, 12, 7]
    assert np.allclose(lit, target * 1.0 + 0.02, atol=1e-6)            # 92nd pct of R = 0.8 -> shade 1.0
    assert (lit[2] - 0.02) / (shade[2] - 0.02) == pytest.approx(2.0)   # 0.8 / 0.4 brightness ratio preserved


def test_lambertian_aug_branch_frequencies():
    im6 = np.concatenate([_red_cube_cam(), _red_cube_cam()], axis=0)
    rng = np.random.default_rng(0)
    counts = {"native": 0, "recolor": 0, "gray": 0}
    n = 4000
    for _ in range(n):
        out = vision.apply_lambertian_aug_v3(im6, rng)
        assert out.min() >= 0.0 and out.max() <= 1.0
        if np.array_equal(out, im6):
            counts["native"] += 1
        elif np.allclose(out[0], out[1]) and np.allclose(out[1], out[2]):
            counts["gray"] += 1
        else:
            counts["recolor"] += 1
    assert abs(counts["native"] / n - 0.28) < 0.03
    assert abs(counts["recolor"] / n - 0.56) < 0.03
    assert abs(counts["gray"] / n - 0.16) < 0.03


def test_same_color_disambiguation_picks_center_blob():
    pytest.importorskip("scipy")
    from pj7.ext_envs import corrected_p0_disambig, red_connected_components

    img = np.full((84, 84, 3), 120, np.uint8)
    img[40:45, 40:45] = (200, 20, 20)   # target near image centre
    img[5:10, 70:75] = (200, 20, 20)    # same-colour decoy in a corner
    assert len(red_connected_components(img)) == 2
    p0, (u, v, a) = corrected_p0_disambig(img)
    assert (u, v, a) == (42.0, 42.0, 25) and np.all(np.isfinite(p0))


# ----------------------------------------------------------------------------- model
def test_act_backbone_keeps_6x6_grid_and_inference_is_deterministic():
    torch.manual_seed(0)
    m = ACT(state_dim=16, act_dim=7, img_channels=8)
    img, st = torch.rand(2, 8, 84, 84), torch.rand(2, 16)
    assert m.backbone(img).shape == (2, 256, 6, 6)                    # 36 visual tokens
    m.eval()
    with torch.no_grad():
        p1, aux = m(img, st, training=False)
        p2, _ = m(img, st, training=False)
    assert p1.shape == (2, 32, 7) and aux == {} and torch.equal(p1, p2)   # z = 0 at inference
    m.train()
    pred, aux = m(img, st, actions=torch.rand(2, 32, 7), kl_weight=1e-2, training=True)
    assert pred.shape == (2, 32, 7) and aux["kl"] >= 0.0
    assert float(aux["kl_loss"].detach()) == pytest.approx(1e-2 * aux["kl"], rel=1e-4)


# ----------------------------------------------------------------------------- closed loop (real rollout code)
def _te_expected(chunks, t, maxlen=12, m=0.025):
    ks = [k for k in range(max(0, t - maxlen + 1), t + 1) if t - k < C.CHUNK_LEN]
    w = np.array([math.exp(-m * (t - k)) for k in ks])
    w /= w.sum()
    return sum(wi * chunks[k][t - k] for wi, k in zip(w, ks))


def test_eval_lift_temporal_ensemble_and_early_stop():
    from pj7 import eval_lift

    chunk = lambda k: 0.001 * (10 * k + np.arange(C.CHUNK_LEN))[:, None].repeat(7, axis=1)
    env = FakeLiftEnv(lift_at=5)
    eval_lift._WORKER.update(model=ChunkModel(chunk), norm=NORM, device=torch.device("cpu"),
                             mode="coordconv", rgba=None, env=env, tracker=vision.CalStaticTrackerV3())
    res = eval_lift._rollout(9000)
    chunks = [chunk(k) for k in range(len(env.actions))]
    for t in range(len(env.actions)):          # covers the 12-chunk buffer saturating at t >= 12
        assert np.allclose(env.actions[t], _te_expected(chunks, t), atol=1e-6), t
    # lifted from env step 5 -> criterion first met after step 4, held 10 steps -> stops after 14 steps
    assert res["success"] and res["steps"] == 14 and res["max_hold"] == 10


def test_e9c_te_action_matches_eval_lift_weighting():
    import run_e9c_locked_consensus as e9c
    from collections import deque

    chunks = [np.full((C.CHUNK_LEN, 7), float(k)) for k in range(5)]
    buf = deque([(k, chunks[k]) for k in range(5)], maxlen=12)
    assert np.allclose(e9c._te_action(buf, 4), _te_expected(chunks, 4))


def _setup_e9(mod, models, env):
    mod._WORKER.clear()
    mod._WORKER.update(env=env, dev=torch.device("cpu"), orig_cube_style={},
                       coord_models=[(m, NORM, {}) for m in models])


def test_soft_adaptive_te_forgetting_factor():
    import run_e9_plus_upgrades as e9p

    tau0, gamma = 0.34, 8.0
    jump = ChunkModel(lambda k: const_chunk(0.5 if k >= 3 else 0.0))   # 0.5 xy innovation at step 3
    _setup_e9(e9p, [jump], FakeLiftEnv(lift_at=8))
    r = e9p._run_soft_te_task((9600, "red", 0.0, 8, tau0, gamma))
    assert r["min_forget"] == round(math.exp(-gamma * (0.5 - tau0)), 4)
    calm = ChunkModel(lambda k: const_chunk(0.1))                      # innovation 0 < tau0 -> never forgets
    _setup_e9(e9p, [calm], FakeLiftEnv(lift_at=8))
    assert e9p._run_soft_te_task((9600, "red", 0.0, 8, tau0, gamma))["min_forget"] == 1.0


def test_perturbation_is_instant_qpos_translation():
    import run_e9_plus_upgrades as e9p

    env = FakeLiftEnv(lift_at=10)
    _setup_e9(e9p, [ChunkModel(lambda k: const_chunk(0.0))], env)
    e9p._run_soft_te_task((9600, "red", 4.2, 2, 0.34, 8.0))
    un = math.hypot(1.0, 0.2)                                          # cube at x<=0, y<=0 -> pushed +x, +0.2y
    assert env.sim.data.qpos[0] == pytest.approx(0.042 / un)
    assert env.sim.data.qpos[1] == pytest.approx(0.042 * 0.2 / un)
    assert math.hypot(*env.sim.data.qpos[:2]) == pytest.approx(0.042)  # exactly 4.2 cm displacement


@pytest.mark.parametrize("b_steps, switches, leader", [(2, 0, 1), (None, 1, 2)])
def test_hyst_medoid_needs_three_consecutive_wins(b_steps, switches, leader):
    import run_e9c_locked_consensus as e9c

    A, B = (0.0, 1.0, 3.0), (0.0, 2.0, 0.2)   # A: model 1 is medoid; B: model 2 wins by > 1/0.65

    def sched(i):
        def f(k):
            in_b = k >= 5 and (b_steps is None or k < 5 + b_steps)
            return const_chunk((B if in_b else A)[i])
        return f

    _setup_e9(e9c, [ChunkModel(sched(i)) for i in range(3)], FakeLiftEnv(lift_at=10**6))
    r = e9c._run_locked_task((9600, "red", "hyst_medoid"))
    assert r["switches"] == switches and r["final_leader"] == leader


# ----------------------------------------------------------------------------- statistics
def test_mcnemar_matches_scipy_binomtest():
    from scipy.stats import binomtest
    import run_e9_plus_upgrades as e9p

    for n10, n01 in [(14, 0), (13, 1), (14, 2), (20, 2), (9, 1), (5, 5), (0, 0), (58, 0)]:
        a = [True] * n10 + [False] * n01 + [True] * 7
        b = [False] * n10 + [True] * n01 + [True] * 7
        ref = 1.0 if n10 + n01 == 0 else binomtest(min(n10, n01), n10 + n01, 0.5).pvalue
        assert e9p.mcnemar_exact_p(a, b) == pytest.approx(ref, rel=1e-9)
    # reported values: E7 58:0 -> 6.9e-18, E9a+ 4.2 cm 14:0 -> 1.22e-4, 3.5 cm 13:1 -> 0.001831
    assert f"{e9p.mcnemar_exact_p([True] * 58, [False] * 58):.1e}" == "6.9e-18"
    assert round(e9p.mcnemar_exact_p([True] * 14, [False] * 14), 6) == 0.000122
    assert round(e9p.mcnemar_exact_p([True] * 13 + [False], [False] * 13 + [True]), 6) == 0.001831


def test_auroc_edge_cases():
    import run_e9_plus_upgrades as e9p

    assert e9p.compute_auroc([1, 1, 0, 0], [0.9, 0.8, 0.2, 0.1]) == 1.0
    assert e9p.compute_auroc([0, 0, 1, 1], [0.9, 0.8, 0.2, 0.1]) == 0.0
    assert e9p.compute_auroc([1, 0, 1, 0], [0.5, 0.5, 0.5, 0.5]) == 0.5
    assert e9p.compute_auroc([0, 0, 0], [0.1, 0.2, 0.3]) == 0.5


def _walk(o):
    if isinstance(o, dict):
        yield o
        for v in o.values():
            yield from _walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from _walk(v)


def test_every_wilson_ci_in_evidence_is_recomputable():
    """Recompute every (n_ok, n, ci_lo, ci_hi) quadruple stored in the top-level evidence JSONs."""
    import run_e9_plus_upgrades as e9p

    checked = 0
    for f in sorted(EVID.glob("*.json")):
        for d in _walk(json.loads(f.read_text(encoding="utf-8"))):
            if all(k in d for k in ("n_ok", "n", "ci_lo", "ci_hi")) and isinstance(d["n"], int) and d["n"] > 0:
                _, lo, hi = e9p.wilson_ci(d["n_ok"], d["n"])
                assert abs(lo - d["ci_lo"]) <= 1.5e-3 and abs(hi - d["ci_hi"]) <= 1.5e-3, (f.name, d)
                checked += 1
    assert checked >= 40   # 50+ quadruples across the E1-E11 evidence files


@pytest.mark.parametrize("k, n, lo, hi", [(20, 20, 0.839, 1.0), (19, 20, 0.764, 0.991), (552, 600, 0.896, 0.939),
                                          (178, 200, 0.839, 0.926), (28, 30, 0.787, 0.982), (25, 60, 0.301, 0.543),
                                          (186, 200, 0.886, 0.958)])
def test_reported_headline_wilson_cis(k, n, lo, hi):
    import run_e9_plus_upgrades as e9p

    _, l, h = e9p.wilson_ci(k, n)
    assert abs(l - lo) <= 6e-4 and abs(h - hi) <= 6e-4   # docs round half-up to 0.1 pp (e.g. 0.8955 -> 89.6%)


def test_shape_competition_counts_match_docs():
    """Guards the corrected wording: Rect 29 -> 21 (-8); three-shape total 88 -> 81 (net -7)."""
    r = json.loads((EVID / "ext_v485_shape_incremental.json").read_text(encoding="utf-8"))["results"]
    assert (r["v482"]["rect"]["n_success"], r["v485"]["rect"]["n_success"]) == (29, 21)
    assert (r["v482"]["total"]["n_success"], r["v485"]["total"]["n_success"]) == (88, 81)


def test_calibration_and_evidence_index_integrity():
    """Guards VGE-Cal3 figures (3.41 -> 0.66 cm, Z corr 0.48 -> 0.76) and zero dead JSON refs in 05_关键证据/README.md."""
    import re

    fit = json.loads((EVID / "v449_cal_fit.json").read_text(encoding="utf-8"))
    cal = json.loads((EVID / "cal_meta.json").read_text(encoding="utf-8"))
    assert round(fit["raw_mean"] * 100, 2) == 3.41 and round(fit["cv_mean"] * 100, 2) == 0.66
    assert round((1.0 - fit["cv_mean"] / fit["raw_mean"]) * 100, 1) == 80.7
    assert round(cal["same_dim_corr_v2"][2], 2) == 0.48 and round(cal["same_dim_corr_cal"][2], 2) == 0.76

    readme = (EVID / "README.md").read_text(encoding="utf-8")
    for fn in set(re.findall(r"`([A-Za-z0-9_\-\.]+\.json)`", readme)):
        assert list(EVID.rglob(fn)), f"Dead JSON reference in 05_关键证据/README.md: {fn}"


# ----------------------------------------------------------------------------- E11 edge compression & Pages site
def test_e11_cvae_strip_is_bit_exact_and_fp16_shrinks_2x():
    import run_e11_edge_deployment as e11

    torch.manual_seed(7)
    m = ACT(state_dim=16, act_dim=7, img_channels=8).eval()
    img, st = torch.rand(2, 8, 84, 84), torch.rand(2, 16)
    m_strip = e11.strip_cvae_branch(m)
    assert all(not k.startswith(e11.DEAD_CVAE_ATTRS) for k in m_strip.state_dict())
    assert e11.count_params(m_strip) < e11.count_params(m) * 0.88
    prev_threads = torch.get_num_threads()
    torch.set_num_threads(1)
    try:
        with torch.no_grad():
            y_full, _ = m(img, st, training=False)
            y_strip, _ = m_strip(img, st, training=False)
    finally:
        torch.set_num_threads(prev_threads)
    assert torch.equal(y_full, y_strip)

    full_mb = e11.state_dict_size_mb(m)
    m_fp16, fp16_mb = e11.apply_fp16_roundtrip(m)
    assert full_mb / fp16_mb >= 2.3
    with torch.no_grad():
        y_fp16, _ = m_fp16(img, st, training=False)
    assert float((y_full - y_fp16).abs().mean() / y_full.abs().mean().clamp_min(1e-6)) < 2e-3


def test_e11_prune_sparsity_monotonic():
    import run_e11_edge_deployment as e11

    torch.manual_seed(11)
    m = ACT(state_dim=16, act_dim=7, img_channels=8).eval()
    _, _, sp20 = e11.apply_global_magnitude_pruning(m, 0.20)
    _, _, sp50 = e11.apply_global_magnitude_pruning(m, 0.50)
    assert 0.18 <= sp20 <= 0.22
    assert 0.48 <= sp50 <= 0.52


def test_e11_edge_deployment_evidence_integrity():
    d = json.loads((EVID / "ext_e11_edge_deployment.json").read_text(encoding="utf-8"))
    s = d["summary"]
    assert d["protocol"]["live_rollouts_executed"] == 360
    assert [s[k]["overall"]["n_ok"] for k in ("fp32_full", "strip_fp32", "strip_fp16", "strip_int8", "prune_20", "prune_35", "prune_50")] == [55, 55, 55, 55, 52, 43, 0]
    assert s["strip_fp32"]["chunk_max_drift"] == 0.0 and s["strip_fp16"]["compression_x"] >= 2.3
    assert s["fp32_full"]["pusht_20"]["n_ok"] == 19 and s["strip_int8"]["pusht_20"]["n_ok"] == 15


def _resolve_console_html() -> Path:
    p = REPO / "02_Pre汇报" / "PJ7_交互式实验与答辩控制台.html"
    if not p.is_file():
        b = REPO.parent / "04_实验结果与可视化" / "PJ7_交互式实验与答辩控制台.html"
        if b.is_file():
            return b
    return p


def _resolve_pptx_file() -> Path:
    p = REPO / "02_Pre汇报" / "PJ7_期末答辩汇报.pptx"
    if not p.is_file():
        b = REPO.parent / "05_Pre材料" / "PJ7_期末答辩汇报.pptx"
        if b.is_file():
            return b
    return p


def test_console_links_resolve_and_no_stale_pages_workflow():
    import re

    # Private repo must NOT keep stale GitHub Pages workflow or root index.html/.nojekyll clutter
    assert not (REPO / ".github" / "workflows" / "pages.yml").exists()
    assert not (REPO / "index.html").exists()
    assert not (REPO / ".nojekyll").exists()
    for html_path in (_resolve_console_html(),):
        assert html_path.is_file(), f"Missing generated HTML: {html_path}"
        txt = html_path.read_text(encoding="utf-8")
        assert "注意力转移" not in txt, f"Stale overclaim wording found in {html_path.name}"
        resolved = 0
        for attr in re.findall(r'(?:src|href)="([^"]+)"', txt):
            if attr.startswith(("http://", "https://", "#", "mailto:", "javascript:")) or "${" in attr:
                continue
            target = (html_path.parent / attr).resolve()
            assert target.is_file(), f"Broken local asset in {html_path.name}: {attr} -> {target}"
            resolved += 1
        assert resolved >= 40, f"Expected >=40 local assets in {html_path.name}, got {resolved}"
        assert 'id="svg-wave3"' in txt and 'id="wave3-playground"' in txt and "runLiveDemo('wave3')" in txt
        assert "30.82" in txt and "17.53" in txt and "Q17." in txt

    pptx_path = _resolve_pptx_file()
    assert pptx_path.is_file() and pptx_path.stat().st_size < 50_000_000, (
        f"PPTX exceeds 50MB GitHub warning threshold: {pptx_path.stat().st_size / 1e6:.2f} MB"
    )
    for doc_rel in ("README.md", "03_代码与复现/README.md", "03_代码与复现/tools/pack_submission.py"):
        doc_txt = (REPO / doc_rel).read_text(encoding="utf-8")
        for stale in ("E1–E14", "E1-E14", "16 支", "43 项", "35 项 GitHub"):
            assert stale not in doc_txt, f"Stale count {stale!r} leaked in {doc_rel}"


def test_pack_submission_budget_and_console_bundle_links():
    import importlib.util
    import re

    spec = importlib.util.spec_from_file_location("pack_submission", REPO / "03_代码与复现" / "tools" / "pack_submission.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    items, st = mod.collect_plan(None)
    assert st["ckpt_count"] == 4
    assert st["visual_bytes"] <= mod.VISUAL_LIMIT_BYTES
    arc_set = {arc for _, arc in items}

    raw_html = _resolve_console_html().read_text(encoding="utf-8")
    bundled = mod.rewrite_console_for_bundle(raw_html)
    assert "../assets/" not in bundled and "demo_videos/" not in bundled
    assert 'href="../05_Pre材料/PJ7_期末答辩汇报.pptx"' in bundled
    assert 'const FIG_PREFIX = "出版级图表_450DPI/";' in bundled
    assert 'const VIDEO_PREFIX = "闭环演示视频_1440x880/";' in bundled
    for attr in re.findall(r'(?:src|href)="([^"]+)"', bundled):
        if attr.startswith(("http://", "https://", "#", "mailto:", "javascript:")) or "${" in attr:
            continue
        if attr.startswith("../"):
            resolved_arc = attr[3:]
        else:
            resolved_arc = f"04_实验结果与可视化/{attr}"
        assert resolved_arc in arc_set, f"Broken bundled console link: {attr} -> {resolved_arc}"


def test_reproduce_e11_smoke_and_console_ledger():
    import importlib.util

    spec = importlib.util.spec_from_file_location("reproduce_cli", REPO / "reproduce.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.run_e11_smoke()

    for html_path in (_resolve_console_html(),):
        txt = html_path.read_text(encoding="utf-8")
        assert '"e10_rgbd250":' in txt and '"e11_fp16_60":' in txt and '"e12c_cmd350":' in txt
        assert '"e13c_sym350":' in txt and '"e14b_pusht200":' in txt and '"e8d_twoarm60":' in txt
        assert '"e15_lift350":' in txt and '"e16_wam450":' in txt and '"e17_bn300":' in txt
        assert "2,840 条实测记录" in txt


def test_e12_causal_dualstream_forward_and_geo8_equivalence():
    import run_e12_causal_rgbd as e12

    torch.manual_seed(12)
    m = e12.CausalDualStreamRGBDACT(state_dim=16, act_dim=7, chunk_len=32).eval()
    n_params = sum(p.numel() for p in m.parameters())
    assert 6_800_000 < n_params < 7_000_000, f"Unexpected CMD-RGBD-ACT param count: {n_params}"

    av_d = np.random.default_rng(12).random((84, 84), dtype=np.float32)
    wr_d = np.random.default_rng(13).random((84, 84), dtype=np.float32)
    g_np = e12.build_geo8_np(av_d, wr_d)
    coord_t = torch.from_numpy(e12.COORD2_NP).float().unsqueeze(0)
    g_t = e12.build_geo8_torch(
        torch.from_numpy(av_d)[None, None], torch.from_numpy(wr_d)[None, None], coord_t
    )[0].numpy()
    assert np.allclose(g_np, g_t, atol=1e-5)

    rgb8 = torch.rand(2, 8, 84, 84)
    geo8 = torch.from_numpy(g_np).unsqueeze(0).repeat(2, 1, 1, 1)
    st = torch.rand(2, 16)
    with torch.no_grad():
        pred, aux = m(rgb8, geo8, st, return_attn=True)
    assert pred.shape == (2, 32, 7) and torch.isfinite(pred).all()
    attn_sum = aux["attn_rgb"] + aux["attn_geo"] + aux["attn_proprio"]
    assert torch.allclose(attn_sum, torch.ones_like(attn_sum), atol=1e-4)


def test_e12_causal_rgbd_evidence_integrity():
    d = json.loads((EVID / "ext_e12_causal_rgbd.json").read_text(encoding="utf-8"))
    s = d["summary"]
    assert d["protocol"]["live_rollouts_executed"] == 2100
    assert len(d["rows"]) == 2100
    assert s["e10_dr_rgbd_10ch"]["overall_350"]["n_ok"] == 201
    assert s["e12a_depth_only"]["overall_350"]["n_ok"] == 281 and s["e12a_depth_only"]["s7_depth_dropout"]["n_ok"] == 0
    assert s["e12b_early_moddrop"]["overall_350"]["n_ok"] == 245
    assert s["e12c_cmd_rgbd"]["e10_5suites_250"]["n_ok"] == 229 and s["e12c_cmd_rgbd"]["overall_350"]["n_ok"] == 293
    assert s["e12d_cmd_rgbd_v2"]["overall_350"]["n_ok"] == 82 and s["e12e_cmd_rgbd_softgate"]["overall_350"]["n_ok"] == 86


def test_e2_single_cam_sample_batch_latch_rollout_and_mujoco_pin():
    from pj7 import eval_lift, train as pj7_train

    ep = {
        "av": np.full((12, 3, 84, 84), 128, dtype=np.uint8),
        "wr": None,
        "states": np.zeros((12, 19), dtype=np.float32),
        "acts": np.zeros((12, 7), dtype=np.float32),
        "state_key": "obs/state_call",
    }
    norm = {
        "state_mean": np.zeros(19, dtype=np.float32),
        "state_std": np.ones(19, dtype=np.float32),
        "act_mean": np.zeros(7, dtype=np.float32),
        "act_std": np.ones(7, dtype=np.float32),
    }
    rng = np.random.default_rng(0)
    im, st, ac = pj7_train.sample_batch([ep], norm, "lift_v456", 4, rng, img_aug=True)
    assert im.shape == (4, 3, 84, 84) and st.shape == (4, 19) and ac.shape == (4, C.CHUNK_LEN, 7)
    assert float(im.min()) >= 0.0 and float(im.max()) <= 1.0

    with pytest.raises(ValueError, match="obs/wrist_image"):
        pj7_train.sample_batch([ep], norm, "lift_coordconv", 2, rng)

    tracker = vision.CalLatchTracker()
    img = np.zeros((84, 84, 3), dtype=np.uint8)
    img[40:46, 40:46] = (200, 20, 20)
    f0, det0 = tracker.estimate(img, np.array([0.0, 0.0, 0.90]), 0.08)
    assert det0 and tracker.latched is None and f0.shape == (3,)
    f1, _ = tracker.estimate(img, tracker.p0, 0.04)
    assert tracker.latched is not None and np.allclose(f1, tracker.latched)

    env = FakeLiftEnv(lift_at=5)
    norm19 = dict(state_mean=np.zeros(19), state_std=np.ones(19), act_mean=np.zeros(7), act_std=np.ones(7))
    for mode, skey in [("call", "obs/state_call"), ("aug", "obs/state_aug")]:
        eval_lift._WORKER.update(
            model=ChunkModel(lambda k: const_chunk(0.01)),
            norm=norm19,
            cfg={"state_dim": 19, "img_channels": 3, "state_key": skey},
            device=torch.device("cpu"),
            mode=mode,
            img_ch=3,
            dual_cam=False,
            rgba=None,
            env=env,
            tracker=vision.CalLatchTracker(),
        )
        r = eval_lift._rollout(9500)
        assert r["success"] and r["steps"] == 14

    assert "mujoco==3.3.7" in (REPO / "requirements.txt").read_text(encoding="utf-8")
    assert "mujoco==3.3.7" in (REPO / "environment.yml").read_text(encoding="utf-8")


def test_e2_bundled_hdf5_3ch_train_with_state_key(tmp_path):
    pytest.importorskip("h5py")
    from pj7 import train as pj7_train
    from pj7.models import load_act_checkpoint

    demo = REPO / "03_代码与复现" / "02_demos" / "lift_demos_cal.hdf5"
    out_pt = tmp_path / "e2_call_smoke.pt"
    pj7_train.train(
        "lift_v456",
        demo,
        out_pt,
        n_demos=5,
        steps=2,
        batch_size=4,
        seed=1111,
        device_str="cpu",
        state_key="obs/state_call",
        img_aug=True,
    )
    m, _, cfg = load_act_checkpoint(out_pt, torch.device("cpu"))
    assert cfg["img_channels"] == 3 and cfg["state_dim"] == 19
    assert cfg["state_key"] == "obs/state_call" and cfg["img_aug"] is True
    assert sum(p.numel() for p in m.parameters()) == 7559623


def test_e13_pr_dual_expert_and_zero_param_routing():
    import run_e13_sym_cmd_rgbd as e13

    torch.manual_seed(13)
    m_sym = e13.SymCausalDualStreamRGBDACT(state_dim=16, act_dim=7, chunk_len=32).eval()
    m_pr = e13.PhysicsRoutedDualExpertRGBDACT(state_dim=16, act_dim=7, chunk_len=32).eval()
    n_sym = sum(p.numel() for p in m_sym.parameters())
    n_pr = sum(p.numel() for p in m_pr.parameters())
    assert 6_800_000 < n_sym < 7_000_000
    assert 5_500_000 < n_pr < 6_000_000  # Strictly smaller than 7.58M early-fusion & 6.92M E12c

    rgb8 = torch.rand(2, 8, 84, 84)
    geo8 = torch.rand(2, 8, 84, 84)
    st = torch.rand(2, 16)
    with torch.no_grad():
        # Both live -> geo-anchored fusion weight in [0.68, 0.98], weights sum to 1
        p_both, a_both = m_pr(rgb8, geo8, st, return_attn=True)
        assert p_both.shape == (2, 32, 7) and torch.isfinite(p_both).all()
        assert torch.allclose(a_both["v_rgb"], torch.ones(2)) and torch.allclose(a_both["v_geo"], torch.ones(2))
        assert torch.allclose(a_both["g_rgb"] + a_both["g_geo"], torch.ones(2, 1), atol=1e-5)
        assert (a_both["g_geo"] >= 0.68).all()
        # RGB blackout (raw RGB channels 0..5 = 0) -> pure Geo expert routing
        rgb_dead = rgb8.clone()
        rgb_dead[:, :6] = 0.0
        p_no_rgb, a_no_rgb = m_pr(rgb_dead, geo8, st, return_attn=True)
        assert torch.allclose(a_no_rgb["v_rgb"], torch.zeros(2)) and torch.allclose(a_no_rgb["attn_geo"], torch.ones(2))
        assert torch.allclose(a_no_rgb["attn_rgb"], torch.zeros(2)) and torch.isfinite(p_no_rgb).all()
        # Depth dropout (raw Geo channels 0..5 = 0) -> pure RGB expert routing (zero Geo hijacking)
        geo_dead = geo8.clone()
        geo_dead[:, :6] = 0.0
        p_no_geo, a_no_geo = m_pr(rgb8, geo_dead, st, return_attn=True)
        assert torch.allclose(a_no_geo["v_geo"], torch.zeros(2)) and torch.allclose(a_no_geo["attn_rgb"], torch.ones(2))
        assert torch.allclose(a_no_geo["attn_geo"], torch.zeros(2)) and torch.isfinite(p_no_geo).all()


def test_e14_pusht_cross_paradigm_dual_expert_shapes_and_budgets():
    import run_e14_pusht_dualstream as e14

    torch.manual_seed(14)
    m_ea = e14.build_e14_model("e14a_pusht_early_act").eval()
    m_sa = e14.build_e14_model("e14b_pusht_sym_act").eval()
    m_ef = e14.build_e14_model("e14c_pusht_early_flow").eval()
    m_sf = e14.build_e14_model("e14d_pusht_sym_flow").eval()

    # Dual-expert variants strictly stay UNDER their Early-Fusion parameter budgets!
    assert sum(p.numel() for p in m_sa.parameters()) < sum(p.numel() for p in m_ea.parameters())
    assert sum(p.numel() for p in m_sf.parameters()) < sum(p.numel() for p in m_ef.parameters())

    rgb8 = torch.rand(2, 8, 84, 84)
    geo8 = torch.rand(2, 8, 84, 84)
    st = torch.rand(2, 16)
    with torch.no_grad():
        pa, aa = m_sa(rgb8, geo8, st)
        pf, af = m_sf.sample(rgb8, geo8, st, ode_steps=2)
        assert pa.shape == (2, 32, 7) and torch.isfinite(pa).all()
        assert pf.shape == (2, 32, 7) and torch.isfinite(pf).all()
        geo_dead = geo8.clone()
        geo_dead[:, :6] = 0.0
        pf_d0, af_d0 = m_sf.sample(rgb8, geo_dead, st, ode_steps=2)
        assert pf_d0.shape == (2, 32, 7) and torch.allclose(af_d0["g_geo"], torch.zeros(2, 1))
        assert torch.allclose(af_d0["g_rgb"], torch.ones(2, 1))


def test_e8d_zero_oracle_proxy_and_3d_backprojection_math():
    import run_e8d_twoarm_depth_servo as e8d

    class _DummyEnv:
        sim = "FORBIDDEN"

        def reset(self):
            return {
                "agentview_image": np.zeros((e8d.CAM_H, e8d.CAM_W, 3), dtype=np.uint8),
                "agentview_depth": np.ones((e8d.CAM_H, e8d.CAM_W, 1), dtype=np.float32) * 0.5,
                "robot0_eef_pos": np.zeros(3, dtype=np.float32),
                "handle_xpos": np.array([9.9, 9.9, 9.9], dtype=np.float32),
                "hammer_pos": np.array([9.9, 9.9, 9.9], dtype=np.float32),
                "object-state": np.ones(14, dtype=np.float32),
            }

        def step(self, a):
            return self.reset(), 0.0, False, {"secret": 1}

        def _check_success(self):
            return False

    proxy = e8d.StrictZeroOracleRGBDProxy(_DummyEnv())
    obs = proxy.reset()
    assert "agentview_image" in obs and "robot0_eef_pos" in obs
    assert "handle_xpos" not in obs and "hammer_pos" not in obs and "object-state" not in obs
    with pytest.raises(PermissionError):
        _ = proxy.sim

    # Verify pinhole backprojection round-trip math with identity camera at origin
    znear, zfar, z_m = 0.1, 10.0, 1.0
    d_buf = (1.0 - znear / z_m) / (1.0 - znear / zfar)
    K = np.array([[100.0, 0.0, e8d.CAM_W / 2.0], [0.0, 100.0, e8d.CAM_H / 2.0], [0.0, 0.0, 1.0]], dtype=np.float64)
    calib = {"znear": znear, "zfar": zfar, "cams": {"agentview": {"K": K, "E": np.eye(4, dtype=np.float64)}}}
    fake_obs = {
        "agentview_image": np.full((e8d.CAM_H, e8d.CAM_W, 3), 128, dtype=np.uint8),
        "agentview_depth": np.full((e8d.CAM_H, e8d.CAM_W, 1), d_buf, dtype=np.float32),
    }
    pts, cols = e8d.backproject_rgbd_world(fake_obs, calib, cams=("agentview",), ray_inward_offset=0.0)
    assert pts.shape == (e8d.CAM_H * e8d.CAM_W, 3) and cols.shape == (e8d.CAM_H * e8d.CAM_W, 3)
    assert np.allclose(pts[:, 2], 1.0, atol=1e-3)
    pts_off, _ = e8d.backproject_rgbd_world(fake_obs, calib, cams=("agentview",), ray_inward_offset=0.015)
    assert float(pts_off[:, 2].mean()) > 1.012


def test_e13_e14_e8d_evidence_integrity():
    d13 = json.loads((EVID / "ext_e13_sym_cmd_rgbd.json").read_text(encoding="utf-8"))
    s13 = d13["summary"]
    assert s13["e13a_sym_zerofill"]["overall_350"]["n_ok"] == 281 and s13["e13b_sym_cmd_full"]["overall_350"]["n_ok"] == 266
    assert s13["e13c_pr_dual_expert"]["e10_5suites_250"]["n_ok"] == 244
    assert s13["e13c_pr_dual_expert"]["s6_rgb_blackout"]["n_ok"] == 48
    assert s13["e13c_pr_dual_expert"]["s7_depth_dropout"]["n_ok"] == 45
    assert s13["e13c_pr_dual_expert"]["overall_350"]["n_ok"] == 337
    assert s13["e13c_pr_dual_expert"]["s6_rgb_blackout"]["mean_attn_geo"] == 1.0
    assert s13["e13c_pr_dual_expert"]["s7_depth_dropout"]["mean_attn_rgb"] == 1.0

    d14 = json.loads((EVID / "ext_e14_pusht_dualstream.json").read_text(encoding="utf-8"))
    s14 = d14["summary"]
    assert s14["e14a_pusht_early_act"]["overall_200"]["n_ok"] == 73
    assert s14["e14b_pusht_sym_act"]["overall_200"]["n_ok"] == 139
    assert s14["e14c_pusht_early_flow"]["overall_200"]["n_ok"] == 66
    assert s14["e14d_pusht_sym_flow"]["overall_200"]["n_ok"] == 68

    d8d = json.loads((EVID / "ext_e8d_twoarm_depth_servo.json").read_text(encoding="utf-8"))
    assert d8d["e8d_rgbd_1att"]["fresh_30"]["n_ok"] == 15 and d8d["e8d_rgbd_1att"]["combined_60"]["n_ok"] == 31
    assert d8d["e8d_rgbd_dual"]["fresh_30"]["n_ok"] == 16 and d8d["e8d_rgbd_dual"]["combined_60"]["n_ok"] == 35


def test_e15_conformal_certificate_stale_and_safehold():
    import run_e13_sym_cmd_rgbd as e13
    import run_e15_self_certifying_routing as e15

    rng = np.random.default_rng(15)
    # Fit normal-only certificate on clean synthetic latents + low-HF smooth images
    lats = rng.normal(0.0, 1.0, size=(128, 32)).astype(np.float32)
    smooth_phys = np.stack([e15._raw_phys_stats_np(np.full((6, 16, 16), 0.5, np.float32)) for _ in range(128)])
    cert = e15.NormalManifoldCertificate()
    cert.fit(lats, smooth_phys)
    cal = cert.set_conformal_thresholds(
        [0.5 + 0.05 * i for i in range(40)],
        [0.2 + 0.02 * i for i in range(40)],
        alpha=0.05,
    )
    assert cal["n_cal"] == 40 and cal["union_bound"] == pytest.approx(2.0 / 41.0, abs=1e-4)
    # Heavy sensor noise triggers high-frequency channel OOD even with std >> 1e-4
    noisy_phys = e15._raw_phys_stats_np(np.clip(rng.normal(0.8, 0.35, size=(6, 32, 32)).astype(np.float32), 0.0, 1.0))
    _, zm, zh = cert.score_single(np.zeros(32, dtype=np.float32), noisy_phys)
    assert cert.is_ood(zm, zh)

    # Verify router dual-fault Safe-Hold + frozen-stream temporal latch
    torch.manual_seed(15)
    m = e13.PhysicsRoutedDualExpertRGBDACT(hidden=60).eval()
    c_r = e15.NormalManifoldCertificate()
    c_g = e15.NormalManifoldCertificate()
    c_r.fit(rng.normal(0.0, 1.0, size=(64, 120)).astype(np.float32), smooth_phys[:64])
    c_g.fit(rng.normal(0.0, 1.0, size=(64, 120)).astype(np.float32), smooth_phys[:64])
    c_r.tau_maha, c_r.tau_hf = 5.0, 2.5
    c_g.tau_maha, c_g.tau_hf = 5.0, 2.5
    router = e15.SelfCertifyingRouter(c_r, c_g, use_stale_check=True, enable_safehold=True)
    # Feed moving eef with identical frozen geo frames -> must latch geo_stale_latched!
    st = torch.zeros(1, 16)
    geo_frozen = np.full((8, 84, 84), 0.5, dtype=np.float32)
    geo_frozen[0, 10:20, 10:20] = 0.7  # non-zero std so binary detector is fooled
    for step in range(5):
        rgb = np.full((8, 84, 84), 0.4 + 0.03 * step, dtype=np.float32)
        rgb[0, :10, :10] = 0.8
        eef = np.array([0.0, 0.0, 0.85 - 0.01 * step], dtype=np.float32)
        pred, info = router.step_route(m, rgb, geo_frozen, rgb[:6], geo_frozen[:6], st, eef, torch.device("cpu"))
        assert pred is None or pred.shape == (32, 7)
    assert router.geo_stale_latched and info["geo_flagged"]
    # Dual high-HF noise -> Safe-Hold abstention (pred is None)
    rgb_bad = np.clip(rng.normal(0.82, 0.35, size=(8, 84, 84)).astype(np.float32), 0.0, 1.0)
    geo_bad = np.clip(rng.normal(0.85, 0.30, size=(8, 84, 84)).astype(np.float32), 0.0, 1.0)
    pred_sh, info_sh = router.step_route(m, rgb_bad, geo_bad, rgb_bad[:6], geo_bad[:6], st, np.zeros(3, np.float32), torch.device("cpu"))
    assert pred_sh is None and info_sh["safehold"] is True


def test_e16_wam_act_forward_world_model_and_cycle_rerank():
    import run_e16_world_action_model as e16

    torch.manual_seed(16)
    m = e16.WAMCoordConvACT(use_world_model=True).eval()
    img = torch.rand(2, 8, 84, 84)
    st = torch.rand(2, 16)
    with torch.no_grad():
        pred, z0 = m(img, st, return_latent=True)
        assert pred.shape == (2, 32, 7) and z0.shape == (2, 256) and torch.isfinite(pred).all()
        (z4, q4), (z8, q8) = m.predict_world(z0, st, pred)
        assert z4.shape == (2, 256) and q4.shape == (2, 16) and z8.shape == (2, 256) and q8.shape == (2, 16)
        a_inv = m.predict_idm(z0, z4, st, q4)
        assert a_inv.shape == (2, 4, 7) and torch.isfinite(a_inv).all()
        best_p, ce = m.act_with_cycle_rerank(img[:1], st[:1], n_cand=3)
        assert best_p.shape == (1, 32, 7) and ce >= 0.0

    mp = e16.PushTWAMDualACT(hidden=96, use_world_model=True).eval()
    with torch.no_grad():
        pp, aux = mp(img, img, st)
        assert pp.shape == (2, 32, 7) and torch.isfinite(pp).all() and "w_geo" in aux


def test_e17_bn_freeze_vs_drift_mechanism():
    pytest.importorskip("torchvision")
    import run_e17_transfer_and_depth_anything as e17

    torch.manual_seed(17)
    m_eval = e17.ResNet18DualCamACT(pretrained=False, hidden=64, nheads=4, enc_layers=1, dec_layers=1, dim_ff=128)
    m_drift = e17.ResNet18DualCamACT(pretrained=False, hidden=64, nheads=4, enc_layers=1, dec_layers=1, dim_ff=128)
    m_drift.load_state_dict(m_eval.state_dict())
    m0_e, v0_e = m_eval.snapshot_bn_stats()
    m0_d, v0_d = m_drift.snapshot_bn_stats()

    m_eval.train()
    for bm in m_eval.backbone_modules():
        bm.eval()
    m_drift.train()
    x = torch.randn(4, 6, 84, 84) * 3.0 + 2.0
    st = torch.zeros(4, 16)
    _ = m_eval(x, st)
    _ = m_drift(x, st)
    m1_e, v1_e = m_eval.snapshot_bn_stats()
    m1_d, v1_d = m_drift.snapshot_bn_stats()
    assert float(np.linalg.norm(m1_e - m0_e)) == 0.0 and float(np.linalg.norm(v1_e - v0_e)) == 0.0
    assert float(np.linalg.norm(m1_d - m0_d)) > 0.0 and float(np.linalg.norm(v1_d - v0_d)) > 0.0


def test_e15_e16_e17_evidence_integrity():
    d15 = json.loads((EVID / "ext_e15_self_certifying_routing.json").read_text(encoding="utf-8"))
    assert d15["lift"]["summary"]["baseline_e13c_std"]["task_6suites_300"]["n_ok"] == 206
    assert d15["lift"]["summary"]["ours_e15_sc_pr_act"]["task_6suites_300"]["n_ok"] == 276
    assert d15["lift"]["summary"]["ours_e15_sc_pr_act"]["f7_dual_fault_safehold"]["safehold_n"] == 50
    assert d15["pusht"]["summary"]["baseline_e14b_std"]["overall_200"]["n_ok"] == 155
    assert d15["pusht"]["summary"]["ours_e15_sc_pr_act"]["overall_200"]["n_ok"] == 169

    d16 = json.loads((EVID / "ext_e16_world_action_model.json").read_text(encoding="utf-8"))
    s16a = d16["track_a_lift_20demos"]["summary"]
    assert s16a["e16a_act_20d"]["color4"]["overall_200"]["n_ok"] == 76
    assert s16a["e16b_wam_act_20d"]["color4"]["overall_200"]["n_ok"] == 115
    assert s16a["e16c_wam_act_rerank"]["color4"]["overall_200"]["n_ok"] == 117
    assert d16["track_b_pusht_sim2real"]["summary"]["e16d_pusht_pr_act_dr"]["overall_200"]["n_ok"] == 73
    assert d16["track_b_pusht_sim2real"]["summary"]["e16e_pusht_wam_pr"]["overall_200"]["n_ok"] == 63

    d17 = json.loads((EVID / "ext_e17_transfer_and_depth_anything.json").read_text(encoding="utf-8"))
    s17a = d17["part_a_transfer_bn_audit"]["summary"]
    assert s17a["e17b_frozen_evalbn"]["overall_300"]["n_ok"] == 166
    assert s17a["e17c_frozen_trainbn"]["overall_300"]["n_ok"] == 84
    assert s17a["e17e_full_ft_difflr"]["overall_300"]["n_ok"] == 282
    s17b = d17["part_b_depth_anything_v2"]["summary"]
    assert s17b["e17_rgb_only_ref"]["sim2real_s1s3s5_150"]["n_ok"] == 117
    assert s17b["e17g_dav2_pseudogeo"]["sim2real_s1s3s5_150"]["n_ok"] == 52
    assert s17b["e17h_dav2_dual_rgbonly"]["sim2real_s1s3s5_150"]["n_ok"] == 87






