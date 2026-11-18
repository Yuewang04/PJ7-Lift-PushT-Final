"""探针: 验证 LeRobot pusht v3 视频能否解码、与 parquet 是否逐帧对齐。"""
import os
import sys
import json
import traceback

import numpy as np
import pyarrow.parquet as pq
import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "06_pusht", "data")


def main():
    t = pq.read_table(os.path.join(DATA, "pusht.parquet"))
    st = np.asarray(t["observation.state"].to_pylist(), dtype=np.float32)
    ac = np.asarray(t["action"].to_pylist(), dtype=np.float32)
    ep = np.asarray(t["episode_index"].to_pylist(), dtype=np.int32)
    rew = np.asarray(t["next.reward"].to_pylist(), dtype=np.float32)
    succ = np.asarray(t["next.success"].to_pylist(), dtype=np.int8)
    print("parquet rows", len(ep), "states", st.shape, "actions", ac.shape)
    print("episodes", len(np.unique(ep)), "ep0 len", int((ep == 0).sum()))
    print("action range", ac.min(0).tolist(), ac.max(0).tolist())
    print("state range", st.min(0).tolist(), st.max(0).tolist())
    print("reward range", float(rew.min()), float(rew.max()), "success frames", int(succ.sum()))
    lens = [int((ep == i).sum()) for i in np.unique(ep)]
    print("episode len min/mean/max", min(lens), round(float(np.mean(lens)), 1), max(lens))

    path = os.path.join(DATA, "pusht_real.mp4")
    cap = cv2.VideoCapture(path)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    print("video opened", cap.isOpened(), "frames", n, "fps", fps,
          "size", cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    ok, fr = cap.read()
    print("first frame", ok, None if fr is None else fr.shape)
    if ok:
        cv2.imwrite(os.path.join(DATA, "frame0.png"), fr)
    # 顺序读全部帧, 检查数量是否等于 parquet 行数
    cnt = 1 if ok else 0
    while True:
        ok2, _ = cap.read()
        if not ok2:
            break
        cnt += 1
    cap.release()
    print("decoded frames", cnt, "match parquet", cnt == len(ep))
    print("av1 decodable:", cnt > 0)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
