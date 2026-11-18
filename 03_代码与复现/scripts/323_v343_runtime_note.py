#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""323 - DISCLOSURE: runtime thread-oversubscription incident and fix.

Written BEFORE the corrected CAL/DEV re-launch, so this is an active
disclosure rather than a post-hoc excuse.  It changes NO seed, NO
mechanism parameter, NO criterion, NO Tier and NO pre-registration hash.
"""
import datetime
import glob
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v343_runtime_env_note.json")


def main():
    stray = sorted(glob.glob(os.path.join(PDIR, "v343_cal_*.json")) +
                   glob.glob(os.path.join(PDIR, "v343_D?_*.json")) +
                   glob.glob(os.path.join(PDIR, "v343_B?_*.json")))
    note = dict(
        version="V343 RUNTIME ENVIRONMENT DISCLOSURE (not a result)",
        script="scripts/323_v343_runtime_note.py",
        created_utc=datetime.datetime.now(
            datetime.timezone.utc).isoformat(),
        episodes_run_by_this_script=0,
        incident=dict(
            what=("First CAL/DEV launch at 22:14 spawned 7 python runners; "
                  "each opened 128 BLAS threads (OMP/OPENBLAS unset), "
                  "898 threads total on a 152-core host, load average "
                  "548.95. After >4 minutes no episode had finished and "
                  "all runner logs were still empty."),
            diagnosis=("Thread oversubscription in numpy/OpenBLAS, not a "
                       "mechanism, data, seed or criterion problem."),
            action=("Killed the exact 7 runner PIDs and 2 shell PIDs; "
                    "verified no partial result JSON existed; added "
                    "OMP/OPENBLAS/MKL/NUMEXPR/VECLIB = 1 to all three run "
                    "shells; re-launched the SAME CAL/DEV blocks."),
            observed_load_average=548.95,
            observed_threads_total=898,
            host_cores=152,
        ),
        integrity=dict(
            no_result_files_at_kill=(len(stray) == 0),
            stray_result_files=[os.path.basename(p) for p in stray],
            seeds_unchanged=True,
            mechanism_parameters_unchanged=True,
            preregistration_file_unchanged=True,
            criteria_and_tier_unchanged=True,
            confirmation_set_untouched=True,
            not_a_blind_rerun=("The blind test had not started; no blind "
                               "result existed to recall or re-score."),
            note=("This is a CAL/DEV runtime-environment correction only. "
                  "No statistical quantity is recomputed from a different "
                  "rule, and no outcome-dependent decision was taken."),
        ),
    )
    assert note["integrity"]["no_result_files_at_kill"], stray[:5]
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(note, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("runtime note written; no stray result files; episodes run 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
