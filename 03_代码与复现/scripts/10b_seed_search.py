"""检查 LeRobot pusht 示范初态能否用 gym-pusht 的 reset(seed) 复现。

若能复现, 就可以把 parquet 里的 action 序列在环境里回放并渲染出图像,
无需下载被限流的 mp4; 若不能, 则改走自采示范路线 (如实记录)。
"""
import os
import sys
import traceback

import numpy as np
import pyarrow.parquet as pq
import gymnasium as gym
import gym_pusht

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "06_pusht", "data")


def main():
    t = pq.read_table(os.path.join(DATA, "pusht.parquet"))
    st = np.asarray(t["observation.state"].to_pylist(), dtype=np.float32)
    ep = np.asarray(t["episode_index"].to_pylist(), dtype=np.int32)
    first = {}
    for i, row in enumerate(st):
        first.setdefault(int(ep[i]), row)
    targets = [first[i] for i in sorted(first)[:5]]
    print("first-5 episode initial agent pos:", [x.tolist() for x in targets], flush=True)

    env = gym.make("gym_pusht/PushT-v0", obs_type="state", render_mode="rgb_array")
    found = {}
    for seed in range(0, 6000):
        o, _ = env.reset(seed=seed)
        a = np.asarray(o)[:2]
        for j, tgt in enumerate(targets):
            if j not in found and np.linalg.norm(a - tgt) < 0.6:
                found[j] = seed
        if len(found) == len(targets):
            break
    print("matched (episode_idx -> env seed):", found, flush=True)

    # 验证回放: 用找到的 seed reset, 执行 parquet 的 action, 比较 agent 轨迹
    if 0 in found:
        rows = np.where(ep == 0)[0]
        acts = np.asarray(t["action"].to_pylist(), dtype=np.float32)[rows]
        o, _ = env.reset(seed=found[0])
        errs = []
        for k in range(min(12, len(acts))):
            errs.append(float(np.linalg.norm(np.asarray(o)[:2] - st[rows[k]])))
            o, _, _, _, _ = env.step(acts[k])
        print("replay first-12 agent state err:", [round(x, 2) for x in errs], flush=True)
        print("replay mean err:", round(float(np.mean(errs)), 3), flush=True)
    env.close()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
