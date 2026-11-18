#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Derive scripts/176_pusht_tip.py from the FROZEN scripts/110_pusht_lbx.py.

v3.32 TIP (Template-IoU Perception).  This is a CHANGE OF REPRESENTATION,
not another inference-time gate: the frozen 75/97/110 perception stack
estimates the T angle from second moments (cv2.moments mu11/mu20/mu02),
which is mod-pi by construction, and then guesses the pi branch from the
scalar reward.  arXiv:2608.18227 reaches 97.2% on the vision variant with
coarse-to-fine template-IoU fitting instead.  Here K T-templates are
pre-rendered ONCE with the model simulator's own renderer (task geometry,
not live privileged state), and each frame is fitted by IoU.

Four arm levels, all zero-training / inference-time / no new sensor channel:
  off   : byte-identical control path to frozen 110 (bit-identity certificate)
  flip  : keep ALL frozen perception numbers, replace ONLY the pi-branch
          decision by the template fit
  angle : feed the fitted full-2pi angle into the frozen estimator
  full  : angle + coarse-to-fine translation refinement of the centroid

Any frame with a missing/low-IoU fit FALLS BACK to the untouched frozen
estimate().  No privileged state, no reward labels, no learned parameters.

The derivation is a list of EXACT string substitutions; the frozen source is
never edited.  A JSON provenance certificate records both SHA-256 values.
"""
import os
import json
import hashlib

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SDIR = os.path.join(ROOT, "scripts")
PDIR = os.path.join(ROOT, "06_pusht")
SRC = os.path.join(SDIR, "110_pusht_lbx.py")
DST = os.path.join(SDIR, "176_pusht_tip.py")
CERT = os.path.join(PDIR, "v332_runner_derivation.json")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


TIP_BLOCK = '''
# ---- v3.32 TIP: template-IoU SE(2) perception (BEGIN) -------------------
# Motivation: frozen 75/97/110 estimates theta from second moments, which is
# mod-pi by construction, then GUESSES the branch from scalar reward.  The
# 97.2%-success vision controller of arXiv:2608.18227 instead fits the known
# T geometry by coarse-to-fine IoU.  T is NOT centrally symmetric, so a full
# template fit determines theta on the whole 2pi circle without reward peeks.
TIP_MODE = "off"              # off | flip | angle | full
TIP_K = 72                   # 5-degree template grid
TIP_IOU_MIN = 0.55           # below this, fall back to frozen estimate()
TIP_SCALE = 512.0 / 96.0
_TIP_CACHE = {}
_TIP_STAT = {}


def _tip_reset_stat():
    _TIP_STAT.clear()
    _TIP_STAT.update(frames=0, fits=0, iou_sum=0.0, branch_override=0,
                     fallbacks=0, refine_used=0)


_tip_reset_stat()


def _tip_mask(im):
    """Byte-identical to the frozen 75 segmenter."""
    import cv2
    r, g, b = (im[..., i].astype(int) for i in range(3))
    chroma = np.maximum.reduce([r, g, b]) - np.minimum.reduce([r, g, b])
    bluish = (b > r + 12) & (b > g + 5) & (r > 70) & (r < 220)
    grayish = (chroma <= 20) & (r > 95) & (r < 215)
    green = (g > r + 25) & (g > b + 25)
    blue = (b > r + 45) & (b > g + 25)
    m = ((bluish | grayish) & ~green & ~blue).astype(np.uint8)
    return cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))


def _tip_largest(mask):
    import cv2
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


def _tip_prepare(s):
    """ONE-TIME prior, built before the first episode control step.  The K
    templates are rendered with the MODEL simulator's own renderer and the
    FROZEN colour segmenter.  Only the task's T geometry is used; no live
    privileged state is read, and no reward/label is consumed."""
    if _TIP_CACHE.get("templates"):
        return
    out = []
    for k in range(int(TIP_K)):
        th = -np.pi + 2.0 * np.pi * k / float(TIP_K)
        s._set_state(np.array([24.0, 24.0, 256.0, 256.0, th], np.float64))
        img = s._get_img(s._draw(), 96, 96)
        mm, c = _tip_largest(_tip_mask(img))
        if mm is None:
            continue
        out.append((mm, c, float(th)))
    _TIP_CACHE["templates"] = out


def _tip_fit(im):
    """Coarse-to-fine IoU fit.  Returns theta on the FULL 2pi circle, the fit
    IoU, and (for mode=full) the sub-pixel-grid centroid refinement."""
    import cv2
    mm, c = _tip_largest(_tip_mask(im))
    if mm is None:
        return None
    tpls = _TIP_CACHE.get("templates") or []
    if not tpls:
        return None
    best = (-1.0, 0.0, 0.0, 0.0, -1)
    for k, (T, tc, th) in enumerate(tpls):
        dx, dy = c - tc
        M = np.float32([[1, 0, dx], [0, 1, dy]])
        sh = cv2.warpAffine(T, M, (96, 96), flags=cv2.INTER_NEAREST,
                            borderValue=0)
        inter = int(np.count_nonzero(sh & mm))
        union = int(np.count_nonzero(sh | mm))
        iou = inter / float(max(union, 1))
        if iou > best[0]:
            best = (iou, th, dx, dy, k)
    iou, th, dx, dy, bi = best
    refine = (0.0, 0.0)
    if TIP_MODE == "full" and bi >= 0:
        T, tc, _ = tpls[bi]
        bb = (float(iou), 0.0, 0.0)
        for ddx in (-1.0, 0.0, 1.0):
            for ddy in (-1.0, 0.0, 1.0):
                M = np.float32([[1, 0, dx + ddx], [0, 1, dy + ddy]])
                sh = cv2.warpAffine(T, M, (96, 96),
                                    flags=cv2.INTER_NEAREST, borderValue=0)
                inter = int(np.count_nonzero(sh & mm))
                union = int(np.count_nonzero(sh | mm))
                v = inter / float(max(union, 1))
                if v > bb[0]:
                    bb = (v, ddx, ddy)
        iou, refine = bb[0], (bb[1], bb[2])
    return dict(iou=float(iou), theta=float(th), refine_px=refine)


def _tip_estimate(im, agent, flip, prev, vp):
    """Byte-identical to ace.estimate(), except that the already-computed
    visual_pose tuple is passed in (so a TIP-adjusted angle/centroid is used
    consistently for the CoG offset AND all velocity terms)."""
    if vp is None:
        c_vis, p = np.array([256.0, 256.0]), 0.0
    else:
        c_vis, p = np.array([vp[0], vp[1]], np.float64), float(vp[2])
    c0 = float(wrap(p + BIAS))
    cands = [c0, float(wrap(c0 + np.pi))]
    th = cands[int(flip)]
    pc = c_vis + ace.rot(th) @ ace.COG_D
    st = np.array([float(agent[0]), float(agent[1]),
                   float(pc[0]), float(pc[1]), th,
                   0, 0, 0, 0, 0], np.float64)
    if prev is not None and int(prev["flip"]) == int(flip):
        dt = 0.1
        st[5:7] = np.clip((np.asarray(agent) - prev["agent"]) / dt,
                          -1500.0, 1500.0)
        st[7:9] = np.clip((pc - prev["pc"]) / dt, -800.0, 800.0)
        st[9] = float(np.clip(wrap(th - prev["theta"]) / dt,
                              -15.0, 15.0))
    return st, c_vis, cands, pc
# ---- v3.32 TIP (END) ----------------------------------------------------
'''

SUBS = []


def sub(name, old, new, count=1):
    SUBS.append(dict(name=name, occurrences=count))
    return old, new, count


def main():
    text = open(SRC, encoding="utf-8").read()
    frozen_sha = sha(SRC)

    pairs = [
        sub("insert TIP module after BIAS",
            "wrap = ace.wrap\nBIAS = ace.BIAS\n",
            "wrap = ace.wrap\nBIAS = ace.BIAS\n" + TIP_BLOCK),

        sub("per-episode stat reset + one-time template prior",
            "    u, s = env.unwrapped, sim.unwrapped\n"
            "    u.n_sub = s.n_sub = int(1 / (u.dt * u.control_hz))\n"
            "    rng = np.random.default_rng(int(seed))\n",
            "    u, s = env.unwrapped, sim.unwrapped\n"
            "    u.n_sub = s.n_sub = int(1 / (u.dt * u.control_hz))\n"
            "    _tip_reset_stat()\n"
            "    if TIP_MODE != \"off\":\n"
            "        _tip_prepare(s)\n"
            "    rng = np.random.default_rng(int(seed))\n"),

        sub("perception block: frozen path vs TIP arms",
            """        else:
            vp = b75.visual_pose(im)
            cv = (np.array([vp[0], vp[1]], np.float64)
                  if vp is not None else np.array([256.0, 256.0]))
            pp = float(vp[2]) if vp is not None else 0.0
            c0 = float(wrap(pp + BIAS))
            cd = [c0, float(wrap(c0 + np.pi))]
            use_flip = single_frame_flip(s, cv, cd, agent, r_obs, flip)
            st, _cv, _cd, pc = estimate(im, agent, use_flip, prev)
            flip = int(use_flip)
            prev = dict(pc=pc.copy(), agent=agent.copy(),
                        theta=float(st[4]), flip=int(flip))
