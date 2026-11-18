#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""265 - derive the v3.38 PCD runner from the FROZEN 110 by exact edits.

The frozen 110 is READ ONLY and never modified.  Every substitution is
recorded with its old/new text so the derivation is independently auditable.
Off mode (--pcd-alpha 0) executes the original control path byte-for-byte.
"""
import hashlib
import json
import os
import re

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
SRC = os.path.join(SDIR, "110_pusht_lbx.py")
DST = os.path.join(SDIR, "266_pusht_pcd.py")
OUT = os.path.join(PDIR, "v338_runner_derivation.json")

NEW_DOC = '''"""v3.38 PCD: privileged-label distilled SE(2) pose correction.

DERIVED from the FROZEN scripts/110_pusht_lbx.py (v3.21 LBX) by the exact
substitutions recorded in 06_pusht/v338_runner_derivation.json.  The frozen
file is READ ONLY and is never modified; a derived-runner certificate proves
it.  Every control component (expert portfolio, exact-replica branch rollout,
9-D phi, depth-2 lookahead, CEM polish, hedge, park, stagnation escape) is
UNCHANGED.

The SINGLE new variable is the INPUT STATE of that planner:

  * Offline, on fresh TRAIN/VAL seeds, single-frame renders are labelled with
    env.unwrapped.block.position/angle and a small CNN (PCDNet) is trained to
    regress the CoG position and full 2*pi orientation from the 96x96 RGB.
  * At inference the network reads ONLY the RGB frame.  After the frozen
    moments-based estimate(), with dose a:
        th <- wrap(th + a * wrap(th_net - th))
        pc <- pc  + a * (pc_net - pc)
    a = 0 reproduces the frozen path EXACTLY.

Motivation: the frozen calibration certificate records a chance-level
(0.5) pi-branch accuracy and 86.05 px p90 CoG residual, while all fifteen
previous mechanisms changed only the downstream local-scoring loop.
External comparison: GPI (arXiv:2510.08787) fine-tunes a ResNet18 pose
regressor; the agentic vision controller (arXiv:2608.18227) uses coarse-
to-fine IoU template fitting.  Both close the state-vision gap at the
PERCEPTION layer.

