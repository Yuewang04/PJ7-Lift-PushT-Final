"""32: 样本级可视化诊断 —— 回答「这个具体样本到底怎么样」。

产出（全部来自真实闭环 rollout，不使用任何生成式图片）：
  04_eval/samples/*.png                 单帧原始图 + 叠加标注（供 PPT 直接引用）
  05_report/fig_v3_sample_cards.png     4 张样本卡（同一初态成功/失败成对对比）
  05_report/fig_v3_pixel_attribution.png  像素级动作敏感性归因（8x8 块扰动）
  04_eval/sample_cards.json            每个样本的逐帧曲线与数值结论

叠加标注说明：红=cube 分割质心；黄=本体末端在图像的投影；
青=策略估计的目标世界点再投影（即「策略以为方块在哪」）；白=方块真值投影（仅诊断绘图，不进入策略输入）。
"""
import os
import sys
import json
import time
import argparse

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np
import torch
from PIL import Image, ImageDraw
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figure_style as FS
FS.apply_rc()
C = FS.C
from common import (make_env, set_seed, get_state_by_mode, reset_all_trackers,
                    get_image, cube_lift, grasp_dist, is_success, segment_cube,
                    project_eef, TEST_SEEDS, MAX_STEPS, ACT_DIR, EVAL_DIR,
                    REPORT_DIR, CAM_SIZE, LIFT_MARGIN)
from act_model import ACT
from importlib.machinery import SourceFileLoader

_eval = SourceFileLoader("eval_mod", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "03_eval_act.py")).load_module()

SAMPLE_DIR = os.path.join(EVAL_DIR, "samples")
SCALE = 4


def save_overlay(img, obs, feat, out_path, title=""):
    """把 cube 质心 / 末端投影 / 策略估计目标 / 真值目标叠加到 agentview 图上。"""
    im = Image.fromarray(np.ascontiguousarray(img)).convert("RGB")
    im = im.resize((CAM_SIZE * SCALE, CAM_SIZE * SCALE), Image.NEAREST)
    d = ImageDraw.Draw(im)
    s = segment_cube(img)
    if s is not None:
        u, v = s[0] * SCALE, s[1] * SCALE
        d.ellipse([u - 7, v - 7, u + 7, v + 7], outline=(255, 60, 60), width=3)
        d.line([u - 12, v, u + 12, v], fill=(255, 60, 60), width=2)
        d.line([u, v - 12, u, v + 12], fill=(255, 60, 60), width=2)
    eef = np.asarray(obs["robot0_eef_pos"], dtype=np.float64)
    ue, ve = project_eef(eef)
    d.ellipse([ue * SCALE - 6, ve * SCALE - 6, ue * SCALE + 6, ve * SCALE + 6],
              outline=(255, 220, 0), width=3)
    # 策略估计的目标点 = 末端 + 视觉估计向量, 再投影回像素
    p_est = eef + np.asarray(feat, dtype=np.float64)
    up, vp = project_eef(p_est)
    d.ellipse([up * SCALE - 5, vp * SCALE - 5, up * SCALE + 5, vp * SCALE + 5],
              outline=(0, 240, 240), width=3)
    ut, vt = project_eef(np.asarray(obs["cube_pos"], dtype=np.float64))
    d.rectangle([ut * SCALE - 5, vt * SCALE - 5, ut * SCALE + 5, vt * SCALE + 5],
                outline=(255, 255, 255), width=2)
    if np.hypot(up - ut, vp - vt) > 1.0:
        d.line([ue * SCALE, ve * SCALE, up * SCALE, vp * SCALE],
               fill=(0, 240, 240), width=2)
    if title:
        d.rectangle([0, 0, CAM_SIZE * SCALE, 22], fill=(15, 25, 45))
        d.text((6, 5), title, fill=(235, 240, 250))
    im.save(out_path)


