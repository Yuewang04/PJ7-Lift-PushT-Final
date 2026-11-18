#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.32 TIP: OFFLINE perception feasibility diagnostic.

READ-ONLY / ZERO EFFECT EVALUATION
----------------------------------
* Uses ONLY the four permanently-excluded calibration seeds 33000..33003.
* Ground-truth angle is read for an AFTER-THE-FACT accuracy measurement only.
  It never enters any controller, any reward, or any success/coverage number.
* No episode is rolled out, no success criterion is consulted, no policy
  parameter is tuned on an outcome.  This is a perception-representation
  feasibility check, exactly analogous to v3.30/v3.31 offline calibration.

Question: on the same 96x96 RGB frames, does a coarse-to-fine template-IoU
fit of the known T geometry (the representation used by the 97.2% vision
controller in arXiv:2608.18227) beat the frozen second-moment estimator
(75/97/110), and does it resolve the mod-pi branch without reward peeking?
"""
import os
import json
import math
import time
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import cv2
import gymnasium as gym
import gym_pusht

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
CAL_SEEDS = list(range(37000, 37004))
K = 72                      # 5-degree template grid
N_POSE = 24                 # random poses per calibration seed
SCALE = 512.0 / 96.0
BIAS = float(json.load(open(os.path.join(PDIR, "v311_visual_se2_cal.json"),
                            encoding="utf-8"))["model"]["theta_bias_mod_pi_rad"])


def tee_mask(im):
    """Byte-identical to the frozen 75 segmenter (copied, not imported: 75
    has top-level side effects when loaded as a module)."""
    r, g, b = (im[..., i].astype(int) for i in range(3))
    chroma = np.maximum.reduce([r, g, b]) - np.minimum.reduce([r, g, b])
    bluish = (b > r + 12) & (b > g + 5) & (r > 70) & (r < 220)
    grayish = (chroma <= 20) & (r > 95) & (r < 215)
    green = (g > r + 25) & (g > b + 25)
    blue = (b > r + 45) & (b > g + 25)
    m = ((bluish | grayish) & ~green & ~blue).astype(np.uint8)
    return cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))


def largest(mask):
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask, 8)
    if n < 2:
        return None, None
    i = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    mm = (lab == i).astype(np.uint8)
    mom = cv2.moments(mm, binaryImage=True)
    if mom["m00"] < 20:
        return None, None
    c = np.array([mom["m10"] / mom["m00"], mom["m01"] / mom["m00"]],
                 np.float64)
    return mm, c


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def historical_seeds():
    print("=== historical declared seed blocks ===")
    for fn in ["v330_agp_preregistration.json",
               "v331_pprs_preregistration.json"]:
        p = os.path.join(PDIR, fn)
        if not os.path.exists(p):
            print(fn, "MISSING")
            continue
        d = json.load(open(p, encoding="utf-8"))
        out = []

        def walk(node, path):
            if isinstance(node, dict):
                for k, v in node.items():
                    walk(v, path + "." + str(k))
            elif isinstance(node, list) and node and \
                    all(isinstance(x, int) for x in node):
                if len(node) >= 4:
                    out.append("%s=[%d..%d] n=%d" %
                               (path, min(node), max(node), len(node)))
        walk(d, "")
        print(fn, "|", "; ".join(out[:12]))


def build_templates(sim):
    """Pre-render K T-templates with the ENVIRONMENT'S OWN renderer and the
    FROZEN segmenter.  This is a one-time, episode-independent prior: the
    T polygon is task geometry, not live privileged state."""
    s = sim.unwrapped
    out = []
    for k in range(K):
        th = -math.pi + 2.0 * math.pi * k / K
        s._set_state(np.array([24.0, 24.0, 256.0, 256.0, th], np.float64))
        screen = s._draw()
        img = s._get_img(screen, 96, 96)
        mm, c = largest(tee_mask(img))
        if mm is None:
            continue
        out.append((mm, c, th))
    return out


def fit(templates, im):
    mm, c = largest(tee_mask(im))
    if mm is None:
        return None
    best = (-1.0, None, 0.0)
    for T, tc, th in templates:
        dx, dy = (c - tc)
        M = np.float32([[1, 0, dx], [0, 1, dy]])
        sh = cv2.warpAffine(T, M, (96, 96), flags=cv2.INTER_NEAREST,
                            borderValue=0)
        inter = int(np.count_nonzero(sh & mm))
        union = int(np.count_nonzero(sh | mm))
        iou = inter / float(max(union, 1))
        if iou > best[0]:
            best = (iou, th, 0.0)
    return best[0], best[1], mm, c


def main():
    historical_seeds()
    tpl_t0 = time.time()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    sim = gym.make("gym_pusht/PushT-v0", obs_type="state",
                   render_mode="rgb_array")
    sim.reset(seed=int(CAL_SEEDS[0]))       # instantiate agent / block
    templates = build_templates(sim)
    print("templates %d built in %.2fs" %
          (len(templates), time.time() - tpl_t0))
    u = env.unwrapped
    rng = np.random.default_rng(20261107)
    recs = []
    t_fit = 0.0
    for sd in CAL_SEEDS:
        env.reset(seed=int(sd))
        for _ in range(N_POSE):
            x = float(rng.uniform(110, 400))
            y = float(rng.uniform(110, 400))
            th = float(rng.uniform(-np.pi, np.pi))
            ax = float(rng.uniform(20, 490))
            ay = float(rng.uniform(20, 490))
            u._set_state(np.array([ax, ay, x, y, th], np.float64))
            im = np.asarray(u.get_obs()["pixels"], np.uint8)
            pt = float(u.block.angle)          # AFTER-THE-FACT diagnostic
            mm, c = largest(tee_mask(im))
            if mm is None:
                continue
            mom = cv2.moments(mm, binaryImage=True)
            phi = 0.5 * math.atan2(2 * mom["mu11"],
                                   mom["mu20"] - mom["mu02"])
            c0 = float(wrap(phi + BIAS))
            e_moment = abs(float(wrap(2.0 * (pt - c0)) / 2.0))
            t0 = time.time()
            f = fit(templates, im)
            t_fit += time.time() - t0
            if f is None:
                continue
            iou, th_hat, _, _ = f
            e_tpl = abs(float(wrap(pt - th_hat)))
            # mod-pi branch accuracy: which of {c0, c0+pi} is nearer truth
            d0 = abs(float(wrap(pt - c0)))
            d1 = abs(float(wrap(pt - wrap(c0 + np.pi))))
            true_branch = 0 if d0 <= d1 else 1
            tpl_branch = 0 if abs(float(wrap(th_hat - c0))) <= \
                abs(float(wrap(th_hat - wrap(c0 + np.pi)))) else 1
            recs.append(dict(seed=int(sd), e_moment=e_moment,
                             e_tpl=e_tpl, iou=iou,
                             branch_ok=int(true_branch == tpl_branch),
                             th_true=pt, th_tpl=th_hat, c0=c0))
    env.close()
    sim.close()

    def q(vals, p):
        return float(np.percentile(np.asarray(vals, np.float64), p))
    em = [r["e_moment"] for r in recs]
    et = [r["e_tpl"] for r in recs]
    io = [r["iou"] for r in recs]
    print("=== perception diagnostic (n=%d, ground truth OFFLINE ONLY) ===" %
          len(recs))
    print("moment |e| deg : median %.2f  p75 %.2f  p90 %.2f  mean %.2f" %
          (np.degrees(q(em, 50)), np.degrees(q(em, 75)),
           np.degrees(q(em, 90)), np.degrees(np.mean(em))))
    print("templ  |e| deg : median %.2f  p75 %.2f  p90 %.2f  mean %.2f" %
          (np.degrees(q(et, 50)), np.degrees(q(et, 75)),
           np.degrees(q(et, 90)), np.degrees(np.mean(et))))
    print("templ  IoU     : median %.4f  p10 %.4f" %
          (q(io, 50), q(io, 10)))
    print("pi-branch agreement : %d / %d = %.3f" %
          (sum(r["branch_ok"] for r in recs), len(recs),
           np.mean([r["branch_ok"] for r in recs])))
    print("per-frame fit cost : %.3f ms" % (1000.0 * t_fit / max(len(recs), 1)))
    out = dict(calibration_seeds=CAL_SEEDS, n_pose_per_seed=N_POSE,
               n=len(recs), template_grid=K, bias_frozen=BIAS,
               moment_abs_err_deg=dict(median=np.degrees(q(em, 50)),
                                       p90=np.degrees(q(em, 90)),
                                       mean=np.degrees(np.mean(em))),
               template_abs_err_deg=dict(median=np.degrees(q(et, 50)),
                                         p90=np.degrees(q(et, 90)),
                                         mean=np.degrees(np.mean(et))),
               template_iou_median=q(io, 50),
               pi_branch_agreement=float(np.mean(
                   [r["branch_ok"] for r in recs])),
               fit_ms_per_frame=1000.0 * t_fit / max(len(recs), 1),
               ground_truth_used="offline diagnostic only, never in control",
               episodes_rolled_out=0)
    p = os.path.join(PDIR, "v332_perception_diagnostic.json")
    json.dump(out, open(p, "w", encoding="utf-8"), indent=1)
    print("wrote", p)


if __name__ == "__main__":
    main()
