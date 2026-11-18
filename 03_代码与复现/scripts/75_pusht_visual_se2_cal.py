"""75 · Offline SE(2) calibration of the VISION state estimator (DEV only).

53's second-moment centroid is the T's AREA centroid, while gym_pusht's
block.position is the CoG (center_of_gravity=(0,45)) WORLD position.  52
measured a ~45 px systematic centroid error but never modelled it.  A
counterfactual branch built from the raw centroid therefore starts from a
different physical state and cannot be disambiguated by the scalar reward.

This script fits, on DEV states only (15000..15239, already declared as DEV):

    theta = phi + b            (b is a fixed, mod-pi principal-axis bias)
    p_cog = c_vis + R(theta) * d    (d is a fixed body-frame offset)

and measures how well the third moment (skew) resolves the remaining mod-pi
orientation ambiguity.  Ground-truth poses are used HERE, offline, for
calibration only; the resulting constants are frozen to a JSON file and the
online policy 74 never reads live simulator state.
"""
import os
import json
import argparse

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import cv2
import gymnasium as gym
import gym_pusht

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v311_visual_se2_cal.json")
SCALE = 512.0 / 96.0
CAL_SEEDS = list(range(15000, 15240))


def tee_mask(im):
    r, g, b = (im[..., i].astype(int) for i in range(3))
    chroma = np.maximum.reduce([r, g, b]) - np.minimum.reduce([r, g, b])
    bluish = (b > r + 12) & (b > g + 5) & (r > 70) & (r < 220)
    grayish = (chroma <= 20) & (r > 95) & (r < 215)
    green = (g > r + 25) & (g > b + 25)
    blue = (b > r + 45) & (b > g + 25)
    m = ((bluish | grayish) & ~green & ~blue).astype(np.uint8)
    return cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))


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
    skew = float(mm["mu30"] + mm["mu12"])
    return cx, cy, float(phi), skew, int(st[i, cv2.CC_STAT_AREA])


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def rot(th):
    return np.array([[np.cos(th), -np.sin(th)],
                     [np.sin(th), np.cos(th)]])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    rng = np.random.default_rng(20261106)
    recs = []
    for k, sd in enumerate(CAL_SEEDS):
        env.reset(seed=int(sd))
        u = env.unwrapped
        x = float(rng.uniform(110, 400))
        y = float(rng.uniform(110, 400))
        th = float(rng.uniform(-np.pi, np.pi))
        ax = float(rng.uniform(20, 490))
        ay = float(rng.uniform(20, 490))
        u._set_state(np.array([ax, ay, x, y, th], np.float64))
        im = np.asarray(u.get_obs()["pixels"], np.uint8)
        vp = visual_pose(im)
        if vp is None:
            continue
        cx, cy, phi, skew, area = vp
        # _set_state uses the legacy angle-after-position order, so read
        # the ACTUAL resulting CoG position rather than the requested one.
        px, py, pt = (float(u.block.position.x), float(u.block.position.y),
                      float(u.block.angle))
        d_bias = wrap(2 * (pt - phi)) / 2.0        # mod-pi bias
        off = rot(-pt) @ (np.array([px, py]) - np.array([cx, cy]))
        recs.append(dict(seed=int(sd), x=px, y=py, th=pt, cx=cx, cy=cy,
                         phi=phi, skew=skew, area=area,
                         bias_mod_pi=d_bias, off_x=float(off[0]),
                         off_y=float(off[1]),
                         raw_pos_err=float(np.hypot(cx - px, cy - py))))
    env.close()
    bias = float(np.median([r["bias_mod_pi"] for r in recs]))
    d = np.array([float(np.median([r["off_x"] for r in recs])),
                  float(np.median([r["off_y"] for r in recs]))])
    # residual after applying the fitted model
    resid = []
    for r in recs:
        th_hat = r["phi"] + bias
        p_hat = np.array([r["cx"], r["cy"]]) + rot(th_hat) @ d
        resid.append(float(np.linalg.norm(p_hat - np.array([r["x"], r["y"]]))))
    # skew resolves the pi ambiguity? compare sign(skew) with the sign of
    # sin(2*(theta_true - phi)) which flips under a pi rotation of the T.
    agree = 0
    for r in recs:
        s = np.sign(r["skew"])
        ref = np.sign(np.sin(2 * (r["th"] - r["phi"])))
        agree += int(s == ref and s != 0)
    out = dict(
        version="v3.11", script="scripts/75_pusht_visual_se2_cal.py",
        kind="offline DEV-only calibration; zero policy evaluation",
        n_valid=len(recs), calibration_seeds=[CAL_SEEDS[0], CAL_SEEDS[-1]],
        model=dict(theta_bias_mod_pi_rad=round(bias, 6),
                   cog_offset_body_frame=[round(float(d[0]), 3),
                                          round(float(d[1]), 3)],
                   form="theta = phi + bias (+ 0 or pi by reward "
                        "disambiguation); p_cog = c_vis + R(theta)*d"),
        raw_centroid_error_px=dict(
            median=round(float(np.median([r["raw_pos_err"] for r in recs])), 2)),
        residual_centroid_error_px=dict(
            median=round(float(np.median(resid)), 2),
            p90=round(float(np.percentile(resid, 90)), 2)),
        skew_pi_disambiguation_accuracy=round(agree / max(1, len(recs)), 4),
        bias_mod_pi_median_abs=round(float(np.median(
            [abs(r["bias_mod_pi"]) for r in recs])), 4),
        honesty="Ground truth is used ONLY here, offline, on DEV states. "
                "The frozen constants are the only thing passed to 74; the "
                "online policy never reads env.unwrapped.block.",
        records=recs)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("[cal] n_valid", out["n_valid"], "bias", round(bias, 4),
          "d", np.round(d, 2), "raw err",
          out["raw_centroid_error_px"]["median"], "-> residual",
          out["residual_centroid_error_px"]["median"],
          "skew acc", out["skew_pi_disambiguation_accuracy"], flush=True)
    print("[cal] wrote", args.out, flush=True)


if __name__ == "__main__":
    main()
