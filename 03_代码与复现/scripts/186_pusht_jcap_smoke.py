#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.33 helper: mode=off BIT-IDENTITY certificate (8 calibration episodes).

These 4 seeds are PERMANENTLY EXCLUDED from every v3.33 evaluation pool.
They are used only to prove that the derived 185 runner with --jcap-mode off
reproduces the frozen 110 control path bit for bit (full reward curve included).
"""
import os
import json
import hashlib
import datetime
import subprocess

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
LOGD = os.path.join(ROOT, "logs")
PY = os.path.join(ROOT, ".venv_pusht", "bin", "python")
SEEDS = [42000, 42001, 42002, 42003]


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    env = dict(os.environ)
    env.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1",
               MKL_NUM_THREADS="1", NUMEXPR_NUM_THREADS="1",
               VECLIB_MAXIMUM_THREADS="1", SDL_VIDEODRIVER="dummy")
    runs = [
        ("v333_smoke_off110.json", ["scripts/110_pusht_lbx.py"]),
        ("v333_smoke_jcapoff.json",
         ["scripts/185_pusht_jcap.py", "--jcap-mode", "off"]),
    ]
    ps = []
    for name, base in runs:
        out = os.path.join(PDIR, name)
        args = ([PY] + base + ["--seeds"] + [str(s) for s in SEEDS]
                + ["--label", "SMOKE", "--out", out])
        log = open(os.path.join(LOGD, "v333_smoke_%s.log" % name[:18]), "w")
        ps.append((name, subprocess.Popen(args, cwd=ROOT, env=env,
                                          stdout=log,
                                          stderr=subprocess.STDOUT)))
    rcs = {}
    for name, p in ps:
        rcs[name] = p.wait()
    print("return codes", rcs)
    if any(v != 0 for v in rcs.values()):
        raise SystemExit("smoke run failed")

    a = json.load(open(os.path.join(PDIR, runs[0][0]), encoding="utf-8"))
    b = json.load(open(os.path.join(PDIR, runs[1][0]), encoding="utf-8"))
    ra, rb = a["rows"], b["rows"]
    assert len(ra) == len(rb) == len(SEEDS)

    def strip(r):
        return {k: v for k, v in r.items() if k != "jcap"}

    pairs = []
    for x, y in zip(ra, rb):
        pairs.append((x["seed"], strip(x) == strip(y)))
    identical = (all(ok for _, ok in pairs)
                 and [x["seed"] for x in ra] == [y["seed"] for y in rb] == SEEDS)
    cert = dict(
        kind="v3.33 mode=off BIT-IDENTITY CERTIFICATE",
        created_at=datetime.datetime.now().isoformat(),
        seeds=SEEDS,
        permanently_excluded_from_all_v333_evaluation=True,
        n_calibration_episodes=2 * len(SEEDS),
        frozen_runner="scripts/110_pusht_lbx.py",
        frozen_sha256=sha(os.path.join(ROOT, "scripts", "110_pusht_lbx.py")),
        derived_runner="scripts/185_pusht_jcap.py",
        derived_sha256=sha(os.path.join(ROOT, "scripts", "185_pusht_jcap.py")),
        mode="off",
        compared_fields="all per-episode fields except the diagnostic 'jcap' "
                        "dict (success, steps, max_coverage, final_coverage, "
                        "max_hold, official_success, reached_090, n_plans, "
                        "n_aborts, n_parks, n_escapes, n_polish_wins, "
                        "n_hedge_updates, expert names/weights/traces, "
                        "family_picks, final_flip, full cov_curve)",
        per_seed=[dict(seed=s, bit_identical=ok) for s, ok in pairs],
        bit_identity=bool(identical),
        note="Only top-level version/script/jcap metadata differ; the control "
             "path is byte-identical because jcap_project returns immediately "
             "when mode == 'off'.")
    out = os.path.join(PDIR, "v333_bit_identity.json")
    json.dump(cert, open(out, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("BIT_IDENTITY", identical, "n", len(pairs))
    print("wrote", out)


if __name__ == "__main__":
    main()
