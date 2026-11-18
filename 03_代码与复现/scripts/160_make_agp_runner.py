"""v3.30 AGP -- derive the noise-adaptive gated-perception runner.

Reads the BYTE-FROZEN scripts/110_pusht_lbx.py and applies a small, fully
auditable set of exact string substitutions.  The ONLY behavioural change is
the visual angle phi used by the deployable state estimator:

    frozen 110 : single-frame phi, no temporal consistency
    v3.29 TSA  : ALWAYS stabilise with a pi-periodic circular median (K=5)
    v3.30 AGP  : stabilise ONLY when the recent frame-to-frame angle
                 instability exceeds a pre-frozen threshold tau; otherwise
                 keep the instantaneous estimate (avoiding smoothing lag)

The gate signal is derived exclusively from the PUBLIC visual angle stream
(the same pixels the deployable policy already sees).  It reads no privileged
simulator state, uses no reward label, has no learned parameter and requires
no training.  mode="off" is a strict no-op: the runner must be bit-identical
to frozen 110 on every seed; this is verified by a dedicated arm.

Motivation is pre-registered, NOT post-hoc: v3.29 observed +7 on BLOCK-A and
-1 on BLOCK-B for unconditional K=5.  The falsifiable hypothesis is that
unconditional smoothing helps noisy angle streams but hurts clean/fast ones,
so a noise-conditioned gate should keep the gain and remove the regression.
"""
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SDIR = os.path.join(ROOT, "scripts")
SRC = os.path.join(SDIR, "110_pusht_lbx.py")
DST = os.path.join(SDIR, "160_pusht_agp.py")
REPORT = os.path.join(ROOT, "06_pusht", "v330_runner_derivation.json")