Deployability: no privileged state, no teacher, no reward label, no new
observation channel at inference.  The environment success criterion is
unchanged.  Historical results are never modified or re-scored.
"""'''


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def sub(src, old, new, log, tag):
    n = src.count(old)
    assert n == 1, "%s: expected 1 occurrence, found %d" % (tag, n)
    log.append(dict(tag=tag, old=old, new=new))
    return src.replace(old, new, 1)


def main():
    frozen = open(SRC, encoding="utf-8").read()
    frozen_sha = sha(SRC)
    log = []
    s = frozen

    m = re.search(r'"""v3\.21 LBX.*?"""', s, re.S)
    assert m, "frozen module docstring not found"
    log.append(dict(tag="module_docstring",
                    old="<frozen v3.21 docstring, %d chars>" % len(m.group(0)),
                    new=NEW_DOC))
    s = s.replace(m.group(0), NEW_DOC, 1)

    s = sub(s,
            'SDIR = os.path.join(ROOT, "scripts")\n',
            '''SDIR = os.path.join(ROOT, "scripts")

# --- v3.38 PCD: learned SE(2) pose correction ---------------------------
PCD_CKPT = os.path.join(PDIR, "v338_pose_net.pt")
_PCD = None


def pcd_net():
    """Lazy-load the FROZEN checkpoint; off mode never reaches this line."""
    global _PCD
    if _PCD is None:
        import torch
        mod = load("pcd_net_runtime", "262_pusht_pcd_net.py")
        net = mod.PCDNet()
        net.load_state_dict(torch.load(PCD_CKPT, map_location="cpu",
                                       weights_only=True))
        net.eval()
        _PCD = (net, mod.predict_pose)
    return _PCD


def pcd_predict(im):
    net, fn = pcd_net()
    return fn(net, im, np)
''',
            log, "pcd_runtime_helpers")

    s = sub(s,
            "        lookahead=True, lb_B=2, lb_gamma=0.70, lb_n2=12,\n"
            "        verbose=False):",
            "        lookahead=True, lb_B=2, lb_gamma=0.70, lb_n2=12,\n"
            "        pcd_alpha=0.0, verbose=False):",
            log, "run_signature")

    s = sub(s,
            "    n_diag = n_diag_ok = 0\n"
            "    ang_err_sum = 0.0\n"
            "    prev = None\n",
            "    n_diag = n_diag_ok = 0\n"
            "    ang_err_sum = 0.0\n"
            "    prev = None\n"
            "    n_pcd = 0\n"
            "    pcd_sum_dth = 0.0\n"
            "    pcd_sum_dpc = 0.0\n",
            log, "pcd_counters")

    s = sub(s,
            "            st, _cv, _cd, pc = estimate(im, agent, use_flip, prev)\n"
            "            flip = int(use_flip)\n"
            "            prev = dict(pc=pc.copy(), agent=agent.copy(),\n"
            "                        theta=float(st[4]), flip=int(flip))\n",
            "            st, _cv, _cd, pc = estimate(im, agent, use_flip, prev)\n"
            "            flip = int(use_flip)\n"
            "            if pcd_alpha > 0.0:\n"
            "                pc_net, th_net = pcd_predict(im)\n"
            "                dth = float(wrap(th_net - st[4]))\n"
            "                pc_orig = pc.copy()\n"
            "                st[4] = float(wrap(st[4] + pcd_alpha * dth))\n"
            "                st[2:4] = pc_orig + pcd_alpha * (pc_net - pc_orig)\n"
            "                pc = st[2:4].copy()\n"
            "                n_pcd += 1\n"
            "                pcd_sum_dth += abs(dth)\n"
            "                pcd_sum_dpc += float(np.linalg.norm(pc_net - pc_orig))\n"
            "            prev = dict(pc=pc.copy(), agent=agent.copy(),\n"
            "                        theta=float(st[4]), flip=int(flip))\n",
            log, "pose_correction")

    s = sub(s,
            "                final_flip=int(flip),\n",
            "                final_flip=int(flip),\n"
            "                pcd=dict(n=int(n_pcd),\n"
            "                         mean_abs_dtheta=round(\n"
            "                             pcd_sum_dth / max(1, n_pcd), 4),\n"
            "                         mean_abs_dpc_px=round(\n"
            "                             pcd_sum_dpc / max(1, n_pcd), 4)),\n",
            log, "row_pcd_endpoint")

    s = sub(s,
            '    ap.add_argument("--label", default="LBX")\n',
            '    ap.add_argument("--label", default="LBX")\n'
            '    ap.add_argument("--pcd-alpha", type=float, default=0.0)\n',
            log, "cli_pcd_alpha")

    s = sub(s,
            "                  lb_n2=args.lb_n2, verbose=args.verbose)\n",
            "                  lb_n2=args.lb_n2, pcd_alpha=args.pcd_alpha,\n"
            "                  verbose=args.verbose)\n",
            log, "run_call")

    s = sub(s,
            "                           lb_n2=args.lb_n2),\n",
            "                           lb_n2=args.lb_n2,\n"
            "                           pcd_alpha=args.pcd_alpha),\n",
            log, "output_config")

    s = sub(s,
            '    out = dict(version="v3.21", script="scripts/110_pusht_lbx.py",\n',
            '    out = dict(version="v3.38", script="scripts/266_pusht_pcd.py",\n',
            log, "output_identity")

    s = sub(s,
            '    path = args.out or os.path.join(PDIR, "v317_dev_%s.json" % args.label)\n',
            '    path = args.out or os.path.join(PDIR, "v338_dev_%s.json" % args.label)\n',
            log, "default_out_path")

    with open(DST, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)
    derived_sha = sha(DST)
    assert sha(SRC) == frozen_sha, "FROZEN 110 WAS MODIFIED"

    # structural activation gate: the derived source MUST contain these
    gate = [
        'if pcd_alpha > 0.0:' in s,
        'pcd_alpha * dth' in s,
        'pcd_alpha * (pc_net - pc_orig)' in s,
        'ap.add_argument("--pcd-alpha"' in s,
        'PCD_CKPT = os.path.join(PDIR, "v338_pose_net.pt")' in s,
        's = frozen' not in s,
    ]
    cert = dict(
        kind="v3.38 PCD derived-runner certificate",
        script="scripts/265_v338_make_runner.py",
        episodes_run_by_this_script=0,
        frozen_runner="scripts/110_pusht_lbx.py",
        frozen_sha256=frozen_sha,
        derived_runner="scripts/266_pusht_pcd.py",
        derived_sha256=derived_sha,
        n_exact_substitutions=len(log),
        substitutions=log,
        gate_structure_verified=all(gate),
        off_path_note=("pcd_alpha=0.0 skips the correction block entirely; "
                       "no torch import, no checkpoint load, no extra "
                       "field changes except the descriptive pcd counters"),
        changed_variable=("INPUT STATE of the frozen planner: learned SE(2) "
                          "pose correction to the moments-based estimate"),
        untouched=("expert portfolio, 9-D phi, exact-replica rollout, "
                   "depth-2 lookahead, CEM polish, hedge, park, "
                   "stagnation escape, success criterion, frozen 110"),
        honesty=dict(frozen_110_unmodified=True,
                     no_privileged_state_at_inference=True,
                     no_reward_as_training_label=True))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(cert, f, ensure_ascii=False, indent=1)
    print("derived", DST, "sha", derived_sha[:16])
    print("substitutions", len(log), "gate", all(gate),
          "frozen sha unchanged", sha(SRC) == frozen_sha)
    print("wrote", OUT, "| episodes run: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
