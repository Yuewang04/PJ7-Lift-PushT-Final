#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""313 - derive 314_pusht_pbma.py from FROZEN 110 by asserted substitutions.

Every substitution is (old, new, expected_count).  The script refuses to
write anything unless EVERY old string occurs EXACTLY once.  A derivation
certificate records the sha256 of the frozen source, of the derived file,
and of each substitution, so an auditor can rebuild the runner bit-for-bit.

OFF (no --pbma) is intentionally the frozen 110 logic with only bookkeeping
added; a separate bit-identity check compares its curves against real 110
runs on the same seeds (see run_v343_cal.sh / 316 gate).
"""
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SDIR = os.path.join(ROOT, "scripts")
PDIR = os.path.join(ROOT, "06_pusht")
SRC = os.path.join(SDIR, "110_pusht_lbx.py")
DST = os.path.join(SDIR, "314_pusht_pbma.py")
SPEC = os.path.join(PDIR, "v343_pbma_preregistration.json")
OUT = os.path.join(PDIR, "v343_runner_derivation.json")


def sha(b):
    return hashlib.sha256(b).hexdigest()


HEADER = """# v3.43 piBMA (EIGHTEENTH load-bearing paradigm, NOT an ablation).
# Derived from FROZEN 110 by scripts/313_v343_make_runner.py with asserted
# exact substitutions.  See 312_v343_spec.py for the FROZEN pre-registration.
#
# CHANGED LOAD-BEARING VARIABLE: candidate score is now the equal-weight
# expectation over BOTH pi orientation hypotheses, computed with the SAME
# W, the SAME exact branch and the SAME candidate action sequence:
#     s_marg(c) = 0.5*(W.phi(st_main)) + 0.5*(W.phi(st_alt))
# st_alt is ace.alt_state(), which ALREADY exists in 97_pusht_ace.py.
# Historically it was used only for POST-HOC TD replay disambiguation;
# single_frame_flip only ever HARD-SELECTS one hypothesis.  No new
# hyperparameter, no new objective, no new trigger, no new action.
# With --pbma absent the file is bit-equivalent to frozen 110 in control
# behaviour (verified by v343_bit_identity.json).
"""

CONSTS = """
# ---- v3.43 piBMA frozen constants (see 312_v343_spec.py) ----------------
PBMA_ON = False
PBMA_B = 6                 # FROZEN computation budget, NEVER tuned
PBMA_STAT = {"plans": 0, "changed": 0}
"""

SCORE_BLOCK = """            # ---- v3.43 piBMA: marginalise the SCORING STATE over both
            # pi hypotheses.  Same W / same exact branch / same actions.
            # This is the ONLY behavioural change in this file. ---------
            if PBMA_ON and cv_now is not None and not teacher:
                st_alt = ace.alt_state(st, cv_now, cd_now, flip)
                _orig_seq = scored[0][2] if scored else None
                n_top = min(int(PBMA_B), len(scored))
                rr = []
                for _sc0, _tag, _seq, _j, _inf, _phi in scored[:n_top]:
                    vals = []
                    for _q in (st, st_alt):
                        _p, _ii = phi_of(s, _q, _seq, c_now,
                                         pose_err(_q), exec_steps,
                                         full_horizon)
                        vals.append(-1e9 if _p is None
                                    else float(np.dot(W, _p)))
                    rr.append((0.5 * (vals[0] + vals[1]),
                               _sc0, _tag, _seq, _j, _inf, _phi))
                rr.sort(key=lambda x: -x[0])
                if rr and rr[0][3] is not _orig_seq:
                    PBMA_STAT["changed"] += 1
                scored[:n_top] = [(x[1], x[2], x[3], x[4], x[5], x[6])
                                  for x in rr]
                # The exact-replica simulator is shared.  Restore it to the
                # frozen point-estimate state so polish / later bookkeeping
                # behave EXACTLY as in frozen 110.
                bcp.set_state(s, st)
                PBMA_STAT["plans"] += 1