AGP_BLOCK = '''# ---------------------------------------------------------------------------
# v3.30 AGP -- THE ONLY BEHAVIOURAL CHANGE relative to frozen 110.
# Zero-training, inference-only, noise-gated pi-periodic circular median.
# mode="off" is a strict no-op (bit-identity certificate).
# ---------------------------------------------------------------------------
_AGP = dict(mode="off", win=5, k=5, tau=0.10,
            buf=[], devs=[], all_devs=[], win_means=[], last_raw=None,
            frame_id=0, cache_frame=-1, cache_vp=None,
            gate_frames=0, gate_hits=0)


def _wrap_pi(a):
    return (a + np.pi / 2.0) % np.pi - np.pi / 2.0


def _agp_phi(phi):
    """Record one raw angle sample per frame; gate the median on the recent
    frame-to-frame instability.  The buffer always stores RAW samples, so a
    gate transition never sees a contaminated window."""
    s = _AGP
    raw = float(phi)
    if s["last_raw"] is not None:
        d = abs(float(_wrap_pi(raw - s["last_raw"])))
        s["devs"].append(d)
        if len(s["devs"]) > int(s["win"]):
            s["devs"].pop(0)
        s["all_devs"].append(d)
        if len(s["devs"]) == int(s["win"]):
            s["win_means"].append(
                float(np.mean(np.asarray(s["devs"], np.float64))))
    s["last_raw"] = raw
    s["buf"].append(raw)
    if len(s["buf"]) > int(s["k"]):
        s["buf"].pop(0)
    if s["mode"] == "off":
        return raw
    s["gate_frames"] += 1
    if len(s["devs"]) < int(s["win"]) or len(s["buf"]) < 3:
        return raw
    m = float(np.mean(np.asarray(s["devs"], np.float64)))
    if m <= float(s["tau"]):
        return raw
    s["gate_hits"] += 1
    ref = raw
    dev = np.asarray([_wrap_pi(z - ref) for z in s["buf"]], np.float64)
    return float(_wrap_pi(ref + float(np.median(dev))))


def _agp_stats():
    d = np.asarray(_AGP["all_devs"], np.float64)
    if d.size == 0:
        return dict(n=0)
    return dict(n=int(d.size),
                mean=round(float(d.mean()), 6),
                p50=round(float(np.percentile(d, 50)), 6),
                p75=round(float(np.percentile(d, 75)), 6),
                p90=round(float(np.percentile(d, 90)), 6),
                p95=round(float(np.percentile(d, 95)), 6),
                max=round(float(d.max()), 6),
                win_mean_n=int(len(_AGP["win_means"])),
                win_mean_p50=round(float(np.percentile(
                    np.asarray(_AGP["win_means"], np.float64), 50)), 6)
                if _AGP["win_means"] else None,
                win_mean_p75=round(float(np.percentile(
                    np.asarray(_AGP["win_means"], np.float64), 75)), 6)
                if _AGP["win_means"] else None,
                win_mean_p90=round(float(np.percentile(
                    np.asarray(_AGP["win_means"], np.float64), 90)), 6)
                if _AGP["win_means"] else None,
                win_mean_p95=round(float(np.percentile(
                    np.asarray(_AGP["win_means"], np.float64), 95)), 6)
                if _AGP["win_means"] else None,
                win_mean_max=round(float(max(_AGP["win_means"])), 6)
                if _AGP["win_means"] else None,
                gate_frames=int(_AGP["gate_frames"]),
                gate_hits=int(_AGP["gate_hits"]),
                gate_rate=round(float(_AGP["gate_hits"]) /
                                max(1, _AGP["gate_frames"]), 6))


def _agp_visual_pose(im):
    """Same-frame cache: 110 reads visual_pose once for flip disambiguation
    and ace.estimate would read it a second time.  The cache guarantees the
    angle buffer sees EXACTLY ONE sample per frame and both consumers use the
    identical (possibly stabilised) angle."""
    fid = int(_AGP["frame_id"])
    if int(_AGP["cache_frame"]) == fid:
        return _AGP["cache_vp"]
    vp = b75.visual_pose(np.asarray(im, np.uint8))
    if vp is not None:
        p = _agp_phi(float(vp[2]))
        if _AGP["mode"] != "off":
            vp = (vp[0], vp[1], p, vp[3], vp[4])
    _AGP["cache_frame"] = fid
    _AGP["cache_vp"] = vp
    return vp


def _estimate_agp(im, agent, flip, prev=None, use_vel=True):
    """Verbatim copy of ace.estimate with ONE substitution: the single-frame
    visual angle is replaced by the AGP noise-gated angle.  No other change,
    and no live simulator state is read."""
    vp = _agp_visual_pose(np.asarray(im, np.uint8))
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
    if use_vel and prev is not None and int(prev["flip"]) == int(flip):
        dt = 0.1
        st[5:7] = np.clip((np.asarray(agent) - prev["agent"]) / dt,
                          -1500.0, 1500.0)
        st[7:9] = np.clip((pc - prev["pc"]) / dt, -800.0, 800.0)
        st[9] = float(np.clip(wrap(th - prev["theta"]) / dt, -15.0, 15.0))
    return st, c_vis, cands, pc


# Override the estimator binding.  Everything below this line is unchanged.
estimate = _estimate_agp
'''

