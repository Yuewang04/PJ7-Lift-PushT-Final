"""CAC 机理的离线可复现测量: 接触事件步在训练损失中的权重份额。

不训练、不评测、不读测试集; 只用 50 条训练示范的动作标签, 蒙特卡洛复现
02_train_act.py (均匀采样) 与 29_train_cac.py (CAC / CACR) 的采样+加权过程,
统计「真实接触事件步」拿到的归一化权重占比。

预期链:
  uniform ~ 1/T (~1.75%): 均匀 L1 稀释了决定性事件
  CAC    显著高于 uniform: 事件对齐采样 + 块内加权确实把梯度集中到接触时刻
  CACR   ~ uniform       : 事件位置被随机置换后, 权重集中在「假事件」附近,
                           真实事件步不再被特别加权 -> 这就是 CACR 能证伪机制的原因

输出 04_eval/cac_gradient_probe.json, 由 22_stats_v3.py 纳入 stats_v3.json。
"""
import os
import sys
import json
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DEMO_DIR, EVAL_DIR
from importlib.machinery import SourceFileLoader

_tr = SourceFileLoader("train_mod", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "02_train_act.py")).load_module()
_cac = SourceFileLoader("cac_mod", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "29_train_cac.py")).load_module()

N_SAMPLES = 200000
PROBE_SEED = 20261106


def main():
    eps = _tr.load_demos(os.path.join(DEMO_DIR, "lift_demos.hdf5"), 50,
                         state_key="obs/state_call")
    real = _cac.detect_contact_events(eps)
    rp = np.random.default_rng(_cac.EVENT_PERM_SEED)
    perm = rp.permutation(real)
    perm = np.asarray([min(max(int(x), 1), len(e["acts"]) - 1)
                       for x, e in zip(perm, eps)], dtype=np.int64)
    K, P, LAM, TAU = (_cac.CHUNK_LEN, _cac.P_EVENT,
                      _cac.LAMBDA, _cac.TAU)
    T_mean = float(np.mean([len(e["acts"]) for e in eps]))

    out = {}
    for scheme in ["uniform", "CAC", "CACR"]:
        rng = np.random.default_rng(PROBE_SEED)
        tot, ev, hit = 0.0, 0.0, 0
        t_zero, t_late, t_rel = 0, 0, []
        for _ in range(N_SAMPLES):
            i = int(rng.integers(0, len(eps)))
            T = len(eps[i]["acts"])
            if scheme == "uniform":
                t = int(rng.integers(0, T))
                w = np.ones(K, dtype=np.float64)
            else:
                e_used = real[i] if scheme == "CAC" else perm[i]
                if rng.random() < P:
                    k = int(rng.integers(0, K))
                    t = int(np.clip(e_used - k, 0, T - 1))
                else:
                    t = int(rng.integers(0, T))
                w = 1.0 + LAM * np.exp(-np.abs(t + np.arange(K) - e_used) / TAU)
            L = min(K, T - t)
            w = w[:L]                      # mask: 超出轨迹末端不参与损失
            tot += float(w.sum())
            kk = np.where(t + np.arange(L) == real[i])[0]
            if len(kk):
                ev += float(w[kk[0]])
                hit += 1
            t_zero += int(t == 0)
            t_late += int(t > 0.5 * T)
            t_rel.append(t / T)
        out[scheme] = dict(
            event_step_weight_share=round(ev / tot, 6),
            event_step_hit_rate=round(hit / N_SAMPLES, 6),
            mean_total_weight=round(tot / N_SAMPLES, 4),
            chunk_start_t0_share=round(t_zero / N_SAMPLES, 6),
            chunk_start_late_phase_share=round(t_late / N_SAMPLES, 6),
            chunk_start_rel_pos_mean=round(float(np.mean(t_rel)), 6))
    out["uniform"]["theoretical_share"] = round(1.0 / T_mean, 6)
    for k in ["CAC", "CACR"]:
        out[k]["ratio_vs_uniform"] = round(
            out[k]["event_step_weight_share"]
            / max(out["uniform"]["event_step_weight_share"], 1e-12), 3)
    sampling_bias = dict(
        description="Distribution of action-chunk start t under each scheme",
        t0_share_uniform=out["uniform"]["chunk_start_t0_share"],
        t0_share_CAC=out["CAC"]["chunk_start_t0_share"],
        late_phase_share_uniform=out["uniform"]["chunk_start_late_phase_share"],
        late_phase_share_CAC=out["CAC"]["chunk_start_late_phase_share"],
        note=("Because contact events occur early (frames 15-24) while the chunk "
              "length is 32, t = clip(t_evt - k, 0, T-1) collapses many "
              "event-aligned samples onto t = 0. This can starve the later "
              "two thirds of the trajectory (descent / lift) of supervision, "
              "which is a concrete mechanistic hypothesis for a negative "
              "closed-loop result. This diagnostic was ADDED AFTER observing "
              "the negative CAC result; it is a post-hoc mechanistic hypothesis, "
              "NOT a preregistered prediction, and it changes no criterion, "
              "threshold, seed or test state."))
    body = dict(
        description="Monte-Carlo measurement of the training-loss weight assigned "
                    "to the decisive contact-event step",
        n_mc_samples=N_SAMPLES, probe_seed=PROBE_SEED,
        n_demos=len(eps), n_frames=int(sum(len(e["acts"]) for e in eps)),
        mean_episode_len=round(T_mean, 3), chunk_len=K,
        p_event=P, lambda_=LAM, tau=TAU,
        event_detected=f"{int((real > 0).sum())}/{len(eps)}",
        real_event_frame_quantiles=[float(x) for x in np.quantile(
            real, [0, 0.25, 0.5, 0.75, 1]).tolist()],
        schemes=out,
        interpretation=(
            "uniform L1 dilutes the decisive grasp event; CAC concentrates the "
            "loss on it. CACR destroys the per-episode correspondence but still "
            "partially overlaps the real contact (see caveat)."),
        caveat=(
            "CACR is NOT a zero-information control. Real contact events are "
            "concentrated in the first third of each trajectory (frames 15-24), so "
            "permuting them across episodes preserves that COARSE timing prior; "
            "the probe shows the real event step still receives elevated weight "
            "under CACR. Therefore a CAC-vs-CACR difference can only be attributed "
            "to the extra value of PER-EPISODE exact alignment, not to the "
            "presence or absence of any contact-timing information. This limitation "
            "was discovered by this offline probe AFTER the preregistration was "
            "written; the preregistered C1-C4 criteria are left unchanged."),
        sampling_bias=sampling_bias,
        discovered_after_preregistration=True)
    path = os.path.join(EVAL_DIR, "cac_gradient_probe.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(body, f, indent=2, ensure_ascii=False)
    print(json.dumps(body["schemes"], indent=2), flush=True)
    print("wrote", path, flush=True)


if __name__ == "__main__":
    main()
