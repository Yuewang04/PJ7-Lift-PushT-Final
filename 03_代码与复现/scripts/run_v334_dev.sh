#!/usr/bin/env bash
# v3.34 RFC Stage-1 DEV: 8 real 40-seed evaluation arms, two independent
# pools.  No statistics are computed here; the DEV selector is a separate
# ZERO-episode script.  All 19 calibration/sanity episodes were already run
# BEFORE the spec freeze on the PERMANENTLY EXCLUDED seeds 47000..47007;
# this script runs NO calibration episode.
set -u
cd /personal/wy/13_PJ7_Lift_ACT || exit 1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
       NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 SDL_VIDEODRIVER=dummy
PY=.venv_pusht/bin/python
AUD=.venv/bin/python
SPEC=06_pusht/v334_rfc_preregistration.json
D1=$(seq 48000 48039)
D2=$(seq 49000 49039)

echo "=== v3.34 DEV start $(date -Is) ===" > logs/v334_dev_run.log
$AUD scripts/197_write_v334_spec.py --check >> logs/v334_dev_run.log 2>&1
grep -q "V334 SPEC CHECK PASS" logs/v334_dev_run.log || {
    echo "SPEC CHECK FAILED"; exit 1; }
sha256sum "$SPEC" 06_pusht/v334_runner_derivation.json \
    06_pusht/v334_bit_identity.json 06_pusht/v334_rfc_diagnosis.json \
    >> logs/v334_dev_run.log
sha256sum scripts/110_pusht_lbx.py scripts/195_pusht_rfc.py \
    >> logs/v334_dev_run.log

echo "--- pre-freeze calibration artefacts ---" >> logs/v334_dev_run.log
for M in gain cliff full; do
  test -s "06_pusht/v334_sanity_$M.json" || {
      echo "SANITY MISSING for $M"; exit 1; }
done
test -s 06_pusht/v334_cal_off110.json || {
    echo "CAL OFF110 MISSING"; exit 1; }
test -s 06_pusht/v334_cal_rfcoff.json || {
    echo "CAL RFCOFF MISSING"; exit 1; }
echo "calibration_artefacts_ok 5/5" >> logs/v334_dev_run.log

echo "--- launching 8 DEV arms ---" >> logs/v334_dev_run.log
$PY scripts/110_pusht_lbx.py --seeds $D1 --label D1_OFF_110 \
    --out 06_pusht/v334_D1_OFF_110.json >> logs/v334_dev_run.log 2>&1 &
for M in gain cliff full; do
  A=$(echo "$M" | tr '[:lower:]' '[:upper:]')
  $PY scripts/195_pusht_rfc.py --seeds $D1 --rfc-mode "$M" \
      --label "D1_RFC_$A" --out "06_pusht/v334_D1_RFC_$A.json" \
      >> logs/v334_dev_run.log 2>&1 &
done

$PY scripts/110_pusht_lbx.py --seeds $D2 --label D2_OFF_110 \
    --out 06_pusht/v334_D2_OFF_110.json >> logs/v334_dev_run.log 2>&1 &
for M in gain cliff full; do
  A=$(echo "$M" | tr '[:lower:]' '[:upper:]')
  $PY scripts/195_pusht_rfc.py --seeds $D2 --rfc-mode "$M" \
      --label "D2_RFC_$A" --out "06_pusht/v334_D2_RFC_$A.json" \
      >> logs/v334_dev_run.log 2>&1 &
done

wait
echo "=== v3.34 DEV end $(date -Is) ===" >> logs/v334_dev_run.log
n=$(ls 06_pusht/v334_D?_*.json 2>/dev/null | wc -l)
echo "dev_json_files $n" >> logs/v334_dev_run.log
echo "rc=0 files=$n end=$(date -Is)" > logs/v334_dev_done.txt
tail -14 logs/v334_dev_run.log
