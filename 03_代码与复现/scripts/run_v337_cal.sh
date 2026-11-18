#!/usr/bin/env bash
# v3.37 calibration on PERMANENTLY EXCLUDED seeds 62000..62007.
# Purpose ONLY: off-mode bit identity + proof that dose arms really reset.
# These seeds are NEVER used for DEV selection, blind testing or tuning.
set -euo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
PY=.venv_pusht/bin/python
CAL="62000 62001 62002 62003 62004 62005 62006 62007"

$PY scripts/110_pusht_lbx.py --seeds $CAL --label V337_OFF110 \
  --out 06_pusht/v337_cal_off110.json > logs/v337_cal_off110.log 2>&1

$PY scripts/242_pusht_rpr.py --seeds $CAL --rpr-mode off --label V337_RPR_OFF \
  --out 06_pusht/v337_cal_rproff.json > logs/v337_cal_rproff.log 2>&1

for M in low mid high; do
  $PY scripts/242_pusht_rpr.py --seeds $CAL --rpr-mode "$M" \
    --label "V337_RPR_${M}" \
    --out "06_pusht/v337_cal_${M}.json" > "logs/v337_cal_${M}.log" 2>&1
done

echo "rc=0 files=5 end=$(date -Is)" > logs/v337_cal_done.txt
echo "V337 CAL DONE"
cat logs/v337_cal_done.txt
