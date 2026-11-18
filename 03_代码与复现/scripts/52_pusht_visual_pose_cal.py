"""推 T 视觉位姿可观测性重审: 1.463 rad 是估计失败还是 90° 固定偏置?

v3.6 的 38_pusht_alignment_probe.py 报告「视觉位姿角度误差中位 1.463 rad」,
据此把瓶颈归到感知/接触动力学。但 1.463 ≈ pi/2 = 1.571, 更像坐标系偏置:
  * pose_guess() 用二阶矩给出的是**形状主轴相对图像 x 轴**的角度;
  * T 形的竖条在 block.angle=0 时沿 +y, 因此主轴角 ≈ block.angle + pi/2 (模 pi)。
若确实如此, 减去偏置后纯视觉角度误差可能很小, 则「视觉不可观测」结论不成立,
以视觉位姿驱动的**完全可部署**控制器就可行。

本脚本只读诊断: 随机设定 block 位姿, 渲染 96x96 图像, 从图像估位姿, 与真值比对。
"""
import os
import json
import numpy as np

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import cv2
import gymnasium as gym
import gym_pusht

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "visual_pose_cal.json")
SCALE = 512.0 / 96.0


def tee_mask(im):
    r, g, b = (im[..., i].astype(int) for i in range(3))
    chroma = np.maximum.reduce([r, g, b]) - np.minimum.reduce([r, g, b])
    bluish = (b > r + 12) & (b > g + 5) & (r > 70) & (r < 220)
    grayish = (chroma <= 20) & (r > 95) & (r < 215)
    green = (g > r + 25) & (g > b + 25)
    blue = (b > r + 45) & (b > g + 25)
    m = ((bluish | grayish) & ~green & ~blue).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    return m


def visual_pose(im):
    m = tee_mask(im)
    n, lab, st, cent = cv2.connectedComponentsWithStats(m, 8)
    if n < 2:
        return None
    i = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    mm = cv2.moments((lab == i).astype(np.uint8), binaryImage=True)
    if mm["m00"] < 20:
        return None
    cx = mm["m10"] / mm["m00"] * SCALE
    cy = mm["m01"] / mm["m00"] * SCALE
    phi = 0.5 * np.arctan2(2 * mm["mu11"], mm["mu20"] - mm["mu02"])
    # 三阶矩: 判断 T 横条在主轴哪一端, 用于解决 pi 歧义
    skew = float(mm["mu30"] + mm["mu12"])
    return cx, cy, float(phi), skew, int(st[i, cv2.CC_STAT_AREA])


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def main():
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    u = env.unwrapped
    recs = []
    rng = np.random.default_rng(20261106)
    for k in range(220):
        x = float(rng.uniform(110, 400))
        y = float(rng.uniform(110, 400))
        th = float(rng.uniform(-np.pi, np.pi))
        ax = float(rng.uniform(20, 490))
        ay = float(rng.uniform(20, 490))
        # 每次都走标准 reset 重建 pymunk space, 避免手写 body 造成状态污染
        env.reset(seed=10000 + k)
        u = env.unwrapped
        u._set_state(np.array([ax, ay, x, y, th], np.float64))
        obs = u.get_obs()
        im = np.asarray(obs["pixels"], np.uint8)
        vp = visual_pose(im)
        if vp is None:
            continue
        cx, cy, phi, skew, area = vp
        # 真值 (渲染是 680x680 再缩到 96x96, 坐标同为 [0,512])
        gx, gy, gt = x, y, th
        recs.append(dict(x=gx, y=gy, th=gt, cx=cx, cy=cy, phi=phi,
                         skew=skew, area=area,
                         pos_err=float(np.hypot(cx - gx, cy - gy)),
                         raw_dphi=float(wrap(phi - gt)),
                         dphi_90=float(wrap(phi - gt - np.pi / 2))))
    env.close()

    pos = np.array([r["pos_err"] for r in recs])
    raw = np.array([r["raw_dphi"] for r in recs])
    d90 = np.array([r["dphi_90"] for r in recs])
    # 模 pi 后的一致性 (主轴本身无方向, 只能确定到 mod pi)
    raw_mod = np.abs(wrap(raw * 2) / 2)
    d90_mod = np.abs(wrap(d90 * 2) / 2)
    out = dict(
        protocol="read-only visual pose observability re-audit; random simulated states",
        n_valid=len(recs),
        position_error_px=dict(median=round(float(np.median(pos)), 2),
                               mean=round(float(pos.mean()), 2),
                               p90=round(float(np.percentile(pos, 90)), 2)),
        raw_angle_offset_rad=dict(median=round(float(np.median(raw)), 4),
                                  median_abs=round(float(np.median(np.abs(raw))), 4),
                                  median_abs_mod_pi=round(float(np.median(raw_mod)), 4)),
        after_minus_pi2=dict(median=round(float(np.median(d90)), 4),
                             median_abs=round(float(np.median(np.abs(d90))), 4),
                             median_abs_mod_pi=round(float(np.median(d90_mod)), 4)),
        hypothesis="v3.6 angle error 1.463 rad is a fixed ~pi/2 coordinate bias, "
                   "not a failure of visual observability",
        records=recs,
    )
    with open(OUT, "w") as f:
        json.dump(out, f, indent=2)
    print("[pose] n_valid", out["n_valid"])
    print("[pose] position err", out["position_error_px"])
    print("[pose] raw angle", out["raw_angle_offset_rad"])
    print("[pose] minus pi/2", out["after_minus_pi2"])
    print("[pose] wrote", OUT, flush=True)


if __name__ == "__main__":
    main()