# (name, old, new) -- each old string MUST occur exactly once.
SUBS = [
    ("insert AGP block after BIAS",
     'BIAS = ace.BIAS\n\n\ndef baseline(g, rotgain=True, aa=True, cliff=True):',
     'BIAS = ace.BIAS\n\n' + AGP_BLOCK +
     '\n\ndef baseline(g, rotgain=True, aa=True, cliff=True):'),

    ("per-frame id bump",
     '        im = np.asarray(obs["pixels"], np.uint8)\n'
     '        agent = np.asarray(obs["agent_pos"], np.float64)\n',
     '        im = np.asarray(obs["pixels"], np.uint8)\n'
     '        agent = np.asarray(obs["agent_pos"], np.float64)\n'
     '        _AGP["frame_id"] += 1\n'),

    ("per-episode perception reset",
     '    prev = None\n',
     '    prev = None\n'
     '    _AGP["buf"] = []\n'
     '    _AGP["devs"] = []\n'
     '    _AGP["last_raw"] = None\n'
     '    _AGP["frame_id"] = 0\n'
     '    _AGP["cache_frame"] = -1\n'),

    ("flip-disambiguation read through AGP",
     '            vp = b75.visual_pose(im)\n',
     '            vp = _agp_visual_pose(im)\n'),

    ("CLI --agp-*",
     '    ap.add_argument("--label", default="LBX")\n',
     '    ap.add_argument("--label", default="LBX")\n'
     '    ap.add_argument("--agp-mode", default="off",\n'
     '                    choices=["off", "gated"])\n'
     '    ap.add_argument("--agp-tau", type=float, default=0.10)\n'
     '    ap.add_argument("--agp-win", type=int, default=5)\n'
     '    ap.add_argument("--agp-k", type=int, default=5,\n'
     '                    choices=[3, 5, 9])\n'),

    ("set AGP config after parse",
     '    args = ap.parse_args()\n',
     '    args = ap.parse_args()\n'
     '    _AGP["mode"] = str(args.agp_mode)\n'
     '    _AGP["tau"] = float(args.agp_tau)\n'
     '    _AGP["win"] = int(args.agp_win)\n'
     '    _AGP["k"] = int(args.agp_k)\n'),

    ("output provenance",
     '    out = dict(version="v3.21", script="scripts/110_pusht_lbx.py",\n'
     '               label=args.label,\n',
     '    out = dict(version="v3.30-AGP",\n'
     '               script="scripts/160_pusht_agp.py",\n'
     '               derived_from="scripts/110_pusht_lbx.py",\n'
     '               agp_mode=str(_AGP["mode"]),\n'
     '               agp_tau=float(_AGP["tau"]),\n'
     '               agp_win=int(_AGP["win"]),\n'
     '               agp_k=int(_AGP["k"]),\n'
     '               agp_gate_stats=_agp_stats(),\n'
     '               label=args.label,\n'),

    ("config records AGP",
     '                           lb_n2=args.lb_n2),\n',
     '                           lb_n2=args.lb_n2,\n'
     '                           agp_mode=str(_AGP["mode"]),\n'
     '                           agp_tau=float(_AGP["tau"]),\n'
     '                           agp_win=int(_AGP["win"]),\n'
     '                           agp_k=int(_AGP["k"])),\n'),

    ("default output name",
     '    path = args.out or os.path.join(PDIR, "v317_dev_%s.json" % args.label)\n',
     '    path = args.out or os.path.join(PDIR, "v330_%s.json" % args.label)\n'),
]


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    src = open(SRC, encoding="utf-8").read()
    original_sha = sha(SRC)
    text = src
    applied = []
    for name, old, new in SUBS:
        n = text.count(old)
        if n != 1:
            raise SystemExit("FATAL substitution %r occurs %d times (need 1)"
                             % (name, n))
        text = text.replace(old, new, 1)
        applied.append(name)
    compile(text, DST, "exec")
    open(DST, "w", encoding="utf-8", newline="\n").write(text)
    assert sha(SRC) == original_sha, "frozen 110 was modified!"
    rep = dict(
        kind="v3.30 AGP derived-runner provenance certificate",
        frozen_runner="scripts/110_pusht_lbx.py",
        frozen_runner_sha256=original_sha,
        derived_runner="scripts/160_pusht_agp.py",
        derived_runner_sha256=sha(DST),
        substitutions=[x[0] for x in SUBS],
        n_substitutions=len(SUBS),
        behavioural_change="single-frame visual angle -> noise-gated "
                           "pi-periodic circular median; gate fires only "
                           "when the trailing-W mean |delta phi| exceeds tau; "
                           "mode=off is a strict no-op",
        gate_signal="frame-to-frame difference of the PUBLIC single-frame "
                    "visual angle (pi-periodic); no privileged state, no "
                    "reward label, no learned parameter, no training",
        unchanged="planner weights, experts, primitives, budgets, horizon, "
                  "thresholds, success criterion, seeds, termination, "
                  "teacher separation",
        note="mode=off bit-identity with frozen 110 is verified by a "
             "dedicated arm, not assumed.",
    )
    json.dump(rep, open(REPORT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    print("\n[derivation] %d substitutions, compile OK, 110 untouched"
          % len(applied))


if __name__ == "__main__":
    main()
