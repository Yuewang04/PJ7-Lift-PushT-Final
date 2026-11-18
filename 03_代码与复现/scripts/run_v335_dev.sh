#!/usr/bin/env bash
# v3.35 ASR Stage-1 DEV: 8 real 40-seed evaluation arms, two independent
# pools.  No statistics are computed here; the DEV selector is a separate
# ZERO-episode script.  All 22 calibration/sanity episodes were already run
# BEFORE the spec freeze on the PERMANENTLY EXCLUDED seeds 52000..52007;
# this script runs NO calibration episode.
set -u
cd /personal/wy/13_PJ7_Lift_ACT || exit 1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
       NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 SDL_VIDEODRIVER=dummy
PY=.venv_pusht/bin/python
AUD=.venv/bin/python
SPEC=06_pusht/v335_asr_preregistration.json
D1=$(seq 53000 53039)
D2=$(seq 54000 54039)

echo "=== v3.35 DEV start $(date -Is) ===" > logs/v335_dev_run.log
$AUD scripts/207_write_v335_spec.py --check >> logs/v335_dev_run.log 2>&1
grep -q "V335 SPEC CHECK PASS" logs/v335_dev_run.log || {
    echo "SPEC CHECK FAILED"; exit 1; }
sha256sum "$SPEC" 06_pusht/v335_runner_derivation.json \
    06_pusht/v335_bit_identity.json 06_pusht/v335_activation.json \
    06_pusht/v335_failure_attribution.json >> logs/v335_dev_run.log
sha256sum scripts/110_pusht_lbx.py scripts/205_pusht_asr.py \
    >> logs/v335_dev_run.log

echo "--- pre-freeze calibration artefacts ---" >> logs/v335_dev_run.log
for M in fine ladder adapt; do
  test -s "06_pusht/v335_sanity_$M.json" || {
      echo "SANITY MISSING for $M"; exit 1; }
done
test -s 06_pusht/v335_cal_off110.json || {
    echo "CAL OFF110 MISSING"; exit 1; }
test -s 06_pusht/v335_cal_asroff.json || {
    echo "CAL ASROFF MISSING"; exit 1; }
echo "calibration_artefacts_ok 5/5" >> logs/v335_dev_run.log

echo "--- launching 8 DEV arms ---" >> logs/v335_dev_run.log
$PY scripts/110_pusht_lbx.py --seeds $D1 --label D1_OFF_110 \
    --out 06_pusht/v335_D1_OFF_110.json >> logs/v335_dev_run.log 2>&1 &
for M in fine ladder adapt; do
  A=$(echo "$M" | tr '[:lower:]' '[:upper:]')
  $PY scripts/205_pusht_asr.py --seeds $D1 --asr-mode "$M" \
      --label "D1_ASR_$A" --out "06_pusht/v335_D1_ASR_$A.json" \
      >> logs/v335_dev_run.log 2>&1 &
done

$PY scripts/110_pusht_lbx.py --seeds $D2 --label D2_OFF_110 \
    --out 06_pusht/v335_D2_OFF_110.json >> logs/v335_dev_run.log 2>&1 &
for M in fine ladder adapt; do
  A=$(echo "$M" | tr '[:lower:]' '[:upper:]')
  $PY scripts/205_pusht_asr.py --seeds $D2 --asr-mode "$M" \
      --label "D2_ASR_$A" --out "06_pusht/v335_D2_ASR_$A.json" \
      >> logs/v335_dev_run.log 2>&1 &
done

wait
echo "=== v3.35 DEV end $(date -Is) ===" >> logs/v335_dev_run.log
n=$(ls 06_pusht/v335_D?_*.json 2>/dev/null | wc -l)
echo "dev_json_files $n" >> logs/v335_dev_run.log
echo "rc=0 files=$n end=$(date -Is)" > logs/v335_dev_done.txt
tail -14 logs/v335_dev_run.log
