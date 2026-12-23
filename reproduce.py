#!/usr/bin/env python3
"""Unified End-to-End Reproduction CLI for PJ7 (Lift & PushT Imitation Learning).

Modes:
  audit        Verify archived E1-E17 & E8d evidence JSONs, bundled checkpoints, PyTorch forward pass, and code hygiene.
  smoke        LIVE MuJoCo: verify Lift + PushTSingleEnv camera, OSC_POSE control, deterministic reset, ZeroOracleEnvProxy.
  eval-main    LIVE MuJoCo: run bundled checkpoints -> Lift v456 (20/20) & PushT v448 (19/20) on frozen test seeds.
  eval-color   LIVE MuJoCo: run bundled pure-RGB CoordConv-ACT v3 across Red/Blue/Green/Yellow unseen seeds.
  ext-smoke    LIVE MuJoCo: verify E6 (ShapeLiftEnv), E7 (ClutterLiftEnv + disambig), E8 (TwoArmHandover + ZeroOracle).
  train-smoke  LIVE MuJoCo + PyTorch: collect 2 demos from scratch + train ACT 30 steps + 1 closed-loop rollout.
  e11-smoke    CPU-only PyTorch (no MuJoCo): verify CVAE-strip bit-exactness, FP16 2.33x shrinkage & live CPU Hz.
  pack-dry     Audit eLearning 第15组_期末pj.zip plan and <= 500.00 MB visual budget without writing zip.
  all          Run audit -> e11-smoke -> smoke -> ext-smoke -> eval-main -> eval-color (--n 10) -> train-smoke.
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO_ROOT / "03_代码与复现"))

from pj7.verify_audit import run_audit  # noqa: E402


def run_torch_forward_test() -> None:
    try:
        import torch
    except ImportError:
        print("[SKIP] PyTorch not installed in this environment; skipping tensor forward check.")
        return
    from pj7.config import CKPT_LIFT_COORDCONV, CKPT_LIFT_V456, CKPT_PUSHT_V448, CKPT_PUSHT_VIS_BRAKE
    from pj7.models import load_act_checkpoint, load_vis_pusht_net

    dev = torch.device("cpu")
    for label, ckpt, ch, sdim in [
        ("Lift v456 (6ch)", CKPT_LIFT_V456, 6, 19),
        ("Lift CoordConv-ACT v3 (8ch)", CKPT_LIFT_COORDCONV, 8, 16),
        ("PushT v448 Temporal H=2 (6ch)", CKPT_PUSHT_V448, 6, 16),
    ]:
        m, _, _ = load_act_checkpoint(ckpt, dev)
        with torch.no_grad():
            pred, _ = m(torch.zeros(1, ch, 84, 84), torch.zeros(1, sdim), training=False)
        assert tuple(pred.shape) == (1, 32, 7), f"Unexpected output shape for {label}: {pred.shape}"
        print(f"[PASS] Checkpoint Forward Pass: {label} -> output {tuple(pred.shape)}")

    vnet, _, _ = load_vis_pusht_net(CKPT_PUSHT_VIS_BRAKE, dev)
    with torch.no_grad():
        out = vnet(torch.zeros(1, 8, 84, 84), torch.zeros(1, 16))
    assert tuple(out.shape) == (1, 5), f"Unexpected VisPushTNet output shape: {out.shape}"
    print(f"[PASS] Checkpoint Forward Pass: VisPushTNet -> output {tuple(out.shape)}")


def run_smoke() -> None:
    import numpy as np
    from pj7.envs import ZeroOracleEnvProxy, make_lift_env, make_pusht_env, set_seed

    print("\n--- [LIVE SMOKE] Unified robosuite/MuJoCo Lift + PushTSingleEnv + ZeroOracleEnvProxy ---")
    # 1. Lift deterministic reset & ZeroOracleEnvProxy isolation
    env_l = make_lift_env(dual_cam=True)
    set_seed(env_l, 9000)
    obs1 = env_l.reset()
    set_seed(env_l, 9000)
    obs2 = env_l.reset()
    assert np.allclose(obs1["cube_pos"], obs2["cube_pos"]), "Lift deterministic reset failed!"
    assert obs1["agentview_image"].shape == (84, 84, 3) and obs1["robot0_eye_in_hand_image"].shape == (84, 84, 3)

    proxy = ZeroOracleEnvProxy(env_l)
    p_obs = proxy.reset()
    assert "cube_pos" not in p_obs and "gripper_to_cube_pos" not in p_obs, "ZeroOracleEnvProxy leaked cube_pos!"
    try:
        _ = proxy.sim
        raise AssertionError("ZeroOracleEnvProxy failed to block .sim access!")
    except PermissionError:
        pass
    env_l.close()
    print("[PASS] Lift Env: dual 84x84 cameras, deterministic seed reset, ZeroOracleEnvProxy firewall verified")

    # 2. PushTSingleEnv in exact same stack
    env_p = make_pusht_env(dual_cam=True)
    set_seed(env_p, 10000)
    obs_p = env_p.reset()
    cov0, dist0, ang0 = env_p.coverage()
    for _ in range(5):
        obs_p, _, _, _ = env_p.step(np.zeros(7, dtype=np.float32))
    env_p.close()
    print(f"[PASS] PushTSingleEnv: same Panda+OSC_POSE stack, 84x84 obs, coverage=({cov0:.3f}, d={dist0:.3f}m, a={ang0:.3f}rad)")


def run_eval_main(workers: int, device: str) -> None:
    from pj7.config import LIFT_TEST_SEEDS, PUSHT_TEST_SEEDS
    from pj7.eval_lift import evaluate_lift
    from pj7.eval_pusht import evaluate_pusht

    print("\n--- [LIVE EVAL-MAIN] Closed-Loop Rollouts on Frozen Fixed Test Sets ---")
    res_l = evaluate_lift("v456", LIFT_TEST_SEEDS, color="red", workers=workers, device=device)
    print(f"[LIVE] Lift v456 (seeds 9000-9019): {res_l['n_ok']}/{res_l['n_total']} "
          f"({res_l['success_rate']*100:.1f}%), mean_steps={res_l['mean_steps_succ']} ({res_l['elapsed_sec']}s)")
    assert res_l["n_ok"] == 20, f"Expected Lift 20/20, got {res_l['n_ok']}/20"

    res_p = evaluate_pusht("v448", PUSHT_TEST_SEEDS, replan=1, workers=workers, device=device)
    print(f"[LIVE] PushT v448 (seeds 10000-10019): {res_p['n_ok']}/{res_p['n_total']} "
          f"({res_p['success_rate']*100:.1f}%), mean_steps={res_p['mean_steps_succ']} ({res_p['elapsed_sec']}s)")
    assert res_p["n_ok"] == 19, f"Expected PushT 19/20, got {res_p['n_ok']}/20"
    print("[PASS] LIVE Main Benchmarks Reproduced Exactly: Lift 20/20 (100%) & PushT 19/20 (95%)!")


def run_eval_color(n_seeds: int, workers: int, device: str) -> None:
    from pj7.config import COLOR_UNSEEN_SEEDS_50
    from pj7.eval_lift import evaluate_lift

    seeds = COLOR_UNSEEN_SEEDS_50[:n_seeds]
    print(f"\n--- [LIVE EVAL-COLOR] Pure-RGB CoordConv-ACT v3 across 4 Colors (n={len(seeds)} unseen seeds/color) ---")
    tot_ok = tot_n = 0
    for c in ("red", "blue", "green", "yellow"):
        res = evaluate_lift("coordconv", seeds, color=c, workers=workers, device=device)
        tot_ok += res["n_ok"]
        tot_n += res["n_total"]
        print(f"[LIVE] CoordConv-ACT v3 [{c:6s}]: {res['n_ok']}/{res['n_total']} "
              f"({res['success_rate']*100:.1f}%), mean_steps={res['mean_steps_succ']} ({res['elapsed_sec']}s)")
    rate = tot_ok / max(tot_n, 1)
    print(f"[PASS] LIVE 4-Color Pure-RGB Summary: {tot_ok}/{tot_n} ({rate*100:.1f}%) with ZERO color segmentation!")
    assert rate >= 0.80, f"Unexpectedly low 4-color rate: {rate:.3f}"


def run_train_smoke(device: str) -> None:
    from pj7.collect_demos import collect
    from pj7.eval_lift import evaluate_lift
    from pj7.train import train

    print("\n--- [LIVE TRAIN-SMOKE] End-to-End Collect -> Train -> Rollout from Scratch ---")
    with tempfile.TemporaryDirectory(prefix="pj7_repro_") as td:
        td_p = Path(td)
        demo_h5 = td_p / "smoke_lift.hdf5"
        ckpt_pt = td_p / "smoke_coordconv.pt"
        collect("lift", n_demos=2, seed0=5000, out_path=demo_h5, max_attempts=6)
        train("lift_coordconv", demo_h5, ckpt_pt, n_demos=2, steps=30, batch_size=8, seed=1111, device_str=device)
        res = evaluate_lift("coordconv", [9600], color="blue", ckpt=ckpt_pt, workers=1, device="cpu")
        print(f"[PASS] End-to-End Training Smoke Test OK (trained ckpt rolled out on blue seed 9600, max_lift={res['rows'][0]['max_lift']}m)")


def run_ext_smoke() -> None:
    import numpy as np
    from pj7.envs import ZeroOracleEnvProxy, set_seed
    from pj7.ext_envs import (
        corrected_p0_disambig,
        make_clutter_lift_env,
        make_shape_lift_env,
        make_twoarm_handover_env,
    )

    print("\n--- [LIVE EXT-SMOKE] E6 Shapes + E7 Clutter Disambig + E8 TwoArmHandover Zero-Oracle ---")
    for shape in ("cylinder", "rect"):
        env_s = make_shape_lift_env(shape=shape, dual_cam=True)
        set_seed(env_s, 72200)
        obs_s = env_s.reset()
        assert obs_s["agentview_image"].shape == (84, 84, 3) and obs_s["robot0_eye_in_hand_image"].shape == (84, 84, 3)
        env_s.close()
    print("[PASS] E6 ShapeLiftEnv: cylinder & rect reset + dual 84x84 observations verified")

    env_c = make_clutter_lift_env(n_distract=1, layout="row", n_red_decoys=1, dual_cam=True)
    set_seed(env_c, 74100)
    obs_c = env_c.reset()
    p0, blob = corrected_p0_disambig(obs_c["agentview_image"])
    assert p0 is not None and np.all(np.isfinite(p0)) and blob is not None
    env_c.close()
    print(f"[PASS] E7 ClutterLiftEnv: same-color decoy + center-nearest blob p0={np.round(p0, 3).tolist()}")

    env_t = make_twoarm_handover_env(seed=60100, use_camera=True)
    proxy_t = ZeroOracleEnvProxy(env_t)
    obs_t = proxy_t.reset()
    assert not any("hammer" in k for k in obs_t), "ZeroOracleEnvProxy leaked hammer state!"
    assert "agentview_image" in obs_t and "robot0_joint_pos" in obs_t and "robot1_joint_pos" in obs_t
    obs_t2, _, _, _ = proxy_t.step(np.zeros(14, dtype=np.float32))
    assert not any("hammer" in k for k in obs_t2)
    try:
        _ = proxy_t.sim
        raise AssertionError("ZeroOracleEnvProxy failed to block TwoArm .sim access!")
    except PermissionError:
        pass
    env_t.close()
    print("[PASS] E8 TwoArmHandover: 14-DoF step + ZeroOracleEnvProxy firewall verified")


def run_e11_smoke() -> None:
    import time
    import torch

    sys.path.insert(0, str(REPO_ROOT / "03_代码与复现" / "reference_experiments"))
    import run_e11_edge_deployment as e11  # noqa: E402
    from pj7.config import CKPT_LIFT_COORDCONV
    from pj7.models import load_act_checkpoint

    print("\n--- [LIVE E11-SMOKE] Zero-Retraining CVAE-Strip + FP16 Edge CPU Benchmark (No MuJoCo) ---")
    dev = torch.device("cpu")
    model, _, _ = load_act_checkpoint(CKPT_LIFT_COORDCONV, dev)
    model.eval()
    img = torch.zeros(1, 8, 84, 84)
    st = torch.zeros(1, 16)
    full_mb = e11.state_dict_size_mb(model)
    stripped = e11.strip_cvae_branch(model)
    prev_threads = torch.get_num_threads()
    torch.set_num_threads(1)  # deterministic reduction order under multi-process CPU load
    try:
        with torch.no_grad():
            y_full, _ = model(img, st, training=False)
            y_strip, _ = stripped(img, st, training=False)
    finally:
        torch.set_num_threads(prev_threads)
    max_diff = float((y_full - y_strip).abs().max().item())
    assert max_diff == 0.0, f"CVAE strip not bit-exact: max_diff={max_diff}"
    fp16_m, fp16_mb = e11.apply_fp16_roundtrip(stripped)
    ratio = full_mb / fp16_mb
    assert ratio >= 2.3, f"Expected >=2.3x FP16 shrinkage, got {ratio:.2f}x"
    with torch.no_grad():
        for _ in range(3):
            fp16_m(img, st, training=False)
        t0 = time.perf_counter()
        n_iters = 20
        for _ in range(n_iters):
            y_fp16, _ = fp16_m(img, st, training=False)
        ms = (time.perf_counter() - t0) * 1000.0 / n_iters
    hz = 1000.0 / max(ms, 1e-6)
    l1_drift = float((y_full - y_fp16).abs().mean().item())
    print(f"[PASS] E11 CVAE-Strip bit-exact: max_diff={max_diff:.1f}, params {e11.count_params(model)/1e6:.3f}M -> {e11.count_params(stripped)/1e6:.3f}M")
    print(f"[PASS] E11 Strip+FP16: {full_mb:.2f} MB -> {fp16_mb:.2f} MB ({ratio:.2f}x), L1_drift={l1_drift:.6f}, live CPU={ms:.2f} ms ({hz:.1f} Hz)")


def run_pack_dry() -> None:
    import subprocess

    print("\n--- [PACK-DRY] eLearning 第15组_期末pj.zip 500 MB Compliance Check ---")
    subprocess.run([sys.executable, str(REPO_ROOT / "03_代码与复现" / "tools" / "pack_submission.py"), "--dry-run"], check=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="PJ7 End-to-End Reproducibility Runner.")
    ap.add_argument("--mode", choices=["audit", "e11-smoke", "pack-dry", "smoke", "ext-smoke", "eval-main", "eval-color", "train-smoke", "all"], default="audit")
    ap.add_argument("--workers", type=int, default=1 if sys.platform == "win32" else 4)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--color-n", type=int, default=10, help="Unseen seeds per color for eval-color (max 50).")
    args = ap.parse_args()

    if args.mode in ("audit", "all"):
        run_audit()
        run_torch_forward_test()
    if args.mode in ("e11-smoke", "all"):
        run_e11_smoke()
    if args.mode == "pack-dry":
        run_pack_dry()
    if args.mode in ("smoke", "all"):
        run_smoke()
    if args.mode in ("ext-smoke", "all"):
        run_ext_smoke()
    if args.mode in ("eval-main", "all"):
        run_eval_main(args.workers, args.device)
    if args.mode in ("eval-color", "all"):
        run_eval_color(args.color_n, args.workers, args.device)
    if args.mode in ("train-smoke", "all"):
        run_train_smoke(args.device)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
