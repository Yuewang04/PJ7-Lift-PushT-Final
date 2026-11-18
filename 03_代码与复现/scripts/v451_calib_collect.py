"""v451 标定采样。

只在**训练侧 seed 5000-5599** 上采样 (与 DEV / 测试集完全不相交):
每局 reset 首帧记录 分割中心 (u, v)、像素面积 a, 以及环境真值 cube_pos。
真值仅用于标定拟合, 推理时不读取任何物体状态。
"""
import json
import os
import sys
from multiprocessing import Pool

os.environ.setdefault("MUJOCO_GL", "egl")
for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS",
           "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import get_image, make_env, reset_all_trackers, segment_cube, set_seed  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "results", "v451", "v451_calib_samples.json")
SEEDS = list(range(5000, 5600))


def collect(chunk):
    env = make_env()
    rows, miss = [], 0
    for sd in chunk:
        set_seed(env, sd)
        obs = env.reset()
        reset_all_trackers()
        s = segment_cube(get_image(obs))
        if s is None:
            miss += 1
            continue
        p = np.asarray(obs["cube_pos"], dtype=np.float64)
        rows.append([int(sd), float(s[0]), float(s[1]), float(s[2]),
                     float(p[0]), float(p[1]), float(p[2])])
    env.close()
    return rows, miss


def main():
    chunks = [SEEDS[i::8] for i in range(8)]
    with Pool(8) as pool:
        res = pool.map(collect, chunks)
    rows = [r for rs, _ in res for r in rs]
    miss = sum(m for _, m in res)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(dict(seed_range=[SEEDS[0], SEEDS[-1]], n=len(rows), n_miss=miss,
                       columns=["seed", "u", "v", "area", "x", "y", "z"],
                       rows=rows), f)
    print(f"[done] samples={len(rows)} miss={miss} -> {OUT}")


if __name__ == "__main__":
    main()
