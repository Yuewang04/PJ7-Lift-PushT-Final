"""34: 真实高分辨率相机帧 —— 修掉「84x84 被 NEAREST 放大成马赛克」。

问题: common.CAM_SIZE=84 是策略输入分辨率; 32_sample_cards.py 用
      Image.NEAREST 把它放大 4 倍到 336x336, 看起来「像素低」其实是插值伪影。

本脚本的做法 (严格不改变任何评测数字):
  1) 策略仍在 84x84 env 里闭环 (与 32/03 完全一致: 同 seed/同权重/同 norm/
     replan=1/同 clip), 逐帧记录动作序列与关键帧时刻的策略状态;
  2) 另开 504x504 的 env, 用**同一 seed + 同一动作序列**离线重放,
     在相同时刻取真实渲染帧; 相机分辨率不参与物理, 所以是同一条物理轨迹;
  3) 逐步比对两个 env 的 cube_pos / eef_pos, 把最大绝对偏差写进 JSON 作为
     「高清帧确实是同一轨迹」的可核验证据;
  4) 叠加标注仍用 84 坐标系 (策略真正看到的目标) 乘 6 画到 504 图上,
     不再做任何 NEAREST 放大; 另外保存无标注纯帧供 PPT 引用。

同时把两张 v3.3 图重绘为 300 DPI (其余 fig_v3_* 由 24_make_report_v3.py 统一重绘)。
"""
import os
import sys
import json
import time
import argparse
import glob

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (make_env, set_seed, get_image, get_state_by_mode,
                    reset_all_trackers, cube_lift, grasp_dist, is_success,
                    segment_cube, project_eef, MAX_STEPS, ACT_DIR, EVAL_DIR,
                    REPORT_DIR, CAM_SIZE, LIFT_MARGIN)
from importlib.machinery import SourceFileLoader

_eval = SourceFileLoader("eval_mod", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "03_eval_act.py")).load_module()

SAMPLE_DIR = os.path.join(EVAL_DIR, "samples")
RAW_DIR = os.path.join(EVAL_DIR, "samples_raw")
HI_SIZE = 504
SCALE = HI_SIZE // CAM_SIZE          # 6
DPI = 300
WANT = {0, 20, 40, 60, 90, 130, 180, 240}


def _font(px):
    try:
        from matplotlib import font_manager
        return ImageFont.truetype(font_manager.findfont("DejaVu Sans"), px)
    except Exception:
        return ImageFont.load_default()


def save_hires_overlay(hi_img, snap, out_path, raw_path, title=""):
    """在 504x504 真实渲染帧上叠加 84 坐标系的策略标注 (不做任何插值放大)。"""
    im = Image.fromarray(np.ascontiguousarray(hi_img)).convert("RGB")
    im.save(raw_path)
    d = ImageDraw.Draw(im)
    f = _font(19)
    # 策略真正使用的 cube 分割结果, 来自 84x84 图; 换算到 504 坐标
    s = snap["seg"]
    if s is not None:
        u, v = s[0] * SCALE, s[1] * SCALE
        d.ellipse([u - 11, v - 11, u + 11, v + 11], outline=(255, 60, 60), width=4)
        d.line([u - 19, v, u + 19, v], fill=(255, 60, 60), width=3)
        d.line([u, v - 19, u, v + 19], fill=(255, 60, 60), width=3)
    ue, ve = [c * SCALE for c in project_eef(snap["eef"])]
    d.ellipse([ue - 10, ve - 10, ue + 10, ve + 10], outline=(255, 220, 0), width=4)
    up, vp = [c * SCALE for c in project_eef(snap["eef"] + snap["feat"])]
    d.ellipse([up - 9, vp - 9, up + 9, vp + 9], outline=(0, 240, 240), width=4)
    ut, vt = [c * SCALE for c in project_eef(snap["cube"])]
    d.rectangle([ut - 9, vt - 9, ut + 9, vt + 9], outline=(255, 255, 255), width=3)
    if title:
        d.rectangle([0, 0, HI_SIZE, 34], fill=(15, 25, 45))
        d.text((10, 6), title, fill=(235, 240, 250), font=f)
    im.save(out_path, dpi=(DPI, DPI))


