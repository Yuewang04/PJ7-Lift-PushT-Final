"""诊断推 T 全失败: 训练图像(LeRobot mp4 抽帧)与评测环境渲染是否同分布。"""
import os
import sys
import traceback

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import h5py
import cv2
from PIL import Image
import gymnasium as gym
import gym_pusht

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "data")


def main():
    with h5py.File(os.path.join(PDIR, "pusht_demos.hdf5"), "r") as f:
        train = f["data/images"][0]
        tr_mean = float(f["data/images"][:200].mean())
    Image.fromarray(train).resize((288, 288)).save(os.path.join(OUT, "img_train.png"))

    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    obs, _ = env.reset(seed=10000)
    ev = np.asarray(obs["pixels"], dtype=np.uint8)
    Image.fromarray(ev).resize((288, 288)).save(os.path.join(OUT, "img_eval.png"))
    print("train", train.shape, train.dtype, "mean", float(train.mean()))
    print("eval ", ev.shape, ev.dtype, "mean", float(ev.mean()))
    print("train first-200 mean", tr_mean)
    print("abs diff mean (same shape?)",
          float(np.abs(train.astype(float) - ev.astype(float)).mean())
          if train.shape == ev.shape else "shape mismatch")
    # 检查是否只是上下翻转 / 通道顺序不同
    if train.shape == ev.shape:
        for name, cand in [("flipud", ev[::-1]), ("fliplr", ev[:, ::-1]),
                           ("BGR", ev[..., ::-1]), ("flipud+BGR", ev[::-1, ..., ::-1])]:
            print(f"  diff vs {name:12s}",
                  round(float(np.abs(train.astype(float) - cand.astype(float)).mean()), 2))
    # 目标轮廓/T 的颜色统计
    print("train corner rgb", train[0, 0].tolist(), "center", train[48, 48].tolist())
    print("eval  corner rgb", ev[0, 0].tolist(), "center", ev[48, 48].tolist())
    env.close()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
