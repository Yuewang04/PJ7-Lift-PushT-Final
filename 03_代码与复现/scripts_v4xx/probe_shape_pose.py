"""同 seed 下不同形状的初态位姿探针。

用法: python probe_shape_pose.py --shape cube --seed 72000
打印物体初始位置与四元数，用于核对「同 seed 单变量对照」是否真的同初态。
"""
import argparse
import numpy as np

from ext_lift_shape_env import make_shape
from common import set_seed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shape", default="cube")
    ap.add_argument("--seed", type=int, default=72000)
    a = ap.parse_args()

    env = make_shape(a.shape)
    set_seed(env, a.seed)
    env.reset()
    pos = env.sim.data.body_xpos[env.cube_body_id]
    quat = env.sim.data.body_xquat[env.cube_body_id]
    print(f"{a.shape} seed={a.seed} pos=({pos[0]:.6f},{pos[1]:.6f},{pos[2]:.6f}) "
          f"quat=({quat[0]:.6f},{quat[1]:.6f},{quat[2]:.6f},{quat[3]:.6f})")
    env.close()


if __name__ == "__main__":
    main()