def run_low(env, model, norm, device, seed, mode):
    """与 32_sample_cards.run_one 完全同口径的闭环, 额外记录完整动作序列。"""
    set_seed(env, seed)
    obs = env.reset()
    reset_all_trackers()
    cube0_z = float(np.asarray(obs["cube_pos"])[2])
    hold, max_hold, max_lift, success, steps = 0, 0, 0.0, False, 0
    actions, snaps = [], {}
    for t in range(MAX_STEPS):
        img = get_image(obs)
        st_raw = get_state_by_mode(obs, mode)
        if t in WANT:
            snaps[t] = dict(
                eef=np.asarray(obs["robot0_eef_pos"], dtype=np.float64).copy(),
                cube=np.asarray(obs["cube_pos"], dtype=np.float64).copy(),
                feat=np.asarray(st_raw[16:19], dtype=np.float64).copy(),
                seg=segment_cube(img),
            )
        st_n = (st_raw - norm["state_mean"]) / norm["state_std"]
        with torch.no_grad():
            pred = model.predict(img, st_n, device)
        a = pred[0] * norm["act_std"] + norm["act_mean"]
        a = np.asarray(a, dtype=np.float32)
        a[:6] = np.clip(a[:6], -1.0, 1.0)
        a[6] = np.clip(a[6], -1.0, 1.0)
        actions.append(a.copy())
        obs, _, _, _ = env.step(a)
        steps = t + 1
        max_lift = max(max_lift, cube_lift(obs, cube0_z))
        success, hold = is_success(obs, cube0_z, hold)
        max_hold = max(max_hold, hold)
        if success:
            break
    return actions, snaps, dict(seed=int(seed), success=bool(success),
                                steps=steps, max_lift=round(max_lift, 4),
                                max_hold=int(max_hold))


