"""v3 Pre 演示件: 同一固定初态下, v3-c 抓取锁存成功 vs v2 VGE-3D 失败的 rollout。

自动从实际评测 JSON 里挑一个「v3 成功 且 v2 失败」的初态, 不手工挑 episode。
帧在渲染当步立即深拷贝 (robosuite 复用相机 buffer, 否则会串帧/条纹)。
"""
import os
import sys
import json
import traceback

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np
import torch
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (make_env, set_seed, get_image, get_state_by_mode, reset_all_trackers,
                    is_success, MAX_STEPS, ACT_DIR, EVAL_DIR, REPORT_DIR)
from importlib.machinery import SourceFileLoader

_eval = SourceFileLoader("eval_mod", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "03_eval_act.py")).load_module()


def J(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def pick_seed():
    v3 = J(os.path.join(EVAL_DIR, "eval_v3_variants.json"))
    v2 = J(os.path.join(EVAL_DIR, "eval_summary.json"))
    s3 = {int(r["seed"]): bool(r["success"]) for r in v3.get("rollouts", [])
          if r.get("method") == "ACT_call_n50_r1"}
    s2 = {int(r["seed"]): bool(r["success"]) for r in v2.get("rollouts", [])
          if r.get("method") == "ACT_v3d_n50_r1"}
    cand = sorted(s for s in s3 if s3[s] and not s2.get(s, False))
    return (cand[0] if cand else 9000), len(cand)


def rollout(env, model, norm, device, seed, mode, replan=1):
    set_seed(env, seed)
    obs = env.reset()
    reset_all_trackers()
    cube0_z = float(np.asarray(obs["cube_pos"])[2])
    hold = 0
    raw = []
    pred = None
    ok = False
    steps = 0
    for t in range(MAX_STEPS):
        img = get_image(obs)
        raw.append(np.array(img, dtype=np.uint8, copy=True))   # 必须深拷贝
        st = get_state_by_mode(obs, mode)
        st_n = (st - norm["state_mean"]) / norm["state_std"]
        if t % replan == 0:
            pred = model.predict(img, st_n, device)
        a = np.asarray(pred[t % replan] * norm["act_std"] + norm["act_mean"], np.float32)
        a[:6] = np.clip(a[:6], -1.0, 1.0)
        a[6] = np.clip(a[6], -1.0, 1.0)
        obs, _, _, _ = env.step(a)
        steps = t + 1
        ok, hold = is_success(obs, cube0_z, hold)
        if ok:
            break
    return raw, bool(ok), steps


def conv(frames, step=2, size=252):
    return [Image.fromarray(np.ascontiguousarray(f)).resize((size, size))
            for f in frames[::step]]


def main():
    os.makedirs(REPORT_DIR, exist_ok=True)
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    seed, ncand = pick_seed()
    print(f"[gif v3] seed={seed} (v3-success & v2-fail candidates={ncand})", flush=True)
    env = make_env()
    outs = {}
    for tag, ck, mode in [("v3", os.path.join(ACT_DIR, "act_call_n50_seed1111.pt"), "call"),
                          ("v2", os.path.join(ACT_DIR, "act_v3d_n50_seed1111.pt"), "vis3d")]:
        m, n, _ = _eval.load_model(ck, device)
        raw, ok, steps = rollout(env, m, n, device, seed, mode)
        outs[tag] = dict(frames=conv(raw), ok=ok, steps=steps)
        print(f"  {tag}: success={ok} steps={steps} frames={len(outs[tag]['frames'])}", flush=True)
        ims = outs[tag]["frames"]
        ims[0].save(os.path.join(REPORT_DIR, f"rollout_{tag}_seed{seed}.gif"),
                    save_all=True, append_images=ims[1:], duration=90, loop=0)
    env.close()

    a, b = outs["v3"]["frames"], outs["v2"]["frames"]
    n = max(len(a), len(b))
    paired = []
    for i in range(n):
        fa, fb = a[min(i, len(a) - 1)], b[min(i, len(b) - 1)]
        canvas = Image.new("RGB", (504, 278), "white")
        canvas.paste(fa, (0, 26))
        canvas.paste(fb, (252, 26))
        from PIL import ImageDraw
        d = ImageDraw.Draw(canvas)
        d.text((8, 6), f"v3 VGE-Cal + latch  (success={outs['v3']['ok']}, {outs['v3']['steps']} steps)",
               fill=(20, 120, 70))
        d.text((260, 6), f"v2 VGE-3D  (success={outs['v2']['ok']}, {outs['v2']['steps']} steps)",
               fill=(150, 60, 50))
        paired.append(canvas)
    paired[0].save(os.path.join(REPORT_DIR, f"rollout_v3_comparison_seed{seed}.gif"),
                   save_all=True, append_images=paired[1:], duration=90, loop=0)

    # 静态拼版: 6 个时间点, 两行
    idx = [int(i * (n - 1) / 5) for i in range(6)]
    sheet = Image.new("RGB", (252 * 6, 252 * 2 + 40), "white")
    for j, i in enumerate(idx):
        sheet.paste(a[min(i, len(a) - 1)], (252 * j, 20))
        sheet.paste(b[min(i, len(b) - 1)], (252 * j, 272 + 20))
    from PIL import ImageDraw
    d = ImageDraw.Draw(sheet)
    d.text((8, 4), "v3 VGE-Cal + grasp latch", fill=(20, 120, 70))
    d.text((8, 276), "v2 VGE-3D static plane", fill=(150, 60, 50))
    sheet.save(os.path.join(REPORT_DIR, f"rollout_v3_sheet_seed{seed}.png"))
    print(f"[gif v3] wrote 3 gifs + sheet for seed {seed}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
