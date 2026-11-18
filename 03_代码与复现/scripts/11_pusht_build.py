"""把 LeRobot `lerobot/pusht` v3 官方人类遥操作示范转成 PJ7 同构 HDF5。

来源: hf-mirror.com/datasets/lerobot/pusht (公开数据集, 206 条 / 25650 帧 / 10 fps)
  - data/chunk-000/file-000.parquet : observation.state(2), action(2), next.reward(覆盖率)
  - videos/observation.image/chunk-000/file-000.mp4 : 96x96x3, 25650 帧, 与 parquet 逐行对齐

输出: 06_pusht/pusht_demos.hdf5
  data/images (N,96,96,3) uint8 / states (N,2) / actions (N,2) /
  episode_index (N,) / rewards (N,) ; attrs 记录 episode 边界与来源。
"""
import os
import sys
import json
import traceback

import numpy as np
import h5py
import cv2
import pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PDIR = os.path.join(ROOT, "06_pusht")
DATA = os.path.join(PDIR, "data")


def main():
    t = pq.read_table(os.path.join(DATA, "pusht.parquet"))
    states = np.asarray(t["observation.state"].to_pylist(), dtype=np.float32)
    actions = np.asarray(t["action"].to_pylist(), dtype=np.float32)
    ep = np.asarray(t["episode_index"].to_pylist(), dtype=np.int32)
    rew = np.asarray(t["next.reward"].to_pylist(), dtype=np.float32)
    n = len(ep)
    ep_ids, starts, lens = np.unique(ep, return_index=True, return_counts=True)
    print(f"parquet: {n} frames, {len(ep_ids)} episodes, "
          f"len min/mean/max {lens.min()}/{lens.mean():.1f}/{lens.max()}", flush=True)

    cap = cv2.VideoCapture(os.path.join(DATA, "pusht_real.mp4"))
    assert cap.isOpened(), "video not opened"
    out = os.path.join(PDIR, "pusht_demos.hdf5")
    with h5py.File(out, "w") as f:
        g = f.create_group("data")
        ds = g.create_dataset("images", shape=(n, 96, 96, 3), dtype=np.uint8,
                              compression="gzip", compression_opts=4,
                              chunks=(32, 96, 96, 3))
        i = 0
        while i < n:
            ok, fr = cap.read()
            if not ok:
                break
            ds[i] = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
            i += 1
            if i % 5000 == 0:
                print(f"  decoded {i}/{n}", flush=True)
        cap.release()
        assert i == n, f"video frames {i} != parquet rows {n}"
        g.create_dataset("states", data=states)
        g.create_dataset("actions", data=actions)
        g.create_dataset("episode_index", data=ep)
        g.create_dataset("rewards", data=rew)
        g.create_dataset("episode_start", data=starts.astype(np.int32))
        g.create_dataset("episode_len", data=lens.astype(np.int32))
        g.attrs["n_frames"] = n
        g.attrs["n_episodes"] = len(ep_ids)
        g.attrs["source"] = "LeRobot lerobot/pusht v3, hf-mirror.com, 2026-11-05"
        g.attrs["fps"] = 10
    meta = dict(n_frames=n, n_episodes=int(len(ep_ids)),
                episode_len=[int(x) for x in lens],
                action_min=actions.min(0).tolist(), action_max=actions.max(0).tolist(),
                reward_min=float(rew.min()), reward_max=float(rew.max()),
                final_reward_per_episode=[float(rew[s + L - 1]) for s, L in zip(starts, lens)],
                source="https://huggingface.co/datasets/lerobot/pusht (mirror: hf-mirror.com)")
    fr = meta["final_reward_per_episode"]
    meta["final_coverage_mean"] = float(np.mean(fr))
    meta["n_episodes_coverage_ge_090"] = int(np.sum(np.asarray(fr) >= 0.90))
    meta["n_episodes_coverage_ge_080"] = int(np.sum(np.asarray(fr) >= 0.80))
    with open(os.path.join(PDIR, "pusht_meta.json"), "w") as fp:
        json.dump(meta, fp, indent=2)
    print("=== done ===", out, os.path.getsize(out) // 1024, "KiB")
    print("final coverage mean", round(meta["final_coverage_mean"], 3),
          "eps>=0.90", meta["n_episodes_coverage_ge_090"],
          "eps>=0.80", meta["n_episodes_coverage_ge_080"], flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
