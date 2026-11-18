#!/usr/bin/env bash
# v3.39 calibration on PERMANENTLY EXCLUDED seeds 73000..73007.
# Purpose ONLY: off-mode bit identity + proof that CVR recovery really fires.
# NEVER used for DEV selection, blind testing or parameter tuning.
set -euo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
PY=.venv_pusht/bin/python
CAL="73000 73001 73002 73003 73004 73005 73006 73007"

$PY scripts/110_pusht_lbx.py --seeds $CAL --label V339_OFF110 \
  --out 06_pusht/v339_cal_off110.json > logs/v339_cal_off110.log 2>&1

$PY scripts/283_pusht_cvr.py --seeds $CAL --cvr-mode off \
  --label V339_CVR_OFF \
  --out 06_pusht/v339_cal_cvroff.json > logs/v339_cal_cvroff.log 2>&1

$PY scripts/283_pusht_cvr.py --seeds $CAL --cvr-mode low \
  --label V339_CVR_LOW \
  --out 06_pusht/v339_cal_low.json > logs/v339_cal_low.log 2>&1
$PY scripts/283_pusht_cvr.py --seeds $CAL --cvr-mode mid \
  --label V339_CVR_MID \
  --out 06_pusht/v339_cal_mid.json > logs/v339_cal_mid.log 2>&1
$PY scripts/283_pusht_cvr.py --seeds $CAL --cvr-mode high \
  --label V339_CVR_HIGH \
  --out 06_pusht/v339_cal_high.json > logs/v339_cal_high.log 2>&1

echo "rc=0 files=5 end=$(date -Is)" > logs/v339_cal_done.txt
echo "V339 CAL DONE"
cat logs/v339_cal_done.txt
