#!/usr/bin/env bash
# v3.38 calibration on PERMANENTLY EXCLUDED seeds 68000..68007.
# Purpose ONLY: off-mode bit identity + proof that learned pose correction
# really fires.  NEVER used for DEV selection, blind testing or tuning.
set -euo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
PY=.venv_pusht/bin/python
CAL="68000 68001 68002 68003 68004 68005 68006 68007"

$PY scripts/110_pusht_lbx.py --seeds $CAL --label V338_OFF110 \
  --out 06_pusht/v338_cal_off110.json > logs/v338_cal_off110.log 2>&1

$PY scripts/266_pusht_pcd.py --seeds $CAL --pcd-alpha 0 \
  --label V338_PCD_OFF \
  --out 06_pusht/v338_cal_pcdoff.json > logs/v338_cal_pcdoff.log 2>&1

$PY scripts/266_pusht_pcd.py --seeds $CAL --pcd-alpha 0.35 \
  --label V338_PCD_LOW \
  --out 06_pusht/v338_cal_low.json > logs/v338_cal_low.log 2>&1
$PY scripts/266_pusht_pcd.py --seeds $CAL --pcd-alpha 0.70 \
  --label V338_PCD_MID \
  --out 06_pusht/v338_cal_mid.json > logs/v338_cal_mid.log 2>&1
$PY scripts/266_pusht_pcd.py --seeds $CAL --pcd-alpha 1.00 \
  --label V338_PCD_HIGH \
  --out 06_pusht/v338_cal_high.json > logs/v338_cal_high.log 2>&1

echo "rc=0 files=5 end=$(date -Is)" > logs/v338_cal_done.txt
echo "V338 CAL DONE"
cat logs/v338_cal_done.txt
