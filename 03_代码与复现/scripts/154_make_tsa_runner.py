"""v3.29 TSA -- generate the perception-layer derived runner.

Reads the BYTE-FROZEN scripts/110_pusht_lbx.py and applies a small, fully
auditable set of exact string substitutions.  The ONLY behavioural change is
the visual angle phi used by the deployable state estimator:

    single-frame  phi = 0.5*atan2(2*mu11, mu20-mu02)
        ->  pi-periodic circular median over the last K frames

K=1 is a strict no-op (early return + verbatim b75.visual_pose), so the
derived runner must be bit-identical to 110 on every seed at K=1.  That
identity is verified by a dedicated arm in BLOCK-A and is a pre-registered
implementation-drift certificate.

No planner weight, primitive, budget, horizon, threshold, criterion or seed
is touched.  No privileged state is read.  No training.  Inference-time only.
"""

import hashlib
import json
import os
import sys

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SDIR = os.path.join(ROOT, "scripts")
SRC = os.path.join(SDIR, "110_pusht_lbx.py")
DST = os.path.join(SDIR, "154_pusht_tsa.py")
REPORT = os.path.join(ROOT, "06_pusht", "v329_runner_derivation.json")

TSA_BLOCK = '''# ---------------------------------------------------------------------------
# v3.29 TSA  --  THE ONLY BEHAVIOURAL CHANGE relative to frozen 110.
# Zero-training, inference-only, pi-periodic circular median of the
# single-frame visual angle.  K=1 is a strict no-op.
# ---------------------------------------------------------------------------
_TSA = dict(k=1, buf=[], frame_id=0, cache_frame=-1, cache_vp=None)


def _wrap_pi(a):
    return (a + np.pi / 2.0) % np.pi - np.pi / 2.0


def _tsa_phi(phi, k):
    if k <= 1:
        return float(phi)
    buf = _TSA["buf"]
    buf.append(float(phi))
    if len(buf) > k:
        buf.pop(0)
    if len(buf) < 3:
        return float(phi)
    ref = float(phi)
    dev = np.asarray([_wrap_pi(z - ref) for z in buf], np.float64)
    return float(_wrap_pi(ref + float(np.median(dev))))


def _tsa_visual_pose(im):
    """Same-frame cache: 110 reads visual_pose once for flip disambiguation
    and ace.estimate would read it a second time.  The cache guarantees the
    circular-median buffer sees EXACTLY ONE sample per frame and that both
    consumers use the identical stabilised angle."""
    fid = int(_TSA["frame_id"])
    if int(_TSA["cache_frame"]) == fid:
        return _TSA["cache_vp"]
    vp = b75.visual_pose(np.asarray(im, np.uint8))
    if vp is not None and int(_TSA["k"]) > 1:
        vp = (vp[0], vp[1],
              _tsa_phi(float(vp[2]), int(_TSA["k"])),
              vp[3], vp[4])
    _TSA["cache_frame"] = fid
    _TSA["cache_vp"] = vp
    return vp


def _estimate_tsa(im, agent, flip, prev=None, use_vel=True):
    """Verbatim copy of ace.estimate with ONE substitution: the single-frame
    visual angle is replaced by the TSA circular median.  No other change,
    and no live simulator state is read."""
    vp = _tsa_visual_pose(np.asarray(im, np.uint8))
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
estimate = _estimate_tsa
'''

# (name, old, new) -- each old string MUST occur exactly once.
SUBS = [
    ("insert TSA block after BIAS",
     'BIAS = ace.BIAS\n\n\ndef baseline(g, rotgain=True, aa=True, cliff=True):',
     'BIAS = ace.BIAS\n\n' + TSA_BLOCK +
     '\n\ndef baseline(g, rotgain=True, aa=True, cliff=True):'),

    ("per-frame id bump",
     '        im = np.asarray(obs["pixels"], np.uint8)\n'
     '        agent = np.asarray(obs["agent_pos"], np.float64)\n',
     '        im = np.asarray(obs["pixels"], np.uint8)\n'
     '        agent = np.asarray(obs["agent_pos"], np.float64)\n'
     '        _TSA["frame_id"] += 1\n'),

    ("per-episode buffer reset",
     '    prev = None\n',
     '    prev = None\n'
     '    _TSA["buf"] = []\n'
     '    _TSA["frame_id"] = 0\n'
     '    _TSA["cache_frame"] = -1\n'),

    ("flip-disambiguation read through TSA",
     '            vp = b75.visual_pose(im)\n',
     '            vp = _tsa_visual_pose(im)\n'),

    ("CLI --tsa-k",
     '    ap.add_argument("--label", default="LBX")\n',
     '    ap.add_argument("--label", default="LBX")\n'
     '    ap.add_argument("--tsa-k", type=int, default=1,\n'
     '                    choices=[1, 3, 5, 9])\n'),

    ("set K after parse",
     '    args = ap.parse_args()\n',
     '    args = ap.parse_args()\n'
     '    _TSA["k"] = int(args.tsa_k)\n'),

    ("output provenance",
     '    out = dict(version="v3.21", script="scripts/110_pusht_lbx.py",\n'
     '               label=args.label,\n',
     '    out = dict(version="v3.29-TSA",\n'
     '               script="scripts/154_pusht_tsa.py",\n'
     '               derived_from="scripts/110_pusht_lbx.py",\n'
     '               tsa_k=int(_TSA["k"]),\n'
     '               label=args.label,\n'),

    ("config records K",
     '                           lb_n2=args.lb_n2),\n',
     '                           lb_n2=args.lb_n2,\n'
     '                           tsa_k=int(_TSA["k"])),\n'),

    ("default output name",
     '    path = args.out or os.path.join(PDIR, "v317_dev_%s.json" % args.label)\n',
     '    path = args.out or os.path.join(PDIR, "v329_%s.json" % args.label)\n'),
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

    # frozen 110 must NOT have been modified
    assert sha(SRC) == original_sha, "frozen 110 was modified!"
    rep = dict(
        kind="v3.29 TSA derived-runner provenance certificate",
        frozen_runner="scripts/110_pusht_lbx.py",
        frozen_runner_sha256=original_sha,
        derived_runner="scripts/154_pusht_tsa.py",
        derived_runner_sha256=sha(DST),
        substitutions=[x[0] for x in SUBS],
        n_substitutions=len(SUBS),
        behavioural_change="single-frame visual angle -> pi-periodic "
                           "circular median over last K frames; K=1 no-op",
        unchanged="planner weights, experts, primitives, budgets, horizon, "
                  "thresholds, success criterion, seeds, termination, "
                  "teacher separation",
        note="K=1 bit-identity with frozen 110 is verified by the dedicated "
             "BLOCK-A arm, not assumed.",
    )
    json.dump(rep, open(REPORT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    print("\n[derivation] %d substitutions, compile OK, 110 untouched"
          % len(applied))


if __name__ == "__main__":
    main()
