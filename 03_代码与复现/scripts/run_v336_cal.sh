#!/usr/bin/env bash
# v3.36 PAM calibration: 22 episodes TOTAL, ALL on PERMANENTLY EXCLUDED seeds
# 57000..57007.  Runs BEFORE any preregistration freeze.  Produces NO arm
# choice and NO tuning decision.  Bit identity + activation are separate
# ZERO-episode certificate scripts.
set -u
cd /personal/wy/13_PJ7_Lift_ACT || exit 1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
       NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 SDL_VIDEODRIVER=dummy
PY=.venv_pusht/bin/python
AUD=.venv/bin/python
CAL=$(seq 57000 57007)
mkdir -p logs
echo "=== v3.36 CAL start $(date -Is) ===" > logs/v336_cal_run.log
sha256sum scripts/110_pusht_lbx.py scripts/216_pusht_pam.py \
    06_pusht/v336_runner_derivation.json 06_pusht/v336_judge_conflict_diag.json \
    >> logs/v336_cal_run.log

$PY scripts/110_pusht_lbx.py --seeds $CAL --label CAL_OFF_110 \
    --out 06_pusht/v336_cal_off110.json >> logs/v336_cal_run.log 2>&1 &
$PY scripts/216_pusht_pam.py --seeds $CAL --pam-mode off --label CAL_PAM_OFF \
    --out 06_pusht/v336_cal_pamoff.json >> logs/v336_cal_run.log 2>&1 &
for M in low mid high; do
  $PY scripts/216_pusht_pam.py --seeds 57006 57007 --pam-mode "$M" \
      --label "SANITY_$M" --out "06_pusht/v336_sanity_$M.json" \
      >> logs/v336_cal_run.log 2>&1 &
done
wait
$AUD scripts/217_pusht_pam_cal_certs.py >> logs/v336_cal_run.log 2>&1
RC=$?
echo "=== v3.36 CAL end $(date -Is) rc=$RC ===" >> logs/v336_cal_run.log
echo "rc=$RC end=$(date -Is)" > logs/v336_cal_done.txt
tail -12 logs/v336_cal_run.log
exit $RC
