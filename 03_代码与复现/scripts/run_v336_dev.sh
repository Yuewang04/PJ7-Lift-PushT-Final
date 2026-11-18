#!/usr/bin/env bash
# v3.36 PAM Stage-1 DEV: 8 real 40-seed evaluation arms, two independent
# pools.  No statistics and NO arm choice here; the selector is a separate
# ZERO-episode script.  All 22 calibration episodes were run BEFORE the
# spec freeze on PERMANENTLY EXCLUDED seeds 57000..57007.
set -u
cd /personal/wy/13_PJ7_Lift_ACT || exit 1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
       NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 SDL_VIDEODRIVER=dummy
PY=.venv_pusht/bin/python
AUD=.venv/bin/python
SPEC=06_pusht/v336_pam_preregistration.json
D1=$(seq 58000 58039)
D2=$(seq 59000 59039)

echo "=== v3.36 DEV start $(date -Is) ===" > logs/v336_dev_run.log
$AUD scripts/218_write_v336_spec.py --check >> logs/v336_dev_run.log 2>&1
grep -q "V336 SPEC CHECK PASS" logs/v336_dev_run.log || {
    echo "SPEC CHECK FAILED"; exit 1; }
sha256sum "$SPEC" 06_pusht/v336_runner_derivation.json \
    06_pusht/v336_bit_identity.json 06_pusht/v336_activation.json \
    06_pusht/v336_judge_conflict_diag.json >> logs/v336_dev_run.log
sha256sum scripts/110_pusht_lbx.py scripts/216_pusht_pam.py \
    >> logs/v336_dev_run.log

echo "--- pre-freeze calibration artefacts ---" >> logs/v336_dev_run.log
for M in low mid high; do
  test -s "06_pusht/v336_sanity_$M.json" || {
      echo "SANITY MISSING for $M"; exit 1; }
done
test -s 06_pusht/v336_cal_off110.json || {
    echo "CAL OFF110 MISSING"; exit 1; }
test -s 06_pusht/v336_cal_pamoff.json || {
    echo "CAL PAMOFF MISSING"; exit 1; }
echo "calibration_artefacts_ok 5/5" >> logs/v336_dev_run.log

echo "--- launching 8 DEV arms ---" >> logs/v336_dev_run.log
$PY scripts/110_pusht_lbx.py --seeds $D1 --label D1_OFF_110 \
    --out 06_pusht/v336_D1_OFF_110.json >> logs/v336_dev_run.log 2>&1 &
for M in low mid high; do
  A=$(echo "$M" | tr '[:lower:]' '[:upper:]')
  $PY scripts/216_pusht_pam.py --seeds $D1 --pam-mode "$M" \
      --label "D1_PAM_$A" --out "06_pusht/v336_D1_PAM_$A.json" \
      >> logs/v336_dev_run.log 2>&1 &
done

$PY scripts/110_pusht_lbx.py --seeds $D2 --label D2_OFF_110 \
    --out 06_pusht/v336_D2_OFF_110.json >> logs/v336_dev_run.log 2>&1 &
for M in low mid high; do
  A=$(echo "$M" | tr '[:lower:]' '[:upper:]')
  $PY scripts/216_pusht_pam.py --seeds $D2 --pam-mode "$M" \
      --label "D2_PAM_$A" --out "06_pusht/v336_D2_PAM_$A.json" \
      >> logs/v336_dev_run.log 2>&1 &
done

wait
echo "=== v3.36 DEV end $(date -Is) ===" >> logs/v336_dev_run.log
n=$(ls 06_pusht/v336_D?_*.json 2>/dev/null | wc -l)
echo "dev_json_files $n" >> logs/v336_dev_run.log
echo "rc=0 files=$n end=$(date -Is)" > logs/v336_dev_done.txt
tail -14 logs/v336_dev_run.log