def replay_hires(hi_env, actions, snaps, seed, tag):
    """同 seed + 同动作序列重放; 返回逐帧物理一致性偏差与落盘帧信息。"""
    set_seed(hi_env, seed)
    obs = hi_env.reset()
    diffs, saved = [], []
    # 与 32 相同的取帧规则: 初态 / 中段 / 末态
    times = sorted(snaps.keys())
    picks = [times[0]]
    if len(times) > 2:
        picks.append(times[len(times) // 2])
    if len(times) > 1 and times[-1] != picks[-1]:
        picks.append(times[-1])
    for t, a in enumerate(actions):
        if t in snaps:
            s = snaps[t]
            c = np.asarray(obs["cube_pos"], dtype=np.float64)
            e = np.asarray(obs["robot0_eef_pos"], dtype=np.float64)
            diffs.append(float(max(np.max(np.abs(c - s["cube"])),
                                  np.max(np.abs(e - s["eef"])))))
        if t in picks:
            fn = f"{tag}_f{picks.index(t)}_t{t}.png"
            save_hires_overlay(
                get_image(obs), snaps[t],
                os.path.join(SAMPLE_DIR, fn), os.path.join(RAW_DIR, fn),
                title=f"{tag}   t={t}   agentview {HI_SIZE}x{HI_SIZE}")
            saved.append(dict(file=fn, t=t, size=[HI_SIZE, HI_SIZE],
                              physics_max_abs_diff=diffs[-1]))
        obs, _, _, _ = hi_env.step(a)
    return dict(tag=tag, seed=int(seed), n_actions=len(actions),
                n_check_steps=len(diffs),
                max_abs_state_diff=float(max(diffs)) if diffs else None,
                mean_abs_state_diff=float(np.mean(diffs)) if diffs else None,
                frames=saved)


def redraw_cards(seeds):
    """用 504x504 真实帧 + 已有曲线重绘样本卡 (300 DPI)。"""
    with open(os.path.join(EVAL_DIR, "sample_cards.json"), encoding="utf-8") as f:
        d = json.load(f)
    from importlib.machinery import SourceFileLoader as SFL
    cards = SFL("cards_mod", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                          "32_sample_cards.py")).load_module()
    fig, axes = plt.subplots(2, 2, figsize=(15, 8.2))
    combos = [(s, t) for s, t in
              [(9004, "1111"), (9004, "3333"), (9000, "1111"), (9011, "3333")]
              if s in seeds]
    while len(combos) < 4:
        combos.append((seeds[0], "2222"))
    for ax, (sd, ts) in zip(axes.ravel(), combos[:4]):
        tag = f"s{sd}_{ts}"
        rec = next((r for r in d["records"] if r["tag"] == tag), None)
        if rec is None or tag not in d["curves"]:
            continue
        fps = sorted(glob.glob(os.path.join(SAMPLE_DIR, f"{tag}_f*.png")))
        cards.draw_card(ax, rec, d["curves"][tag], fps)
    fig.suptitle("Per-sample closed-loop diagnosis: same initial state, different training seeds",
                 fontsize=13, fontweight="bold")
    fig.text(0.5, 0.012, "Real MuJoCo agentview frames rendered at 504x504 (no upscaling). "
             "red=cube  yellow=eef  cyan=policy-estimated goal  white=GT (diagnostic only).",
             ha="center", fontsize=8, color="#475569")
    fig.subplots_adjust(left=0.035, right=0.985, top=0.90, bottom=0.055,
                        wspace=0.12, hspace=0.22)
    fig.savefig(os.path.join(REPORT_DIR, "fig_v3_sample_cards.png"), dpi=DPI)
    plt.close(fig)

    attrib = d.get("attribution", {})
    keys = list(attrib.keys())
    if keys:
        fig, axes = plt.subplots(1, len(keys), figsize=(5.2 * len(keys), 4.4))
        if len(keys) == 1:
            axes = [axes]
        for ax, k in zip(axes, keys):
            heat = np.asarray(attrib[k]["heat"])
            ax.imshow(heat, cmap="inferno", interpolation="nearest")
            ax.set_title(f"{k}\nblock-mask action sensitivity", fontsize=10)
            ax.set_xlabel("image x block (8x8)", fontsize=8)
            ax.set_ylabel("image y block", fontsize=8)
            for i in range(8):
                for j in range(8):
                    ax.text(j, i, f"{heat[i, j]:.3f}", ha="center", va="center",
                            fontsize=5.5, color="white"
                            if heat[i, j] < heat.max() * .6 else "black")
            cb = plt.colorbar(ax.images[0], ax=ax, fraction=.046)
            cb.ax.tick_params(labelsize=7)
        fig.suptitle("Where does the policy actually look? 8x8 pixel-block perturbation",
                     fontsize=12, fontweight="bold")
        fig.subplots_adjust(left=0.07, right=0.94, top=0.84, bottom=0.13, wspace=0.28)
        fig.savefig(os.path.join(REPORT_DIR, "fig_v3_pixel_attribution.png"), dpi=DPI)
        plt.close(fig)


def main():
    global HI_SIZE, SCALE
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="*", type=int, default=[9004, 9000, 9011])
    ap.add_argument("--hi-size", type=int, default=HI_SIZE)
    ap.add_argument("--device", default="cuda:0")
    args = ap.parse_args()
    HI_SIZE = args.hi_size
    SCALE = HI_SIZE // CAM_SIZE

    os.makedirs(SAMPLE_DIR, exist_ok=True)
    os.makedirs(RAW_DIR, exist_ok=True)
    os.makedirs(REPORT_DIR, exist_ok=True)
    device = torch.device(args.device if torch.cuda.is_available() else "cpu")
    ckpts = [os.path.join(ACT_DIR, f"act_call_n50_seed{s}.pt")
             for s in (1111, 2222, 3333)]
    models = []
    for p in ckpts:
        m, n, ck = _eval.load_model(p, device)
        models.append((os.path.basename(p).replace(".pt", ""), m, n,
                       ck["config"].get("mode", "call")))

    low_env = make_env()                     # 84x84: 策略输入口径不变
    hi_env = make_env(cam_size=HI_SIZE)      # 504x504: 仅用于展示帧
    replay_rows, low_recs = [], []
    t0 = time.time()
    for sd in args.seeds:
        for name, m, n, mode in models:
            tag = f"s{sd}_{name.split('seed')[-1]}"
            actions, snaps, rec = run_low(low_env, m, n, device, sd, mode)
            row = replay_hires(hi_env, actions, snaps, sd, tag)
            row["low_res_result"] = rec
            replay_rows.append(row)
            low_recs.append(dict(tag=tag, **rec))
            print(f"[hires] {tag} low={rec['success']}/{rec['steps']} "
                  f"frames={len(row['frames'])} "
                  f"maxdiff={row['max_abs_state_diff']:.2e}", flush=True)
        # 高清首帧纯图 (替代 32 的 NEAREST firstframe)
        set_seed(hi_env, sd)
        o = hi_env.reset()
        Image.fromarray(np.ascontiguousarray(get_image(o))).convert("RGB").save(
            os.path.join(SAMPLE_DIR, f"firstframe_seed{sd}.png"), dpi=(DPI, DPI))
    low_env.close()
    hi_env.close()

    # 旧版 NEAREST 放大图若仍残留, 清掉以免 PPT 误引用
    stale = [f for f in glob.glob(os.path.join(SAMPLE_DIR, "*.png"))
             if os.path.basename(f).startswith("heat_")]
    for f in stale:
        os.remove(f)

    out = dict(
        protocol=dict(
            policy_input_resolution=CAM_SIZE,
            display_render_resolution=HI_SIZE,
            upsampling="NONE - frames are real offscreen renders, not resized",
            replay="same seed + same recorded action sequence, physics is resolution-independent",
            ground_truth_usage="cube_pos used only for diagnostic overlay and physics-consistency check",
            claim="no evaluation number is changed: policy always sees 84x84 images"),
        checks=replay_rows,
        max_abs_state_diff_overall=max(
            r["max_abs_state_diff"] for r in replay_rows if r["max_abs_state_diff"] is not None),
        low_res_results=low_recs,
        dpi=DPI,
        elapsed_sec=time.time() - t0)
    with open(os.path.join(EVAL_DIR, "hires_frames.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    redraw_cards(args.seeds)
    print(f"[hires] max_abs_state_diff={out['max_abs_state_diff_overall']:.3e} "
          f"-> {EVAL_DIR}/hires_frames.json; "
          f"sample cards + attribution redrawn at {DPI} DPI; "
          f"{time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
