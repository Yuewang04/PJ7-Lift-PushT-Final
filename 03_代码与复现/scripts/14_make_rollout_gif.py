"""生成 Pre 演示用的闭环 rollout GIF: 纯视觉 VGE-3D 成功 vs ACT 基线失败。

同一固定初态 seed 9000, 每 4 步取一帧, 左右并排也可单独输出。
"""
import os
import sys
import traceback

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np
import torch
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)
from common import (make_env, set_seed, get_image, get_state_by_mode,
                    reset_vis_tracker, is_success, cube_lift, ACT_DIR, REPORT_DIR,
                    CHUNK_LEN)
from act_model import ACT

SEED = 9000
MAX_STEPS = 140


def rollout(env, ckpt_path, mode, replan, label):
    # 复用同一个 env 实例: 同进程反复 create/destroy robosuite 环境会让
    # 第二个 EGL offscreen 上下文读到未初始化缓冲区(渲染条纹)。
    set_seed(env, SEED)
    obs = env.reset()
    reset_vis_tracker()
    cube0_z = float(np.asarray(obs["cube_pos"])[2])
    ck = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    cfg = ck["config"]
    model = ACT(cfg["state_dim"], cfg["act_dim"], chunk_len=cfg["chunk_len"])
    model.load_state_dict(ck["model"])
    model.eval()
    norm = {k: np.asarray(v, np.float32) for k, v in ck["norm"].items()}
    pred, hold, raw = None, 0, []
    ok = False
    for t in range(MAX_STEPS):
        img = get_image(obs)
        if t % 4 == 0:
            # robosuite 每步复用同一个相机 buffer: 必须立即深拷贝,
            # 否则后续 step 会覆盖已保存帧, 出现条纹/串帧。
            raw.append(np.array(img, dtype=np.uint8, copy=True))
        st = get_state_by_mode(obs, mode)
        if t % replan == 0:
            st_n = (st - norm["state_mean"]) / norm["state_std"]
            pred = model.predict(img, st_n, torch.device("cpu"))
        a = pred[t % replan] * norm["act_std"] + norm["act_mean"]
        a = np.asarray(a, np.float32)
        a[:6] = np.clip(a[:6], -1.0, 1.0)
        a[6] = np.clip(a[6], -1.0, 1.0)
        obs, _, _, _ = env.step(a)
        ok, hold = is_success(obs, cube0_z, hold)
        if ok:
            break
    frames = [Image.fromarray(np.ascontiguousarray(x)).resize((252, 252)) for x in raw]
    print(f"  {label}: success={ok} steps={t+1} max_lift={cube_lift(obs, cube0_z):+.3f} "
          f"frames={len(frames)}", flush=True)
    return frames, ok, t + 1


def save_gif(frames, path):
    if not frames:
        return
    frames[0].save(path, save_all=True, append_images=frames[1:],
                   duration=140, loop=0, optimize=False)
    print("  ->", path, os.path.getsize(path) // 1024, "KiB", flush=True)


def main():
    os.makedirs(REPORT_DIR, exist_ok=True)
    jobs = [
        (os.path.join(ACT_DIR, "act_v3d_n50_seed1111.pt"), "vis3d", 1,
         "VGE-3D (pure vision), replan=1"),
        (os.path.join(ACT_DIR, "act_n50_seed1111.pt"), "base", CHUNK_LEN,
         "ACT baseline (RGB only)"),
    ]
    outs = []
    env = make_env()
    for p, mode, rp, label in jobs:
        if not os.path.exists(p):
            print("  skip (missing ckpt):", p, flush=True)
            continue
        fr, ok, steps = rollout(env, p, mode, rp, label)
        out = os.path.join(REPORT_DIR,
                           "rollout_vge3d_success.gif" if mode == "vis3d"
                           else "rollout_baseline_fail.gif")
        save_gif(fr, out)
        outs.append((out, fr, label))
    # 左右并排对比 (取相同帧数)
    if len(outs) == 2:
        a, b = outs[0][1], outs[1][1]
        n = min(len(a), len(b))
        sheet = []
        for i in range(n):
            im = Image.new("RGB", (504, 272), "white")
            im.paste(a[i], (0, 20))
            im.paste(b[i], (252, 20))
            sheet.append(im)
        p = os.path.join(REPORT_DIR, "rollout_comparison.gif")
        save_gif(sheet, p)
        # 静态首/中/末三联图
        idx = [0, n // 2, n - 1]
        triples = []
        for i in idx:
            im = Image.new("RGB", (504, 252), "white")
            im.paste(a[i], (0, 0))
            im.paste(b[i], (252, 0))
            triples.append(im)
        W = Image.new("RGB", (504 * 3, 252), "white")
        for j, im in enumerate(triples):
            W.paste(im, (504 * j, 0))
        W.save(os.path.join(REPORT_DIR, "rollout_comparison_sheet.png"))
        print("  -> comparison sheet saved", flush=True)
    env.close()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