""",
            """        else:
            vp = b75.visual_pose(im)
            cv = (np.array([vp[0], vp[1]], np.float64)
                  if vp is not None else np.array([256.0, 256.0]))
            pp = float(vp[2]) if vp is not None else 0.0
            c0 = float(wrap(pp + BIAS))
            cd = [c0, float(wrap(c0 + np.pi))]
            use_flip = single_frame_flip(s, cv, cd, agent, r_obs, flip)
            if TIP_MODE == "off":
                st, _cv, _cd, pc = estimate(im, agent, use_flip, prev)
                flip = int(use_flip)
            else:
                _TIP_STAT["frames"] += 1
                fit = _tip_fit(im) if vp is not None else None
                if fit is None or fit["iou"] < TIP_IOU_MIN:
                    # exact frozen fallback: never make a frame worse
                    _TIP_STAT["fallbacks"] += 1
                    st, _cv, _cd, pc = estimate(im, agent, use_flip, prev)
                    flip = int(use_flip)
                else:
                    _TIP_STAT["fits"] += 1
                    _TIP_STAT["iou_sum"] += float(fit["iou"])
                    th = float(fit["theta"])
                    if TIP_MODE == "flip":
                        e0 = abs(float(wrap(th - cd[0])))
                        e1 = abs(float(wrap(th - cd[1])))
                        fl2 = 0 if e0 <= e1 else 1
                        if fl2 != int(use_flip):
                            _TIP_STAT["branch_override"] += 1
                        vp2 = vp
                    else:
                        fl2 = 0
                        p2 = float(wrap(th - BIAS))
                        cx2, cy2 = float(vp[0]), float(vp[1])
                        if TIP_MODE == "full":
                            ddx, ddy = fit["refine_px"]
                            cx2 += float(ddx) * TIP_SCALE
                            cy2 += float(ddy) * TIP_SCALE
                            _TIP_STAT["refine_used"] += 1
                        vp2 = (cx2, cy2, p2, vp[3], vp[4])
                    st, _cv, _cd, pc = _tip_estimate(
                        im, agent, fl2, prev, vp2)
                    flip = int(fl2)
            prev = dict(pc=pc.copy(), agent=agent.copy(),
                        theta=float(st[4]), flip=int(flip))
