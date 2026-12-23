#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Round 81C: PushT True Single-Episode Zero-Reset Cross-Paradigm Showdown.

Trains & evaluates external generative visuomotor paradigms on the EXACT same 120 success-terminated
PushT demos (results/v439/pusht_demos_term120.hdf5, H=2 agentview RGB history = 6ch + 16D proprio):
  1) Diffusion Policy (1D-UNet + FiLM + DDIM-10, 24K steps, EMA=0.996, exec_steps=4)
  2) Flow Matching Policy (1D-UNet + FiLM + OT-CFM 6-step Midpoint ODE, 24K steps, EMA=0.996, exec_steps=4)
Evaluated strictly in single-episode ZERO-RESET mode (0 env.reset(), 0 oracle env.coverage() access):
  - Standalone rollout on unseen 71300-71399 (n=100) + fixed reference 10000-10019 (n=20)
  - Paired with zero-oracle visual pulse-brake VisPushTNet (from Round 80A vis_pusht_net.pt)
  - Directly aligned with Round 80A v448 Temporal-ACT results on the exact same 71300-71399 seeds.
"""
import argparse
import copy
import json
import math
import os
import sys
import time
from collections import deque
from multiprocessing import Pool

import h5py
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

if os.name != "nt":
    os.environ.setdefault("MUJOCO_GL", "egl")

ROOT = os.environ.get("PJ7_DATA_ROOT", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _compat  # noqa: F401
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "single_env_rebuild"))
sys.path.insert(0, os.path.join(ROOT, "scripts_v4xx"))

from common import ACT_DIM, CHUNK_LEN, MAX_STEPS, STATE_DIM  # noqa: E402
from common_single import CONTROL_FREQ, HORIZON, PUSHT_HOLD_STEPS, ROBOT, get_state, set_seed  # noqa: E402
from pusht_single_env import PushTSingleEnv  # noqa: E402
from run_lift_arch_benchmark import ConditionalUNet1D, CoordVisualObsEncoder, _cosine_beta_schedule, update_ema  # noqa: E402
from run_pusht_vis_recovery import VisPushTNet, make_coord_8ch  # noqa: E402

DEMO_PATH = os.path.join(ROOT, "results", "v439", "pusht_demos_term120.hdf5")
VIS_CKPT = os.path.join(os.path.dirname(__file__), "..", "checkpoints", "pusht_vis_brake_net.pt")
R77_JSON = os.path.join(ROOT, "results", "redo_v77", "ext_pusht_online_adaptive_200.json")
R80_JSON = os.path.join(ROOT, "results", "redo_v80", "ext_pusht_zero_reset_vis_recovery_200.json")
V448_CKPT = os.path.join(os.path.dirname(__file__), "..", "checkpoints", "pusht_v448_temporal_h2_48k.pt")
OUT_DIR = os.path.join(ROOT, "results", "redo_v81")
SEEDS_100 = list(range(71300, 71400))
SEEDS_REF20 = list(range(10000, 10020))

_LIN = np.linspace(-1.0, 1.0, 84, dtype=np.float32)
_YY, _XX = np.meshgrid(_LIN, _LIN, indexing="ij")
_COORD2_NP = np.stack([_XX, _YY], axis=0)


def make_pusht_env(egl_gpu=1):
    return PushTSingleEnv(
        robots=[ROBOT], gripper_types="default", controller_configs=None,
        has_renderer=False, has_offscreen_renderer=True, use_camera_obs=True,
        use_object_obs=True, camera_names=["agentview", "robot0_eye_in_hand"],
        camera_heights=84, camera_widths=84, render_gpu_device_id=int(egl_gpu),
        control_freq=CONTROL_FREQ, horizon=HORIZON, ignore_done=True, reward_shaping=False,
    )


def load_pusht_h2_demos(path, n_demos=120):
    eps = []
    with h5py.File(path, "r") as f:
        keys = sorted(f["data"].keys())[:n_demos]
        for k in keys:
            g = f["data"][k]
            av = g["obs/agentview_image"][:].transpose(0, 3, 1, 2)  # (T, 3, 84, 84) uint8
            eps.append({
                "av": av,
                "states": np.asarray(g["obs/state"][:], dtype=np.float32),
                "acts": np.asarray(g["actions"][:], dtype=np.float32),
            })
    return eps


def compute_norm(eps):
    st = np.concatenate([e["states"] for e in eps], axis=0)
    ac = np.concatenate([e["acts"] for e in eps], axis=0)
    ac_min = ac.min(axis=0).astype(np.float32)
    ac_max = ac.max(axis=0).astype(np.float32)
    return {
        "state_mean": st.mean(axis=0).astype(np.float32),
        "state_std": np.maximum(st.std(axis=0), 1e-3).astype(np.float32),
        "act_center": (0.5 * (ac_max + ac_min)).astype(np.float32),
        "act_scale": np.maximum(0.5 * (ac_max - ac_min) + 1e-2, 1e-2).astype(np.float32),
    }


class PushTGPUReplay:
    def __init__(self, eps, norm, device):
        self.device = device
        self.n_eps = len(eps)
        self.lengths = [len(e["acts"]) for e in eps]
        self.avs = [torch.from_numpy(e["av"]).to(device) for e in eps]
        self.states = [
            torch.from_numpy((e["states"] - norm["state_mean"]) / norm["state_std"]).to(device)
            for e in eps
        ]
        self.acts_sym = [
            torch.from_numpy((e["acts"] - norm["act_center"]) / norm["act_scale"]).to(device)
            for e in eps
        ]
        self.coord2 = torch.from_numpy(_COORD2_NP).to(device)

    @torch.no_grad()
    def sample_batch(self, batch, chunk_len=CHUNK_LEN):
        ep_ids = torch.randint(0, self.n_eps, (batch,), device="cpu").tolist()
        im_list, st_list, ac_list, mask_list = [], [], [], []
        for eid in ep_ids:
            T = self.lengths[eid]
            t = int(torch.randint(0, T, (1,)).item())
            t_prev = max(0, t - 1)
            av_h2 = torch.cat([self.avs[eid][t_prev], self.avs[eid][t]], dim=0)  # (6, 84, 84)
            im_list.append(av_h2)
            st_list.append(self.states[eid][t])
            end = min(t + chunk_len, T)
            L = end - t
            a_seg = self.acts_sym[eid][t:end]
            m = torch.zeros(chunk_len, device=self.device)
            m[:L] = 1.0
            if L < chunk_len:
                a_seg = torch.cat([a_seg, a_seg[-1:].expand(chunk_len - L, -1)], dim=0)
            ac_list.append(a_seg)
            mask_list.append(m)
        im6 = torch.stack(im_list, dim=0).float() / 255.0
        # Mild brightness/contrast jitter for robust zero-reset control
        B = im6.shape[0]
        gain = 0.94 + 0.12 * torch.rand(B, 1, 1, 1, device=self.device)
        bias = -0.02 + 0.04 * torch.rand(B, 1, 1, 1, device=self.device)
        im6 = (im6 * gain + bias).clamp(0.0, 1.0)
        c2 = self.coord2.unsqueeze(0).expand(B, -1, -1, -1)
        return torch.cat([im6, c2], dim=1), torch.stack(st_list), torch.stack(ac_list), torch.stack(mask_list)


class PushTDiffusionPolicy(nn.Module):
    def __init__(self, T=100):
        super().__init__()
        self.T = T
        self.obs_enc = CoordVisualObsEncoder(8, STATE_DIM, 256)
        self.unet = ConditionalUNet1D(ACT_DIM, 256, 128)
        betas = _cosine_beta_schedule(T)
        abar = torch.cumprod(1.0 - betas, dim=0)
        self.register_buffer("abar", abar)
        self.register_buffer("sqrt_abar", torch.sqrt(abar))
        self.register_buffer("sqrt_1m_abar", torch.sqrt(1.0 - abar))

    def loss(self, img8, state, act_sym, mask):
        B = img8.shape[0]
        t_idx = torch.randint(0, self.T, (B,), device=img8.device)
        noise = torch.randn_like(act_sym)
        noisy = self.sqrt_abar[t_idx][:, None, None] * act_sym + self.sqrt_1m_abar[t_idx][:, None, None] * noise
        cond = self.obs_enc(img8, state)
        pred_eps = self.unet(noisy, t_idx.float() / self.T, cond)
        per = ((pred_eps - noise) ** 2).mean(dim=-1)
        return (per * mask).sum() / mask.sum()

    @torch.no_grad()
    def sample(self, img8, state, ddim_steps=10, gen=None):
        B = img8.shape[0]
        cond = self.obs_enc(img8, state)
        x = torch.randn((B, CHUNK_LEN, ACT_DIM), device=img8.device, generator=gen)
        ts = np.linspace(self.T - 1, 0, ddim_steps, dtype=int).tolist()
        for i, tv in enumerate(ts):
            tf = torch.full((B,), float(tv) / self.T, device=img8.device)
            eps = self.unet(x, tf, cond)
            ab_t = self.abar[tv]
            x0 = ((x - torch.sqrt(1.0 - ab_t) * eps) / torch.sqrt(ab_t)).clamp(-1.3, 1.3)
            if i == len(ts) - 1:
                x = x0.clamp(-1.0, 1.0)
            else:
                ab_p = self.abar[ts[i + 1]]
                x = torch.sqrt(ab_p) * x0 + torch.sqrt(1.0 - ab_p) * eps
        return x


class PushTFlowMatchingPolicy(nn.Module):
    def __init__(self):
        super().__init__()
        self.obs_enc = CoordVisualObsEncoder(8, STATE_DIM, 256)
        self.unet = ConditionalUNet1D(ACT_DIM, 256, 128)

    def loss(self, img8, state, act_sym, mask):
        B = img8.shape[0]
        t = torch.rand(B, device=img8.device)
        x0 = torch.randn_like(act_sym)
        xt = (1.0 - t[:, None, None]) * x0 + t[:, None, None] * act_sym
        cond = self.obs_enc(img8, state)
        pred_v = self.unet(xt, t, cond)
        per = ((pred_v - (act_sym - x0)) ** 2).mean(dim=-1)
        return (per * mask).sum() / mask.sum()

    @torch.no_grad()
    def sample(self, img8, state, ode_steps=6, gen=None):
        B = img8.shape[0]
        cond = self.obs_enc(img8, state)
        x = torch.randn((B, CHUNK_LEN, ACT_DIM), device=img8.device, generator=gen)
        dt = 1.0 / ode_steps
        for k in range(ode_steps):
            v1 = self.unet(x, torch.full((B,), k * dt, device=img8.device), cond)
            v2 = self.unet(x + 0.5 * dt * v1, torch.full((B,), (k + 0.5) * dt, device=img8.device), cond)
            x = x + dt * v2
        return x.clamp(-1.0, 1.0)


def train_pusht_arch(arch, dataset, norm, steps=24000, mseed=1111, device_str="cuda:1"):
    ckpt_path = os.path.join(OUT_DIR, f"pusht_{arch}_s{mseed}_step{steps}.pt")
    if os.path.exists(ckpt_path):
        ck = torch.load(ckpt_path, map_location="cpu", weights_only=False)
        print(f"[{arch}] loaded existing {ckpt_path}", flush=True)
        return ckpt_path, ck.get("eval_eff", {})

    dev = torch.device(device_str if torch.cuda.is_available() else "cpu")
    torch.manual_seed(mseed)
    np.random.seed(mseed)
    model = (PushTDiffusionPolicy() if arch == "diffusion_unet" else PushTFlowMatchingPolicy()).to(dev)
    ema_model = copy.deepcopy(model).eval()
    opt = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=steps, eta_min=1e-5)

    t0 = time.time()
    model.train()
    for step in range(1, steps + 1):
        im8, st, act, mask = dataset.sample_batch(64, CHUNK_LEN)
        loss = model.loss(im8, st, act, mask)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        if step == 400:
            ema_model.load_state_dict(model.state_dict())
        elif step > 400:
            update_ema(ema_model, model, 0.996)
        if step % 4000 == 0 or step == 1:
            print(f"[pusht {arch}] step {step:5d}/{steps} loss={float(loss):.4f} t={time.time()-t0:.0f}s", flush=True)

    # Profile amortized GPU step latency
    ema_model.eval()
    im_d = torch.rand(1, 8, 84, 84, device=dev)
    st_d = torch.zeros(1, STATE_DIM, device=dev)
    g_d = torch.Generator(device=dev).manual_seed(1111)
    for _ in range(20):
        _ = ema_model.sample(im_d, st_d, gen=g_d)
    torch.cuda.synchronize()
    ts = []
    for _ in range(80):
        ta = time.perf_counter()
        _ = ema_model.sample(im_d, st_d, gen=g_d)
        torch.cuda.synchronize()
        ts.append((time.perf_counter() - ta) * 1000.0)
    exec_steps = 4
    eff = {
        "n_params": int(sum(p.numel() for p in ema_model.parameters())),
        "params_m": round(sum(p.numel() for p in ema_model.parameters()) / 1e6, 3),
        "call_latency_ms": round(float(np.mean(ts)), 3),
        "amortized_step_ms": round(float(np.mean(ts)) / exec_steps, 3),
    }

    torch.save({
        "model": {k: v.cpu() for k, v in ema_model.state_dict().items()},
        "norm": {k: v.tolist() for k, v in norm.items()},
        "arch": arch,
        "eval_eff": eff,
    }, ckpt_path)
    return ckpt_path, eff


_PW = {}


def _eval_init(arch, ckpt_path, use_vis_brake, egl_gpu):
    for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[_k] = "1"
    torch.set_num_threads(1)
    dev = torch.device("cpu")
    ck = torch.load(ckpt_path, map_location=dev, weights_only=False)
    m = PushTDiffusionPolicy() if arch == "diffusion_unet" else PushTFlowMatchingPolicy()
    m.load_state_dict(ck["model"])
    m.eval()
    norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}

    vnet = None
    vst_mean = vst_std = None
    if use_vis_brake:
        vck = torch.load(VIS_CKPT, map_location=dev, weights_only=False)
        vnet = VisPushTNet().to(dev)
        vnet.load_state_dict(vck["model"])
        vnet.eval()
        vst_mean = np.asarray(vck["st_mean"], dtype=np.float32)
        vst_std = np.asarray(vck["st_std"], dtype=np.float32)

    _PW.update(
        arch=arch, model=m, norm=norm, device=dev, env=make_pusht_env(egl_gpu),
        use_vis_brake=use_vis_brake, vnet=vnet, vst_mean=vst_mean, vst_std=vst_std,
    )


def _eval_rollout(seed):
    m, norm, dev, env = _PW["model"], _PW["norm"], _PW["device"], _PW["env"]
    use_vb, vnet = _PW["use_vis_brake"], _PW["vnet"]
    set_seed(env, int(seed))
    obs = env.reset()
    av_buf = deque(maxlen=2)
    exec_chunk = None
    exec_ptr = 0
    gen = torch.Generator(device=dev).manual_seed(int(seed) + 777)

    hold = 0
    max_cov = 0.0
    final_ok = False
    steps = 0
    brake_left = 0
    cooldown = 0
    brakes_triggered = 0

    for t in range(MAX_STEPS):
        st = get_state(obs)
        av_t = np.asarray(obs["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
        av_buf.append(av_t)
        frames = list(av_buf)
        while len(frames) < 2:
            frames.insert(0, frames[0])
        im8 = np.ascontiguousarray(np.concatenate([frames[0], frames[1], _COORD2_NP], axis=0))
        sn = (st - norm["state_mean"]) / norm["state_std"]

        if use_vb and brake_left <= 0 and cooldown <= 0:
            im8_v = make_coord_8ch(obs)
            vsn = (st - _PW["vst_mean"]) / _PW["vst_std"]
            with torch.no_grad():
                vp = vnet(torch.from_numpy(im8_v).float().unsqueeze(0), torch.from_numpy(vsn).float().unsqueeze(0))[0].numpy()
            pos_err = float(math.hypot(vp[0], vp[1]))
            ang_sin = abs(float(vp[2]))
            v_cov = float(vp[4])
            if v_cov >= 0.855 and pos_err <= 0.025 and ang_sin <= 0.25:
                brake_left = 12
                cooldown = 16
                brakes_triggered += 1

        if use_vb and brake_left > 0:
            a = np.zeros(ACT_DIM, dtype=np.float32)
            a[2] = 0.85
            a[6] = -1.0
            brake_left -= 1
            exec_chunk = None
        else:
            if exec_chunk is None or exec_ptr >= 4:
                with torch.no_grad():
                    ch_sym = m.sample(
                        torch.from_numpy(im8).float().unsqueeze(0),
                        torch.from_numpy(sn).float().unsqueeze(0),
                        gen=gen,
                    )[0].numpy()
                exec_chunk = ch_sym * norm["act_scale"] + norm["act_center"]
                exec_ptr = 0
            a = exec_chunk[exec_ptr].copy()
            exec_ptr += 1

        if cooldown > 0:
            cooldown -= 1
        a = np.clip(a, -1.0, 1.0).astype(np.float32)
        obs, _, _, _ = env.step(a)
        steps = t + 1

        # Strictly evaluator-only ground-truth scoring (policy never sees env.coverage)
        cov, dist, ang = env.coverage()
        max_cov = max(max_cov, cov)
        ok = bool(cov >= 0.85 and dist <= 0.025 and ang <= 0.25)
        hold = hold + 1 if ok else 0
        if hold >= PUSHT_HOLD_STEPS:
            final_ok = True
            break

    return {
        "seed": int(seed), "success": final_ok, "steps": steps,
        "max_cov": round(float(max_cov), 4), "brakes": brakes_triggered,
    }


def eval_pusht_mode(arch, ckpt_path, use_vis_brake, seeds, egl_gpu=1, workers=2):
    t0 = time.time()
    with Pool(workers, initializer=_eval_init, initargs=(arch, ckpt_path, use_vis_brake, egl_gpu)) as pool:
        rows = pool.map(_eval_rollout, seeds)
    n_ok = sum(1 for r in rows if r["success"])
    s_steps = [r["steps"] for r in rows if r["success"]]
    return {
        "n_ok": n_ok, "n_total": len(rows), "rate": round(n_ok / len(rows), 4),
        "mean_steps_succ": round(float(np.mean(s_steps)), 2) if s_steps else None,
        "mean_max_cov": round(float(np.mean([r["max_cov"] for r in rows])), 4),
        "elapsed_sec": round(time.time() - t0, 2),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=24000)
    ap.add_argument("--device", default="cuda:1")
    ap.add_argument("--egl-gpu", type=int, default=1)
    ap.add_argument("--workers", type=int, default=2)
    args = ap.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)
    dev = torch.device(args.device if torch.cuda.is_available() else "cpu")
    eps = load_pusht_h2_demos(DEMO_PATH, 120)
    norm = compute_norm(eps)
    dataset = PushTGPUReplay(eps, norm, dev)

    out = {"seeds_100": "71300-71399", "seeds_ref20": "10000-10019", "paradigms": {}}

    # Include v448 Temporal-ACT slices on exact same 71300-71399 seeds + GPU latency profile
    act_eff = {}
    if os.path.exists(V448_CKPT):
        from act_model import ACT
        ck_a = torch.load(V448_CKPT, map_location=dev, weights_only=False)
        cfg_a = ck_a["config"]
        m_a = ACT(cfg_a["state_dim"], cfg_a["act_dim"], chunk_len=cfg_a["chunk_len"], img_channels=int(cfg_a.get("img_channels", 6))).to(dev).eval()
        m_a.load_state_dict(ck_a["model"])
        im6_d = torch.rand(1, 6, 84, 84, device=dev)
        st_d = torch.zeros(1, STATE_DIM, device=dev)
        with torch.no_grad():
            for _ in range(20):
                _ = m_a(im6_d, st_d, training=False)
            if dev.type == "cuda":
                torch.cuda.synchronize()
            ts_a = []
            for _ in range(80):
                ta = time.perf_counter()
                _ = m_a(im6_d, st_d, training=False)
                if dev.type == "cuda":
                    torch.cuda.synchronize()
                ts_a.append((time.perf_counter() - ta) * 1000.0)
        act_eff = {
            "n_params": int(sum(p.numel() for p in m_a.parameters())),
            "params_m": round(sum(p.numel() for p in m_a.parameters()) / 1e6, 3),
            "call_latency_ms": round(float(np.mean(ts_a)), 3),
            "amortized_step_ms": round(float(np.mean(ts_a)), 3),  # R=1 closed-loop
        }
        del m_a

    s100_v448_base = s100_v448_vb = None
    if os.path.exists(R77_JSON):
        r77 = json.load(open(R77_JSON, "r", encoding="utf-8"))
        rows_b = r77["full_results"]["static_R1"]["rows"][:100]
        ok_b = sum(1 for r in rows_b if r["success"])
        ss_b = [r["steps"] for r in rows_b if r["success"]]
        s100_v448_base = {
            "n_ok": ok_b, "n_total": 100, "rate": round(ok_b / 100.0, 4),
            "mean_steps_succ": round(float(np.mean(ss_b)), 2) if ss_b else None,
            "mean_max_cov": round(float(np.mean([r["max_cov"] for r in rows_b])), 4),
        }
    if os.path.exists(R80_JSON):
        r80 = json.load(open(R80_JSON, "r", encoding="utf-8"))
        rows_v = r80["rows_71300_71499"]["v448_vis_brake"][:100]
        ok_v = sum(1 for r in rows_v if r["success"])
        ss_v = [r["steps"] for r in rows_v if r["success"]]
        s100_v448_vb = {
            "n_ok": ok_v, "n_total": 100, "rate": round(ok_v / 100.0, 4),
            "mean_steps_succ": round(float(np.mean(ss_v)), 2) if ss_v else None,
            "mean_max_cov": round(float(np.mean([r["max_cov"] for r in rows_v])), 4),
        }
    out["paradigms"]["temporal_act_v448"] = {
        "efficiency": act_eff,
        "standalone_71300_100": s100_v448_base,
        "vis_brake_71300_100": s100_v448_vb,
        "standalone_ref20": {"n_ok": 19, "n_total": 20, "rate": 0.95},
        "note": "Exact 71300-71399 zero-reset slices from R77/R80 + official Test20 (19/20 = 95.0%).",
    }

    for arch in ("diffusion_unet", "flow_matching"):
        ck, eff = train_pusht_arch(arch, dataset, norm, steps=args.steps, mseed=1111, device_str=args.device)
        s100_base = eval_pusht_mode(arch, ck, False, SEEDS_100, args.egl_gpu, args.workers)
        s100_vb = eval_pusht_mode(arch, ck, True, SEEDS_100, args.egl_gpu, args.workers)
        ref20_base = eval_pusht_mode(arch, ck, False, SEEDS_REF20, args.egl_gpu, args.workers)
        ref20_vb = eval_pusht_mode(arch, ck, True, SEEDS_REF20, args.egl_gpu, args.workers)
        out["paradigms"][arch] = {
            "efficiency": eff,
            "standalone_71300_100": s100_base,
            "vis_brake_71300_100": s100_vb,
            "standalone_ref20": ref20_base,
            "vis_brake_ref20": ref20_vb,
        }
        print(
            f"[PushT {arch}] params={eff['params_m']}M amort={eff['amortized_step_ms']}ms | "
            f"71300 base={s100_base['n_ok']}/100 ({100*s100_base['rate']:.1f}%) "
            f"+VisBrake={s100_vb['n_ok']}/100 ({100*s100_vb['rate']:.1f}%) | "
            f"ref20={ref20_base['n_ok']}/20->{ref20_vb['n_ok']}/20",
            flush=True,
        )

    out_p = os.path.join(OUT_DIR, "ext_pusht_arch_compare_100.json")
    with open(out_p, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"[SAVED] {out_p}", flush=True)


if __name__ == "__main__":
    main()
