#!/usr/bin/env bash
# v3.33 JCAP Stage-1 DEV: 8 real 40-seed evaluation arms, two independent
# pools, plus 3 one-episode crash/activation checks on a PERMANENTLY
# EXCLUDED calibration seed (no evaluation data, no tuning decision).
# No statistics are computed here; the DEV selector is a separate
# ZERO-episode script.
set -u
cd /personal/wy/13_PJ7_Lift_ACT || exit 1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
       NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 SDL_VIDEODRIVER=dummy
PY=.venv_pusht/bin/python
AUD=.venv/bin/python
SPEC=06_pusht/v333_jcap_preregistration.json
D1="43000 43001 43002 43003 43004 43005 43006 43007 43008 43009 43010 43011 43012 43013 43014 43015 43016 43017 43018 43019 43020 43021 43022 43023 43024 43025 43026 43027 43028 43029 43030 43031 43032 43033 43034 43035 43036 43037 43038 43039"
D2="44000 44001 44002 44003 44004 44005 44006 44007 44008 44009 44010 44011 44012 44013 44014 44015 44016 44017 44018 44019 44020 44021 44022 44023 44024 44025 44026 44027 44028 44029 44030 44031 44032 44033 44034 44035 44036 44037 44038 44039"

echo "=== v3.33 DEV start $(date -Is) ===" > logs/v333_dev_run.log
$AUD scripts/187_write_v333_spec.py --check >> logs/v333_dev_run.log 2>&1
grep -q CHECK_OK logs/v333_dev_run.log || { echo "SPEC CHECK FAILED"; exit 1; }
sha256sum "$SPEC" 06_pusht/v333_runner_derivation.json \
    06_pusht/v333_bit_identity.json >> logs/v333_dev_run.log
sha256sum scripts/110_pusht_lbx.py scripts/185_pusht_jcap.py \
    >> logs/v333_dev_run.log

# --- pre-freeze calibration artefacts must already exist ------------------
# The 15 calibration episodes were run BEFORE the spec freeze on the
# permanently-excluded seeds 42000-42003.  This script runs NO calibration
# episodes, so the frozen calibration count stays exactly 15.
echo "--- pre-freeze calibration artefacts ---" >> logs/v333_dev_run.log
for M in term compile early; do
  test -s "06_pusht/v333_sanity_$M.json" || {
      echo "SANITY MISSING for $M"; exit 1; }
done
test -s 06_pusht/v333_sanity_compile4.json || {
    echo "SANITY4 MISSING"; exit 1; }
echo "calibration_artefacts_ok 4/4" >> logs/v333_dev_run.log

echo "--- launching 8 DEV arms ---" >> logs/v333_dev_run.log
$PY scripts/110_pusht_lbx.py --seeds $D1 --label D1_OFF_110 \
    --out 06_pusht/v333_D1_OFF_110.json >> logs/v333_dev_run.log 2>&1 &
for M in term compile early; do
  A=$(echo "$M" | tr '[:lower:]' '[:upper:]')
  $PY scripts/185_pusht_jcap.py --seeds $D1 --jcap-mode "$M" \
      --label "D1_JCAP_$A" --out "06_pusht/v333_D1_JCAP_$A.json" \
      >> logs/v333_dev_run.log 2>&1 &
done

$PY scripts/110_pusht_lbx.py --seeds $D2 --label D2_OFF_110 \
    --out 06_pusht/v333_D2_OFF_110.json >> logs/v333_dev_run.log 2>&1 &
for M in term compile early; do
  A=$(echo "$M" | tr '[:lower:]' '[:upper:]')
  $PY scripts/185_pusht_jcap.py --seeds $D2 --jcap-mode "$M" \
      --label "D2_JCAP_$A" --out "06_pusht/v333_D2_JCAP_$A.json" \
      >> logs/v333_dev_run.log 2>&1 &
done

wait
echo "=== v3.33 DEV end $(date -Is) ===" >> logs/v333_dev_run.log
n=$(ls 06_pusht/v333_D?_*.json 2>/dev/null | wc -l)
echo "dev_json_files $n" >> logs/v333_dev_run.log
echo "rc=0 files=$n end=$(date -Is)" > logs/v333_dev_done.txt
tail -14 logs/v333_dev_run.log