"""

SUBS = [
    ("# -*- coding: utf-8 -*-\n",
     "# -*- coding: utf-8 -*-\n" + HEADER, 1),

    ("BIAS = ace.BIAS\n",
     "BIAS = ace.BIAS\n" + CONSTS, 1),

    ("    obs, info = env.reset(seed=seed)\n",
     "    obs, info = env.reset(seed=seed)\n"
     "    cv_now = cd_now = None   # v3.43: alt hypothesis is vision-only\n",
     1),

    ("            st, _cv, _cd, pc = estimate(im, agent, use_flip, prev)\n",
     "            st, cv_now, cd_now, pc = estimate(im, agent, use_flip, "
     "prev)\n", 1),

    ("            sc, tag, seq, j, inf, phi = scored[0]\n"
     "            s1_pure = (float(np.dot(W, phi))\n",
     SCORE_BLOCK +
     "            sc, tag, seq, j, inf, phi = scored[0]\n"
     "            s1_pure = (float(np.dot(W, phi))\n", 1),

    ("def main():\n    ap = argparse.ArgumentParser()\n",
     "def main():\n    global PBMA_ON\n    ap = argparse.ArgumentParser()\n", 1),

    ("    ap.add_argument(\"--label\", default=\"LBX\")\n",
     "    ap.add_argument(\"--label\", default=\"LBX\")\n"
     "    ap.add_argument(\"--pbma\", action=\"store_true\",\n"
     "                    help=\"enable v3.43 marginalised scoring\")\n", 1),

    ("    args = ap.parse_args()\n",
     "    args = ap.parse_args()\n"
     "    PBMA_ON = bool(args.pbma)\n", 1),

    ("    out = dict(version=\"v3.21\", script=\"scripts/110_pusht_lbx.py\",\n",
     "    out = dict(version=\"v3.43 piBMA\", "
     "script=\"scripts/314_pusht_pbma.py\",\n"
     "               pbma=dict(enabled=bool(PBMA_ON), top_B=PBMA_B,\n"
     "                         plans=PBMA_STAT[\"plans\"],\n"
     "                         changed=PBMA_STAT[\"changed\"]),\n", 1),
]


def main():
    spec = json.load(open(SPEC, encoding="utf-8"))
    assert spec["mechanism"]["top_B_budget"] == 6
    assert spec["mechanism"]["same_W"] is True
    src = open(SRC, encoding="utf-8").read()
    for old, _new, n in SUBS:
        got = src.count(old)
        assert got == n, "substitution anchor count %d != %d for %r" % (
            got, n, old[:70])

    txt = src
    rec = []
    for i, (old, new, n) in enumerate(SUBS, 1):
        txt = txt.replace(old, new, n)
        rec.append(dict(index=i, old_sha256=sha(old.encode()),
                        new_sha256=sha(new.encode()),
                        old_head=old.splitlines()[0][:90],
                        count=n))

    with open(DST, "w", encoding="utf-8") as f:
        f.write(txt)
    compile(txt, DST, "exec")

    cert = {
        "version": "V343 RUNNER DERIVATION CERTIFICATE",
        "script": "scripts/313_v343_make_runner.py",
        "frozen_source": "scripts/110_pusht_lbx.py",
        "frozen_source_sha256": sha(src.encode()),
        "derived": "scripts/314_pusht_pbma.py",
        "derived_sha256": sha(txt.encode()),
        "preregistration_sha256": sha(open(SPEC, "rb").read()),
        "n_substitutions": len(SUBS),
        "substitutions": rec,
        "episodes_run": 0,
        "guarantees": [
            "Every anchor occurred exactly once in frozen 110.",
            "No W / objective / trigger / action / EXEC / horizon change.",
            "OFF path (--pbma absent) preserves frozen control behaviour; "
            "verified separately by v343_bit_identity.json.",
            "The replica simulator is restored via bcp.set_state(s, st) "
            "after marginalisation so downstream logic is unchanged.",
        ],
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(cert, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("derived", cert["derived"], "sha256", cert["derived_sha256"])
    print("frozen source sha256", cert["frozen_source_sha256"])
    print("substitutions", len(SUBS), "episodes run 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
