#!/usr/bin/env python3
"""E3+ & E5c+: PushT SOTA Zero-Reset (240 Demos) & Full-Strength Diffusion/Flow Showdown.

Addresses two top-priority gaps cleanly on the unified robosuite `PushTSingleEnv`:
  1) E3+ PushT Zero-Reset (`CoordConv-Temporal-ACT-v2`): scales success-terminated
     demos from 120 -> 240, adds explicit 8ch CoordConv `[av_{t-1}, av_t, xx, yy]`
     + EMA (0.996, 48K steps) + `R=1 + TE(12)` + frozen `VisPushTNet`, benchmarked
     strictly in zero-reset mode on official fixed TEST (`10000-10019`, n=20) and
     full unseen TEST (`71300-71499`, n=200) against E3 `v448` (`176 -> 178/200`).
  2) E5c+ Full-Strength Generative Baselines: trains Diffusion Policy (DDIM-16) and
     Flow Matching (OT-CFM-8) on the EXACT SAME 240 demos for 48K steps (2x longer
     than E5c), evaluating BOTH `exec=4` (direct E5c apples-to-apples) AND full
     closed-loop receding-horizon `R=1 + TE(6) + VisPushTNet` on `71300-71399` (n=100).
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import multiprocessing as mp
import os
import sys
import time
from collections import deque
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

if os.name != "nt":
    os.environ.setdefault("MUJOCO_GL", "egl")
    os.environ.setdefault("MUJOCO_EGL_DEVICE_ID", "1")
for _env_k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[_env_k] = "1"

REF_DIR = Path(__file__).resolve().parent
CODE_DIR = REF_DIR.parent
REPO_ROOT = CODE_DIR.parent
for _p in (str(CODE_DIR), str(REF_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import run_pusht_arch_compare as rpac  # noqa: E402
from pj7.config import (  # noqa: E402
    ACT_DIM,
    CHUNK_LEN,
    CKPT_PUSHT_VIS_BRAKE,
    EVIDENCE_DIR,
    MAX_STEPS,
    PUSHT_HOLD_STEPS,
    PUSHT_TEST_SEEDS,
    STATE_DIM_PROPRIO as STATE_DIM,
)
from pj7.envs import get_proprio_state, make_pusht_env, pusht_metrics, set_seed  # noqa: E402
from pj7.models import ACT, load_vis_pusht_net  # noqa: E402
from pj7.vision import dual_cam_coord_8ch  # noqa: E402

SEEDS_REF20 = list(PUSHT_TEST_SEEDS)
SEEDS_100 = list(range(71300, 71400))
SEEDS_200 = list(range(71300, 71500))

_COORD2_NP = rpac._COORD2_NP
_PW: dict = {}


def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float, float]:
    if n <= 0:
        return 0.0, 0.0, 0.0
    p = k / n
    den = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / den
    half = z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n) / den
    return round(p, 4), round(max(0.0, center - half), 4), round(min(1.0, center + half), 4)


def mcnemar_exact_p(a_ok: list[bool], b_ok: list[bool]) -> float:
    n10 = sum(1 for a, b in zip(a_ok, b_ok) if a and not b)
    n01 = sum(1 for a, b in zip(a_ok, b_ok) if (not a) and b)
    n = n10 + n01
    if n == 0:
        return 1.0
    m = min(n10, n01)
    comb = 1
    s = 1
    for i in range(1, m + 1):
        comb = comb * (n - i + 1) // i
        s += comb
    return float(min(1.0, 2.0 * s * (0.5 ** n)))


def _update_ema(ema_m, m, decay: float = 0.996):
    with torch.no_grad():
        for ep, p in zip(ema_m.parameters(), m.parameters()):
            ep.data.mul_(decay).add_(p.data, alpha=1.0 - decay)
        for eb, b in zip(ema_m.buffers(), m.buffers()):
            eb.data.copy_(b.data)


def _profile_latency(fn, dev: torch.device, exec_steps: int) -> dict:
    with torch.no_grad():
        for _ in range(15):
            fn()
        if dev.type == "cuda":
            torch.cuda.synchronize()
        ts = []
        for _ in range(60):
            ta = time.perf_counter()
            fn()
            if dev.type == "cuda":
                torch.cuda.synchronize()
            ts.append((time.perf_counter() - ta) * 1000.0)
    call_ms = float(np.mean(ts))
    step_ms = call_ms / exec_steps
    return {
        "call_latency_ms": round(call_ms, 3),
        "amortized_step_ms": round(step_ms, 3),
        "control_hz": round(1000.0 / max(step_ms, 1e-6), 1),
    }


class _FlatPushTReplay:
    """Zero-loop vectorized GPU replay buffer for (H=2 RGB, proprio, 32-step chunk, mask)."""

    def __init__(self, eps: list[dict], st_mean: np.ndarray, st_std: np.ndarray,
                 ac_shift: np.ndarray, ac_scale: np.ndarray, dev: torch.device):
        avp_l, avc_l, st_l, ac_l, mk_l = [], [], [], [], []
        for e in eps:
            av = e["av"]  # (T, 3, 84, 84) uint8
            st = (e["states"] - st_mean) / st_std
            ac = (e["acts"] - ac_shift) / ac_scale
            T = len(ac)
            for t in range(T):
                t_p = 0 if t == 0 else t - 1
                avp_l.append(av[t_p])
                avc_l.append(av[t])
                st_l.append(st[t])
                end = min(t + CHUNK_LEN, T)
                L = end - t
                seg = ac[t:end]
                mk = np.zeros(CHUNK_LEN, dtype=np.float32)
                mk[:L] = 1.0
                if L < CHUNK_LEN:
                    pad = np.repeat(seg[-1:], CHUNK_LEN - L, axis=0)
                    seg = np.concatenate([seg, pad], axis=0)
                ac_l.append(seg)
                mk_l.append(mk)
        self.n = len(st_l)
        self.avp = torch.from_numpy(np.asarray(avp_l, dtype=np.uint8)).to(dev)
        self.avc = torch.from_numpy(np.asarray(avc_l, dtype=np.uint8)).to(dev)
        self.st = torch.from_numpy(np.asarray(st_l, dtype=np.float32)).to(dev)
        self.ac = torch.from_numpy(np.asarray(ac_l, dtype=np.float32)).to(dev)
        self.mk = torch.from_numpy(np.asarray(mk_l, dtype=np.float32)).to(dev)
        self.coord2 = torch.from_numpy(_COORD2_NP).to(dev)
        self.dev = dev

    @torch.no_grad()
    def sample_batch(self, batch: int = 64, augment: bool = True):
        idx = torch.randint(0, self.n, (batch,), device=self.dev)
        im6 = torch.cat([self.avp[idx], self.avc[idx]], dim=1).float() / 255.0
        if augment:
            gain = 0.94 + 0.12 * torch.rand(batch, 1, 1, 1, device=self.dev)
            bias = -0.02 + 0.04 * torch.rand(batch, 1, 1, 1, device=self.dev)
            im6 = torch.clamp(im6 * gain + bias, 0.0, 1.0)
        x8 = torch.cat([im6, self.coord2.unsqueeze(0).expand(batch, -1, -1, -1)], dim=1)
        return x8, self.st[idx], self.ac[idx], self.mk[idx]


def _train_act_8ch_240(eps: list[dict], ckpt_path: Path, steps: int, dev: torch.device, seed: int = 1111) -> dict:
    if ckpt_path.is_file():
        ck = torch.load(ckpt_path, map_location="cpu", weights_only=False)
        print(f"[ACT-v2] loaded existing {ckpt_path}", flush=True)
        return ck["eval_eff"]

    st_all = np.concatenate([e["states"] for e in eps], axis=0)
    ac_all = np.concatenate([e["acts"] for e in eps], axis=0)
    norm = {
        "state_mean": st_all.mean(axis=0).astype(np.float32),
        "state_std": np.maximum(st_all.std(axis=0), 1e-3).astype(np.float32),
        "act_mean": ac_all.mean(axis=0).astype(np.float32),
        "act_std": np.maximum(ac_all.std(axis=0), 1e-3).astype(np.float32),
    }

    replay = _FlatPushTReplay(eps, norm["state_mean"], norm["state_std"], norm["act_mean"], norm["act_std"], dev)
    torch.manual_seed(seed)
    np.random.seed(seed)
    model = ACT(STATE_DIM, ACT_DIM, chunk_len=CHUNK_LEN, img_channels=8).to(dev)
    ema = copy.deepcopy(model).eval()
    opt = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=steps, eta_min=1e-5)

    use_bf16 = dev.type == "cuda"
    t0 = time.time()
    model.train()
    for step in range(1, steps + 1):
        x8, st_b, ac_b, mk = replay.sample_batch(64, augment=False)
        mk_b = mk.unsqueeze(-1)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=use_bf16):
            pred, aux = model(x8, st_b, actions=ac_b, kl_weight=1e-2, training=True)
            l1 = (F.l1_loss(pred, ac_b, reduction="none") * mk_b).sum() / (mk_b.sum() * ACT_DIM)
            loss = l1 + aux["kl_loss"]
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        if step == 400:
            ema.load_state_dict(model.state_dict())
        elif step > 400:
            _update_ema(ema, model, 0.996)
        if step % 8000 == 0 or step == 1:
            print(f"[ACT-v2 240] step {step:5d}/{steps} loss={float(loss.detach()):.4f} t={time.time()-t0:.0f}s", flush=True)

    ema.eval()
    im_d = torch.rand(1, 8, 84, 84, device=dev)
    st_d = torch.zeros(1, STATE_DIM, device=dev)
    eff = _profile_latency(lambda: ema(im_d, st_d, training=False), dev, exec_steps=1)
    eff["n_params"] = int(sum(p.numel() for p in ema.parameters()))
    eff["params_m"] = round(eff["n_params"] / 1e6, 3)

    torch.save({
        "model": {k: v.cpu() for k, v in ema.state_dict().items()},
        "norm": {k: v.tolist() for k, v in norm.items()},
        "config": {"state_dim": STATE_DIM, "act_dim": ACT_DIM, "chunk_len": CHUNK_LEN, "img_channels": 8},
        "eval_eff": eff,
    }, ckpt_path)
    return eff


def _train_gen_240(arch: str, eps: list[dict], ckpt_path: Path, steps: int, dev: torch.device, seed: int = 1111) -> dict:
    if ckpt_path.is_file():
        ck = torch.load(ckpt_path, map_location="cpu", weights_only=False)
        print(f"[{arch}] loaded existing {ckpt_path}", flush=True)
        return ck["eval_eff"]

    norm = rpac.compute_norm(eps)
    dataset = _FlatPushTReplay(eps, norm["state_mean"], norm["state_std"], norm["act_center"], norm["act_scale"], dev)
    torch.manual_seed(seed)
    np.random.seed(seed)
    model = (rpac.PushTDiffusionPolicy() if arch == "diffusion_unet" else rpac.PushTFlowMatchingPolicy()).to(dev)
    ema = copy.deepcopy(model).eval()
    opt = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=steps, eta_min=1e-5)

    t0 = time.time()
    model.train()
    for step in range(1, steps + 1):
        im8, st, act, mask = dataset.sample_batch(64)
        loss = model.loss(im8, st, act, mask)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        if step == 400:
            ema.load_state_dict(model.state_dict())
        elif step > 400:
            _update_ema(ema, model, 0.996)
        if step % 8000 == 0 or step == 1:
            print(f"[{arch} 240] step {step:5d}/{steps} loss={float(loss.detach()):.4f} t={time.time()-t0:.0f}s", flush=True)

    ema.eval()
    im_d = torch.rand(1, 8, 84, 84, device=dev)
    st_d = torch.zeros(1, STATE_DIM, device=dev)
    g_d = torch.Generator(device=dev).manual_seed(1111)
    n_inner = 16 if arch == "diffusion_unet" else 8
    fn = (lambda: ema.sample(im_d, st_d, ddim_steps=n_inner, gen=g_d)) if arch == "diffusion_unet" else (lambda: ema.sample(im_d, st_d, ode_steps=n_inner, gen=g_d))
    eff_e4 = _profile_latency(fn, dev, exec_steps=4)
    eff_r1 = _profile_latency(fn, dev, exec_steps=1)
    eff = {
        "n_params": int(sum(p.numel() for p in ema.parameters())),
        "params_m": round(sum(p.numel() for p in ema.parameters()) / 1e6, 3),
        "exec4": eff_e4,
        "r1": eff_r1,
    }
    torch.save({
        "model": {k: v.cpu() for k, v in ema.state_dict().items()},
        "norm": {k: v.tolist() for k, v in norm.items()},
        "arch": arch,
        "eval_eff": eff,
    }, ckpt_path)
    return eff


# ---------------- Strict Zero-Reset Parallel Evaluation ----------------
def _init_eval(arch: str, ckpt_path: str, vis_ckpt: str, use_vb: bool, exec_mode: str, device_str: str):
    for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[_k] = "1"
    torch.set_num_threads(1)
    dev = torch.device(device_str if (device_str.startswith("cuda") and torch.cuda.is_available()) else "cpu")
    ck = torch.load(ckpt_path, map_location=dev, weights_only=False)
    norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}
    if arch == "act_coord8":
        model = ACT(STATE_DIM, ACT_DIM, chunk_len=CHUNK_LEN, img_channels=8).to(dev)
    elif arch == "diffusion_unet":
        model = rpac.PushTDiffusionPolicy().to(dev)
    elif arch == "flow_matching":
        model = rpac.PushTFlowMatchingPolicy().to(dev)
    else:
        raise ValueError(arch)
    model.load_state_dict(ck["model"])
    model.eval()

    vnet, vst_mean, vst_std = (None, None, None)
    if use_vb:
        vnet, vst_mean, vst_std = load_vis_pusht_net(vis_ckpt, dev)

    _PW.update(
        arch=arch, model=model, norm=norm, device=dev, env=make_pusht_env(dual_cam=True),
        use_vb=use_vb, vnet=vnet, vst_mean=vst_mean, vst_std=vst_std, exec_mode=exec_mode,
    )


def _vis_estimate(obs: dict, st: np.ndarray):
    dev = _PW["device"]
    im8 = torch.from_numpy(dual_cam_coord_8ch(obs)).unsqueeze(0).to(dev)
    sn = torch.from_numpy((st - _PW["vst_mean"]) / _PW["vst_std"]).unsqueeze(0).to(dev)
    with torch.no_grad():
        p = _PW["vnet"](im8, sn)[0].cpu().numpy()
    dx, dy, sy, cy, pcov = float(p[0]), float(p[1]), float(p[2]), float(p[3]), float(p[4])
    pdist = math.hypot(dx, dy)
    pang = abs(math.atan2(sy, cy))
    cov_geom = max(0.0, 1.0 - pdist / 0.12) * max(0.0, 1.0 - pang / 1.57)
    return pdist, pang, 0.5 * pcov + 0.5 * cov_geom


def _eval_one(seed: int) -> dict:
    arch, model, norm, dev = _PW["arch"], _PW["model"], _PW["norm"], _PW["device"]
    env, use_vb, exec_mode = _PW["env"], _PW["use_vb"], _PW["exec_mode"]

    set_seed(env, seed)
    obs = env.reset()
    buf = deque(maxlen=2)
    te_buf = deque(maxlen=12 if arch == "act_coord8" else 6)
    exec_chunk = None
    exec_ptr = 0
    gen = torch.Generator(device=dev).manual_seed(int(seed) + 777)

    hold = 0
    max_cov = 0.0
    final_cov = 0.0
    success = False
    steps = 0
    consec_brake = 0
    brake_cooldown = 0
    braked_steps = 0

    for t in range(MAX_STEPS):
        st = get_proprio_state(obs)
        av_t = np.asarray(obs["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
        buf.append(av_t)
        frames = list(buf)
        while len(frames) < 2:
            frames.insert(0, frames[0])
        im8 = np.ascontiguousarray(np.concatenate([frames[0], frames[1], _COORD2_NP], axis=0))
        sn = (st - norm["state_mean"]) / norm["state_std"]

        if brake_cooldown > 0:
            brake_cooldown -= 1

        use_brake = False
        if use_vb and brake_cooldown == 0:
            pdist, pang, pcov = _vis_estimate(obs, st)
            use_brake = (pcov >= 0.882 and pdist <= 0.0195 and pang <= 0.195)

        if use_brake:
            a = np.array([0.0, 0.0, 0.55, 0.0, 0.0, 0.0, 1.0], dtype=np.float32)
            braked_steps += 1
            consec_brake += 1
            if consec_brake >= 11:
                consec_brake = 0
                brake_cooldown = 25
            if exec_mode == "exec4":
                exec_chunk = None
        else:
            consec_brake = 0
            if exec_mode == "exec4":
                if exec_chunk is None or exec_ptr >= 4:
                    with torch.no_grad():
                        im_t = torch.from_numpy(im8).float().unsqueeze(0).to(dev)
                        st_t = torch.from_numpy(sn).float().unsqueeze(0).to(dev)
                        if arch == "diffusion_unet":
                            ch_s = model.sample(im_t, st_t, ddim_steps=16, gen=gen)[0].cpu().numpy()
                        else:
                            ch_s = model.sample(im_t, st_t, ode_steps=8, gen=gen)[0].cpu().numpy()
                    exec_chunk = ch_s * norm["act_scale"] + norm["act_center"]
                    exec_ptr = 0
                a = exec_chunk[exec_ptr].copy()
                exec_ptr += 1
            elif exec_mode == "r1_direct":
                with torch.no_grad():
                    im_t = torch.from_numpy(im8).float().unsqueeze(0).to(dev)
                    st_t = torch.from_numpy(sn).float().unsqueeze(0).to(dev)
                    pr, _ = model(im_t, st_t, training=False)
                a = pr[0, 0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
            else:
                with torch.no_grad():
                    im_t = torch.from_numpy(im8).float().unsqueeze(0).to(dev)
                    st_t = torch.from_numpy(sn).float().unsqueeze(0).to(dev)
                    if arch == "act_coord8":
                        pr, _ = model(im_t, st_t, training=False)
                        ch = pr[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
                    elif arch == "diffusion_unet":
                        ch = model.sample(im_t, st_t, ddim_steps=16, gen=gen)[0].cpu().numpy() * norm["act_scale"] + norm["act_center"]
                    else:
                        ch = model.sample(im_t, st_t, ode_steps=8, gen=gen)[0].cpu().numpy() * norm["act_scale"] + norm["act_center"]
                te_buf.append((t, ch))
                acts_k = [c[t - st_t0] for st_t0, c in te_buf if 0 <= t - st_t0 < CHUNK_LEN]
                ws_k = [math.exp(-0.025 * (t - st_t0)) for st_t0, c in te_buf if 0 <= t - st_t0 < CHUNK_LEN]
                ws = np.asarray(ws_k, dtype=np.float32)
                ws /= ws.sum()
                a = (np.stack(acts_k, axis=0) * ws[:, None]).sum(axis=0)

        a = np.clip(a, -1.0, 1.0).astype(np.float32)
        obs, _, _, _ = env.step(a)
        steps = t + 1
        done_10, hold, cov, dist, ang = pusht_metrics(env, hold)
        max_cov = max(max_cov, cov)
        final_cov = cov
        if done_10:
            success = True
            break

    return {
        "seed": int(seed),
        "success": bool(success),
        "steps": int(steps),
        "max_cov": round(float(max_cov), 4),
        "final_cov": round(float(final_cov), 4),
        "braked_steps": int(braked_steps),
    }


def _run_eval_group(arch: str, ckpt_path: Path, vis_ckpt: Path, use_vb: bool, exec_mode: str,
                    seeds: list[int], workers: int, device_str: str) -> tuple[dict, list[dict]]:
    t0 = time.time()
    ctx = mp.get_context("spawn")
    with ctx.Pool(workers, initializer=_init_eval, initargs=(arch, str(ckpt_path), str(vis_ckpt), use_vb, exec_mode, device_str)) as pool:
        rows = sorted(pool.map(_eval_one, seeds), key=lambda r: r["seed"])
    n_ok = sum(1 for r in rows if r["success"])
    n = len(rows)
    rate, lo, hi = wilson_ci(n_ok, n)
    s_steps = [r["steps"] for r in rows if r["success"]]
    fails = [r for r in rows if not r["success"]]
    summ = {
        "n_ok": n_ok,
        "n": n,
        "rate": rate,
        "ci_lo": lo,
        "ci_hi": hi,
        "mean_steps_succ": round(float(np.mean(s_steps)), 2) if s_steps else None,
        "mean_max_cov": round(float(np.mean([r["max_cov"] for r in rows])), 4),
        "fail_overshoot": sum(1 for r in fails if r["max_cov"] >= 0.85),
        "fail_near": sum(1 for r in fails if 0.70 <= r["max_cov"] < 0.85),
        "fail_far": sum(1 for r in fails if r["max_cov"] < 0.70),
        "elapsed_sec": round(time.time() - t0, 2),
    }
    return summ, rows


def main() -> int:
    ap = argparse.ArgumentParser(description="E3+ PushT SOTA Zero-Reset & E5c+ Full-Strength Diffusion/Flow.")
    ap.add_argument("--demo-path", type=str, default="")
    ap.add_argument("--steps", type=int, default=48000)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--act-workers", type=int, default=12)
    ap.add_argument("--gen-workers", type=int, default=6)
    ap.add_argument("--workdir", type=str, default="")
    ap.add_argument("--reuse-gen-from", type=str, default="")
    ap.add_argument("--out", type=str, default=str(EVIDENCE_DIR / "ext_e3_plus_pusht_sota.json"))
    args = ap.parse_args()

    data_root = Path(os.environ.get("PJ7_DATA_ROOT", str(REPO_ROOT)))
    demo_path = Path(args.demo_path) if args.demo_path else (data_root / "results" / "v441" / "pusht_demos_term240.hdf5")
    assert demo_path.is_file(), f"Missing 240-demo PushT HDF5: {demo_path}"

    workdir = Path(args.workdir) if args.workdir else (data_root / "results" / "redo_v82")
    workdir.mkdir(parents=True, exist_ok=True)
    dev = torch.device(args.device if (args.device.startswith("cuda") and torch.cuda.is_available()) else "cpu")
    vis_ckpt = Path(CKPT_PUSHT_VIS_BRAKE)
    if not vis_ckpt.is_file():
        alt = CODE_DIR / "checkpoints" / "pusht_vis_brake_net.pt"
        if alt.is_file():
            vis_ckpt = alt
    assert vis_ckpt.is_file(), f"Missing {vis_ckpt}"

    t0 = time.time()
    eps = rpac.load_pusht_h2_demos(str(demo_path), n_demos=240)
    print(f"[LOAD] {len(eps)} PushT H=2 demos from {demo_path}", flush=True)

    act_ckpt = workdir / f"pusht_coord_act_v2_240_kl01_s1111_{args.steps}.pt"
    flow_ckpt = workdir / f"pusht_flow_240_s1111_{args.steps}.pt"
    diff_ckpt = workdir / f"pusht_diff_240_s1111_{args.steps}.pt"

    act_eff = _train_act_8ch_240(eps, act_ckpt, args.steps, dev, seed=1111)
    flow_eff = _train_gen_240("flow_matching", eps, flow_ckpt, args.steps, dev, seed=1111)
    diff_eff = _train_gen_240("diffusion_unet", eps, diff_ckpt, args.steps, dev, seed=1111)
    if dev.type == "cuda":
        torch.cuda.empty_cache()

    eval_dev = "cuda" if dev.type == "cuda" else "cpu"

    # 1. E3+ ACT-v2 evaluation (Fixed 20 + Unseen 200, pure R=1 matching v448)
    act_f20_base, _ = _run_eval_group("act_coord8", act_ckpt, vis_ckpt, False, "r1_direct", SEEDS_REF20, args.act_workers, eval_dev)
    act_f20_vb, _ = _run_eval_group("act_coord8", act_ckpt, vis_ckpt, True, "r1_direct", SEEDS_REF20, args.act_workers, eval_dev)
    act_200_base, rows_act_base = _run_eval_group("act_coord8", act_ckpt, vis_ckpt, False, "r1_direct", SEEDS_200, args.act_workers, eval_dev)
    act_200_vb, rows_act_vb = _run_eval_group("act_coord8", act_ckpt, vis_ckpt, True, "r1_direct", SEEDS_200, args.act_workers, eval_dev)

    # Exact paired McNemar vs E3 v448 200-seed baseline
    e3_json = EVIDENCE_DIR / "ext_pusht_zero_reset_vis_recovery_200.json"
    oa_json = EVIDENCE_DIR / "ext_pusht_online_adaptive_200.json"
    if e3_json.is_file():
        d3 = json.loads(e3_json.read_text(encoding="utf-8"))
        vb_rows = d3.get("rows_71300_71499", {}).get("v448_vis_brake", [])
        if len(vb_rows) == len(rows_act_vb):
            v3_ok = [bool(r["success"]) for r in sorted(vb_rows, key=lambda x: x["seed"])]
            act_200_vb["p_vs_v448_vb"] = round(mcnemar_exact_p([r["success"] for r in rows_act_vb], v3_ok), 6)
    if oa_json.is_file():
        doa = json.loads(oa_json.read_text(encoding="utf-8"))
        b_rows = doa.get("full_results", {}).get("static_R1", {}).get("rows", [])
        if len(b_rows) == len(rows_act_base):
            b3_ok = [bool(r["success"]) for r in sorted(b_rows, key=lambda x: x["seed"])]
            act_200_base["p_vs_v448_base"] = round(mcnemar_exact_p([r["success"] for r in rows_act_base], b3_ok), 6)

    print(f"[E3+ ACT-v2] fixed20: base={act_f20_base['n_ok']}/20, vb={act_f20_vb['n_ok']}/20 | "
          f"unseen200: base={act_200_base['n_ok']}/200 ({act_200_base['rate']*100:.1f}%), vb={act_200_vb['n_ok']}/200 ({act_200_vb['rate']*100:.1f}%)", flush=True)

    # 2. E5c+ Full-Strength Flow Matching & Diffusion Policy on SEEDS_100 (71300-71399)
    act_100_vb_rows = rows_act_vb[:100]
    act_100_vb = {
        "n_ok": sum(1 for r in act_100_vb_rows if r["success"]),
        "n": 100,
        "rate": round(sum(1 for r in act_100_vb_rows if r["success"]) / 100.0, 4),
    }

    reuse_p = Path(args.reuse_gen_from) if args.reuse_gen_from else None
    if reuse_p and reuse_p.is_file():
        old_g = json.loads(reuse_p.read_text(encoding="utf-8")).get("e5c_plus_full_strength_100", {})
    else:
        old_g = {}

    if "flow_r1_te_visbrake" in old_g and "diff_r1_te_visbrake" in old_g:
        flow_e4 = old_g["flow_exec4"]
        flow_r1_vb = old_g["flow_r1_te_visbrake"]
        diff_e4 = old_g["diff_exec4"]
        diff_r1_vb = old_g["diff_r1_te_visbrake"]
        for d in (flow_e4, flow_r1_vb, diff_e4, diff_r1_vb):
            d.pop("p_vs_act_100", None)
        print(f"[E5c+ 100 REUSED] Flow exec4={flow_e4['n_ok']}/100, R1+VB={flow_r1_vb['n_ok']}/100 | "
              f"Diff exec4={diff_e4['n_ok']}/100, R1+VB={diff_r1_vb['n_ok']}/100", flush=True)
    else:
        flow_e4, rows_flow_e4 = _run_eval_group("flow_matching", flow_ckpt, vis_ckpt, False, "exec4", SEEDS_100, args.gen_workers, eval_dev)
        flow_r1_vb, rows_flow_r1 = _run_eval_group("flow_matching", flow_ckpt, vis_ckpt, True, "r1_te", SEEDS_100, args.gen_workers, eval_dev)
        diff_e4, rows_diff_e4 = _run_eval_group("diffusion_unet", diff_ckpt, vis_ckpt, False, "exec4", SEEDS_100, args.gen_workers, eval_dev)
        diff_r1_vb, rows_diff_r1 = _run_eval_group("diffusion_unet", diff_ckpt, vis_ckpt, True, "r1_te", SEEDS_100, args.gen_workers, eval_dev)

        a100_ok = [r["success"] for r in act_100_vb_rows]
        flow_e4["p_vs_act_100"] = round(mcnemar_exact_p(a100_ok, [r["success"] for r in rows_flow_e4]), 6)
        flow_r1_vb["p_vs_act_100"] = round(mcnemar_exact_p(a100_ok, [r["success"] for r in rows_flow_r1]), 6)
        diff_e4["p_vs_act_100"] = round(mcnemar_exact_p(a100_ok, [r["success"] for r in rows_diff_e4]), 6)
        diff_r1_vb["p_vs_act_100"] = round(mcnemar_exact_p(a100_ok, [r["success"] for r in rows_diff_r1]), 6)
        flow_r1_vb["p_vs_diff_r1"] = round(mcnemar_exact_p([r["success"] for r in rows_flow_r1], [r["success"] for r in rows_diff_r1]), 6)

        print(f"[E5c+ 100] Flow exec4={flow_e4['n_ok']}/100, R1+VB={flow_r1_vb['n_ok']}/100 | "
              f"Diff exec4={diff_e4['n_ok']}/100, R1+VB={diff_r1_vb['n_ok']}/100 | ACT-v2 R1+VB={act_100_vb['n_ok']}/100", flush=True)

    payload = {
        "protocol": {
            "env": "robosuite PushTSingleEnv (100% Zero-Reset, Zero-Oracle)",
            "demos": f"{demo_path.name} (n=240 success-terminated)",
            "train_steps": args.steps,
            "ema": 0.996,
            "elapsed_sec": round(time.time() - t0, 2),
        },
        "e3_plus_act_v2": {
            "efficiency": act_eff,
            "fixed_20_base": act_f20_base,
            "fixed_20_visbrake": act_f20_vb,
            "unseen_200_base": act_200_base,
            "unseen_200_visbrake": act_200_vb,
            "unseen_100_visbrake": act_100_vb,
        },
        "e5c_plus_full_strength_100": {
            "efficiency": {"act_v2": act_eff, "flow_matching": flow_eff, "diffusion_unet": diff_eff},
            "flow_exec4": flow_e4,
            "flow_r1_te_visbrake": flow_r1_vb,
            "diff_exec4": diff_e4,
            "diff_r1_te_visbrake": diff_r1_vb,
        },
        "rows_200_act_base": rows_act_base,
        "rows_200_act_visbrake": rows_act_vb,
    }
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[SAVED] {out_p} in {payload['protocol']['elapsed_sec']}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