"""),

        sub("row-level mechanism evidence",
            "                final_flip=int(flip),\n",
            "                final_flip=int(flip),\n"
            "                tip=dict(mode=TIP_MODE, "
            "**dict(_TIP_STAT)),\n"),

        sub("CLI TIP arguments",
            '    ap.add_argument("--label", default="LBX")\n',
            '    ap.add_argument("--label", default="LBX")\n'
            '    ap.add_argument("--tip-mode", default="off",\n'
            '                    choices=["off", "flip", "angle", "full"])\n'
            '    ap.add_argument("--tip-k", type=int, default=72)\n'
            '    ap.add_argument("--tip-iou-min", type=float, default=0.55)\n'),

        sub("bind CLI to module globals",
            "    args = ap.parse_args()\n\n    active = ",
            "    args = ap.parse_args()\n"
            "    global TIP_MODE, TIP_K, TIP_IOU_MIN\n"
            "    TIP_MODE, TIP_K, TIP_IOU_MIN = (\n"
            "        args.tip_mode, args.tip_k, args.tip_iou_min)\n\n"
            "    active = "),

        sub("version / script provenance",
            '    out = dict(version="v3.21", script="scripts/110_pusht_lbx.py",\n',
            '    out = dict(version="v3.32", script="scripts/176_pusht_tip.py",\n'),

        sub("output TIP metadata",
            "               rows=rows, elapsed_s=round(time.time() - t0, 1))\n",
            "               tip=dict(\n"
            "                   mode=TIP_MODE, k=int(TIP_K),\n"
            "                   iou_min=float(TIP_IOU_MIN),\n"
            "                   representation=\"coarse-to-fine template-IoU "
            "SE(2) fit\",\n"
            "                   prior=\"K pre-rendered T templates; task "
            "geometry only\",\n"
            "                   fallback=\"low-IoU frames use frozen "
            "estimate() unchanged\",\n"
            "                   no_training=True,\n"
            "                   no_privileged_state=True,\n"
            "                   no_new_observation_channel=True,\n"
            "                   inspiration=\"arXiv:2608.18227 vision "
            "controller, IoU fitting\"),\n"
            "               rows=rows, elapsed_s=round(time.time() - t0, 1))\n"),

        sub("default output name",
            '    path = args.out or os.path.join(PDIR, "v317_dev_%s.json" % args.label)\n',
            '    path = args.out or os.path.join(PDIR, "v332_dev_%s.json" % args.label)\n'),
    ]

    for i, (old, new, cnt) in enumerate(pairs):
        n = text.count(old)
        if n != cnt:
            raise SystemExit("substitution %d (%s) matched %d times, "
                             "expected %d" % (i, SUBS[i]["name"], n, cnt))
        text = text.replace(old, new, cnt)

    open(DST, "w", encoding="utf-8").write(text)
    cert = dict(
        version="v3.32", mechanism="TIP template-IoU perception",
        frozen_source=SRC, frozen_sha256=frozen_sha,
        derived=DST, derived_sha256=sha(DST),
        n_substitutions=len(SUBS), substitutions=SUBS,
        mode_off_control_path="byte-identical to frozen 110 perception "
                             "(estimate() call and all numbers unchanged)",
        arms=["off", "flip", "angle", "full"],
        no_privileged_state=True, no_training=True,
        no_reward_label=True, no_new_observation_channel=True,
        episodes_run_by_this_script=0,
        prior="K T-templates pre-rendered with the model simulator's own "
              "renderer; only task geometry, never live simulator state",
        fallback="frames with missing/low-IoU fit use frozen estimate()",
        inspiration="arXiv:2608.18227 (UC Berkeley agentic Push-T vision "
                    "controller, coarse-to-fine IoU fitting, 97.2%)")
    json.dump(cert, open(CERT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("DERIVED", DST)
    print("frozen sha", frozen_sha)
    print("derived sha", cert["derived_sha256"])
    print("substitutions", len(SUBS))
    print("cert", CERT)


if __name__ == "__main__":
    main()