def run_one(env, model, norm, device, seed, mode, tag, replan=1):
    """单 episode 闭环，同时记录逐帧曲线、关键帧与首帧动作块。"""
    set_seed(env, seed)
    obs = env.reset()
    reset_all_trackers()
    cube0_z = float(np.asarray(obs["cube_pos"])[2])
    hold, max_hold, max_lift, success, steps = 0, 0, 0.0, False, 0
    curves = dict(t=[], lift=[], gwidth=[], gdist=[], est_err=[], act_norm=[])
    frames, frame_meta = [], []
    first_chunk = None
    pred = None
    want = {0, 20, 40, 60, 90, 130, 180, 240}

    for t in range(MAX_STEPS):
        img = get_image(obs)
        st_raw = get_state_by_mode(obs, mode)
        feat = np.asarray(st_raw[16:19], dtype=np.float64)
        truth = np.asarray(obs["gripper_to_cube_pos"], dtype=np.float64)
        err = float(np.linalg.norm(feat - truth))
        curves["t"].append(t)
        curves["lift"].append(cube_lift(obs, cube0_z))
        curves["gwidth"].append(float(np.sum(np.abs(
            np.asarray(obs["robot0_gripper_qpos"], dtype=np.float64)))))
        curves["gdist"].append(grasp_dist(obs))
        curves["est_err"].append(err)
        if t in want:
            frames.append((t, np.ascontiguousarray(img), np.asarray(
                obs["robot0_eef_pos"], dtype=np.float64),
                np.asarray(obs["cube_pos"], dtype=np.float64), feat.copy()))
        if t % replan == 0:
            st_n = (st_raw - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                pred = model.predict(img, st_n, device)
            if first_chunk is None:
                first_chunk = pred.copy()
        a = pred[t % replan] * norm["act_std"] + norm["act_mean"]
        a = np.asarray(a, dtype=np.float32)
        a[:6] = np.clip(a[:6], -1.0, 1.0)
        a[6] = np.clip(a[6], -1.0, 1.0)
        curves["act_norm"].append(float(np.linalg.norm(a[:6])))
        obs, _, _, _ = env.step(a)
        steps = t + 1
        max_lift = max(max_lift, cube_lift(obs, cube0_z))
        success, hold = is_success(obs, cube0_z, hold)
        max_hold = max(max_hold, hold)
        if success:
            break

    # 关键帧落盘：初态 / 中段 / 末态（最多 3 张，供 PPT 引用）
    picks = [frames[0]]
    if len(frames) > 2:
        picks.append(frames[len(frames) // 2])
    if len(frames) > 1 and frames[-1] is not picks[-1]:
        picks.append(frames[-1])
    for i, (t, img, eef, cube, feat) in enumerate(picks):
        fake = {"robot0_eef_pos": eef, "cube_pos": cube}
        save_overlay(img, fake, feat,
                     os.path.join(SAMPLE_DIR, f"{tag}_f{i}_t{t}.png"),
                     title=f"{tag}  t={t}")
    rec = dict(tag=tag, seed=int(seed), success=bool(success), steps=steps,
               max_lift=round(max_lift, 4), max_hold=int(max_hold),
               mean_est_err=round(float(np.mean(curves["est_err"])), 4),
               first_est_err=round(curves["est_err"][0], 4),
               final_est_err=round(curves["est_err"][-1], 4),
               mode=mode, n_frames=len(frames))
    return rec, curves, first_chunk


def pixel_attribution(model, norm, device, img, st_raw, grid=8):
    """8x8 块扰动：把该块替换成全图均值色，量测输出动作块前 6 维的 L1 变化。"""
    st_n = (st_raw - norm["state_mean"]) / norm["state_std"]
    with torch.no_grad():
        base = model.predict(img, st_n, device)[:, :6]
    heat = np.zeros((grid, grid), dtype=np.float64)
    mean_color = img.reshape(-1, 3).mean(axis=0).astype(np.uint8)
    cell = CAM_SIZE // grid
    for i in range(grid):
        for j in range(grid):
            x = img.copy()
            x[i * cell:(i + 1) * cell, j * cell:(j + 1) * cell] = mean_color
            with torch.no_grad():
                q = model.predict(x, st_n, device)[:, :6]
            heat[i, j] = float(np.mean(np.abs(q - base)))
    return heat, float(base.mean()), float(base.std())


def draw_card(ax, rec, curves, frame_paths):
    """整张卡使用 axes 局部坐标 0..1：上半 3 帧，下半曲线（inset 用相对比例）。"""
    ax.set_axis_off()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ok = bool(rec["success"])
    # v3.8: 标题分三层（主标题 / 量化副标题 / 右上状态徽章），不再一行塞满
    ax.set_title(f"Sample {rec['seed']}  ·  training seed {rec['tag'].split('_')[-1]}",
                 fontsize=12, fontweight="bold", pad=6, loc="left",
                 color=C["ink"])
    ax.text(1, 1.005, "SUCCESS" if ok else "FAIL", transform=ax.transAxes,
            fontsize=10.5, fontweight="bold", va="bottom", ha="right",
            color=C["teal"] if ok else C["red"])
    # 帧图本身自带渲染器状态条文字，不再叠加 frame N 标签，避免双重文字
    for k, fp in enumerate(frame_paths[:3]):
        if not os.path.exists(fp):
            continue
        im = Image.open(fp)
        x0 = k * 0.335
        ax.imshow(im, extent=(x0, x0 + 0.32, 0.42, 0.97), aspect="auto")
    # 每张卡只留一行短量化信息；颜色含义统一放整图底部，避免文字溢出到相邻卡
    ax.text(0.0, 0.385,
            f"{rec['steps']} steps   ·   max lift {rec['max_lift']:.3f} m",
            fontsize=9.5, color=C["ink"], fontweight="bold")
    t = np.asarray(curves["t"])
    ax2 = ax.inset_axes([0.03, 0.02, 0.94, 0.33])
    l1, = ax2.plot(t, curves["lift"], color=C["blue"], lw=2.0, label="cube lift")
    l2 = ax2.axhline(LIFT_MARGIN, color=C["red"], ls="--", lw=1.2,
                     label="0.10 m threshold")
    l3, = ax2.plot(t, curves["gdist"], color=C["slate"], lw=1.2,
                   label="grasp dist")
    ax2.set_xlim(0, max(int(t[-1]), 1))
    ax2.set_ylim(0, max(0.20, max(curves["lift"]) * 1.15))
    ax2.set_ylabel("lift / dist (m)", fontsize=8.5)
    ax2.set_xlabel("control step", fontsize=8.5)
    ax2.tick_params(labelsize=7.5)
    ax2.grid(color=C["grid"], lw=.7)
    ax3 = ax2.twinx()
    l4, = ax3.plot(t, curves["est_err"], color=C["teal"], lw=1.4,
                   alpha=.9, label="goal est. err")
    ax3.set_ylim(0, max(0.05, max(curves["est_err"]) * 1.15))
    ax3.set_ylabel("est err (m)", fontsize=8.5, color=C["teal"])
    ax3.tick_params(labelsize=7.5, colors=C["teal"])
    ax2.legend(handles=[l1, l2, l3, l4], fontsize=8, ncol=4,
               loc="upper left", frameon=False)


def make_figures(records, all_curves, attrib, seeds):
    """只用已落盘的帧与曲线重绘两张图；--redraw-only 时不必重跑 rollout。"""
    import glob as _glob
    fig, axes = plt.subplots(2, 2, figsize=(15.6, 9.4), facecolor="white")
    combos = [(s, t) for s, t in
              [(9004, "1111"), (9004, "3333"), (9000, "1111"), (9011, "3333")]
              if s in seeds]
    while len(combos) < 4:
        combos.append((seeds[0], "2222"))
    for ax, (sd, ts) in zip(axes.ravel(), combos[:4]):
        tag = f"s{sd}_{ts}"
        rec = next((r for r in records if r["tag"] == tag), None)
        if rec is None or tag not in all_curves:
            continue
        fps = sorted(_glob.glob(os.path.join(SAMPLE_DIR, f"{tag}_f*.png")))
        draw_card(ax, rec, all_curves[tag], fps)
    fig.text(0.035, 0.972, "PJ7 · PER-SAMPLE EVIDENCE", fontsize=9,
             color=C["blue"], fontweight="bold", va="top")
    fig.text(0.035, 0.938, "One initial state, two outcomes",
             fontsize=16, fontweight="bold", color=C["ink"], va="top")
    fig.text(0.965, 0.945,
             "same test state 9004  ·  different training seeds  ·  "
             "real 504×504 agentview frames",
             fontsize=9.5, color=C["sub"], ha="right", va="top")
    fig.text(0.5, 0.018,
             "Real 504×504 MuJoCo agentview frames   ·   red = cube, "
             "yellow = end-effector, cyan = policy-estimated goal, "
             "white = ground truth (diagnostic only, never fed to the policy)",
             ha="center", fontsize=9, color=C["sub"])
    fig.subplots_adjust(left=0.035, right=0.985, top=0.858, bottom=0.065,
                        wspace=0.12, hspace=0.32)
    FS.save(fig, os.path.join(REPORT_DIR, "fig_v3_sample_cards.png"), pad=0.10)

    keys = list(attrib.keys())
    if keys:
        fig, axes = plt.subplots(1, len(keys), figsize=(5.4 * len(keys), 4.8),
                                 facecolor="white")
        if len(keys) == 1:
            axes = [axes]
        for ax, k in zip(axes, keys):
            heat = np.asarray(attrib[k]["heat"])
            ax.imshow(heat, cmap="magma", interpolation="nearest")
            ax.grid(False)          # 全局 rcParams 开了网格，热力图必须关掉
            # 条件名放 x 轴标签里：子图标题会与 figure 级主/副标题抢空间
            ax.set_xlabel(f"{k}   ·   image x block (8 × 8)", fontsize=9.5)
            ax.set_ylabel("image y block", fontsize=9.5)
            thr = float(heat.max()) * 0.10
            for i in range(8):
                for j in range(8):
                    if heat[i, j] <= thr:
                        continue        # 不再铺满 64 个 "0.000"
                    ax.text(j, i, f"{heat[i, j]:.3f}", ha="center", va="center",
                            fontsize=8, fontweight="bold", color="white"
                            if heat[i, j] < heat.max() * .6 else "black")
            cb = plt.colorbar(ax.images[0], ax=ax, fraction=.046)
            cb.ax.tick_params(labelsize=8)
        fig.text(0.012, 0.975, "PJ7 · PIXEL ATTRIBUTION", fontsize=9,
                 color=C["blue"], fontweight="bold", va="top")
        fig.text(0.5, 0.955, "Where does the policy actually look?",
                 fontsize=15, fontweight="bold", color=C["ink"],
                 ha="center", va="top")
        fig.text(0.5, 0.918,
                 "8 × 8 block-mask perturbation of the first frame; "
                 "larger |Δ action| = more sensitive  (only non-negligible cells labelled)",
                 fontsize=9.5, color=C["sub"], ha="center", va="top")
        fig.subplots_adjust(left=0.07, right=0.94, top=0.865, bottom=0.14,
                            wspace=0.28)
        FS.save(fig, os.path.join(REPORT_DIR, "fig_v3_pixel_attribution.png"),
                pad=0.10)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="*", type=int, default=[9004, 9000, 9011])
    ap.add_argument("--redraw-only", action="store_true",
                    help="只从已有 sample_cards.json + samples/*.png 重绘，不重跑 rollout")
    ap.add_argument("--ckpts", nargs="*", default=None)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--out-prefix", default="sample_cards")
    args = ap.parse_args()

    os.makedirs(SAMPLE_DIR, exist_ok=True)
    os.makedirs(REPORT_DIR, exist_ok=True)
    if args.redraw_only:
        with open(os.path.join(EVAL_DIR, "sample_cards.json"), encoding="utf-8") as f:
            d = json.load(f)
        make_figures(d["records"], d["curves"], d["attribution"], args.seeds)
        print("[cards] redraw-only: fig_v3_sample_cards.png / "
              "fig_v3_pixel_attribution.png", flush=True)
        return
    device = torch.device(args.device if torch.cuda.is_available() else "cpu")
    ckpts = args.ckpts or [
        os.path.join(ACT_DIR, f"act_call_n50_seed{s}.pt") for s in (1111, 2222, 3333)]
    env = make_env()
    models = []
    for p in ckpts:
        m, n, ck = _eval.load_model(p, device)
        models.append((os.path.basename(p).replace(".pt", ""), m, n,
                       ck["config"].get("mode", "call")))
        print(f"[cards] loaded {p}", flush=True)

    # 每个样本 3 个训练种子都跑一遍：可对齐比较「同一初态，策略不同会怎样」
    records, all_curves, chunks = [], {}, {}
    t0 = time.time()
    for sd in args.seeds:
        for name, m, n, mode in models:
            tag = f"s{sd}_{name.split('seed')[-1]}"
            rec, cur, ch = run_one(env, m, n, device, sd, mode, tag)
            records.append(rec)
            all_curves[tag] = cur
            chunks[tag] = ch
            print(f"[cards] seed={sd} {tag} {'OK' if rec['success'] else 'FAIL'} "
                  f"steps={rec['steps']} lift={rec['max_lift']:.3f} "
                  f"est_err0={rec['first_est_err']:.3f}", flush=True)
    env.close()

    # ---- 跨种子首帧动作块分歧（同一初态，只有训练种子不同） ----
    dis = {}
    for sd in args.seeds:
        cs = [chunks[f"s{sd}_1111"], chunks[f"s{sd}_2222"], chunks[f"s{sd}_3333"]]
        dis[str(sd)] = dict(
            mean_pair_l1=float(np.mean([
                np.mean(np.abs(cs[i][:, :6] - cs[j][:, :6]))
                for i in range(3) for j in range(i + 1, 3)])),
            pair_l1=[float(np.mean(np.abs(cs[i][:, :6] - cs[j][:, :6])))
                     for i in range(3) for j in range(i + 1, 3)],
            grip_sign=[int(np.sign(c[:, 6].mean())) for c in cs])

    # ---- 像素级动作敏感性归因（首帧，2 个样本 × 最好/最差种子） ----
    attrib = {}
    env2 = make_env()
    for sd in args.seeds[:2]:
        for tseed, name, m, n, mode in [(1111, models[0][0], models[0][1],
                                        models[0][2], models[0][3])]:
            set_seed(env2, sd)
            obs = env2.reset()
            reset_all_trackers()
            img = get_image(obs)
            st = get_state_by_mode(obs, mode)
            heat, bm, bs = pixel_attribution(m, n, device, img, st)
            key = f"seed{sd}_train{tseed}"
            mask = np.ones((8, 8), dtype=bool)
            mask[3:6, 3:6] = False
            attrib[key] = dict(heat=heat.tolist(), base_mean=bm, base_std=bs,
                               center_sens=float(heat[3:6, 3:6].mean()),
                               other_sens=float(heat[mask].mean()))
            np.save(os.path.join(SAMPLE_DIR, f"heat_{key}.npy"), heat)
            # 保存首帧原图（放大）
            Image.fromarray(np.ascontiguousarray(img)).convert("RGB").resize(
                (CAM_SIZE * SCALE, CAM_SIZE * SCALE), Image.NEAREST).save(
                os.path.join(SAMPLE_DIR, f"firstframe_seed{sd}.png"))
    env2.close()

    make_figures(records, all_curves, attrib, args.seeds)

    out = dict(config=dict(seeds=args.seeds, ckpts=[os.path.basename(p) for p in ckpts],
                           replan_every=1, max_steps=MAX_STEPS,
                           note="frames and curves come from real closed-loop rollouts; "
                                "ground-truth cube_pos is used only for diagnostic overlay"),
               records=records, curves=all_curves, disagreement=dis,
               attribution=attrib, elapsed_sec=time.time() - t0)
    with open(os.path.join(EVAL_DIR, f"{args.out_prefix}.json"), "w",
              encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("[cards] wrote fig_v3_sample_cards.png / fig_v3_pixel_attribution.png / "
          f"{args.out_prefix}.json / {len(os.listdir(SAMPLE_DIR))} sample PNGs", flush=True)


if __name__ == "__main__":
    main()
