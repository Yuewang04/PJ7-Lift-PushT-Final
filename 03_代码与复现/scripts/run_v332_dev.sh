#!/usr/bin/env bash
# v3.32 TIP Stage-1 DEV: 9 real evaluation arms, two independent pools.
# Every arm is a genuine 40-seed PushT episode run.  No statistics are
# computed here; the DEV selector is a separate ZERO-episode script.
set -u
cd /personal/wy/13_PJ7_Lift_ACT || exit 1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
       NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 SDL_VIDEODRIVER=dummy
PY=.venv_pusht/bin/python
AUD=.venv/bin/python
SPEC=06_pusht/v332_tip_preregistration.json
D1="38000 38001 38002 38003 38004 38005 38006 38007 38008 38009 38010 38011 38012 38013 38014 38015 38016 38017 38018 38019 38020 38021 38022 38023 38024 38025 38026 38027 38028 38029 38030 38031 38032 38033 38034 38035 38036 38037 38038 38039"
D2="39000 39001 39002 39003 39004 39005 39006 39007 39008 39009 39010 39011 39012 39013 39014 39015 39016 39017 39018 39019 39020 39021 39022 39023 39024 39025 39026 39027 39028 39029 39030 39031 39032 39033 39034 39035 39036 39037 39038 39039"

echo "=== v3.32 DEV start $(date -Is) ===" > logs/v332_dev_run.log
$AUD scripts/177_write_v332_spec.py --check >> logs/v332_dev_run.log 2>&1
grep -q CHECK_OK logs/v332_dev_run.log || { echo "SPEC CHECK FAILED"; exit 1; }
sha256sum "$SPEC" >> logs/v332_dev_run.log
sha256sum scripts/110_pusht_lbx.py scripts/176_pusht_tip.py >> logs/v332_dev_run.log
echo "--- launching 9 arms ---" >> logs/v332_dev_run.log

$PY scripts/110_pusht_lbx.py --seeds $D1 --label D1_OFF_110 \
    --out 06_pusht/v332_D1_OFF_110.json >> logs/v332_dev_run.log 2>&1 &
$PY scripts/176_pusht_tip.py --seeds $D1 --tip-mode off \
    --tip-k 72 --tip-iou-min 0.55 --label D1_TIP_OFF \
    --out 06_pusht/v332_D1_TIP_OFF.json >> logs/v332_dev_run.log 2>&1 &
$PY scripts/176_pusht_tip.py --seeds $D1 --tip-mode flip \
    --tip-k 72 --tip-iou-min 0.55 --label D1_TIP_FLIP \
    --out 06_pusht/v332_D1_TIP_FLIP.json >> logs/v332_dev_run.log 2>&1 &
$PY scripts/176_pusht_tip.py --seeds $D1 --tip-mode angle \
    --tip-k 72 --tip-iou-min 0.55 --label D1_TIP_ANGLE \
    --out 06_pusht/v332_D1_TIP_ANGLE.json >> logs/v332_dev_run.log 2>&1 &
$PY scripts/176_pusht_tip.py --seeds $D1 --tip-mode full \
    --tip-k 72 --tip-iou-min 0.55 --label D1_TIP_FULL \
    --out 06_pusht/v332_D1_TIP_FULL.json >> logs/v332_dev_run.log 2>&1 &

$PY scripts/110_pusht_lbx.py --seeds $D2 --label D2_OFF_110 \
    --out 06_pusht/v332_D2_OFF_110.json >> logs/v332_dev_run.log 2>&1 &
$PY scripts/176_pusht_tip.py --seeds $D2 --tip-mode flip \
    --tip-k 72 --tip-iou-min 0.55 --label D2_TIP_FLIP \
    --out 06_pusht/v332_D2_TIP_FLIP.json >> logs/v332_dev_run.log 2>&1 &
$PY scripts/176_pusht_tip.py --seeds $D2 --tip-mode angle \
    --tip-k 72 --tip-iou-min 0.55 --label D2_TIP_ANGLE \
    --out 06_pusht/v332_D2_TIP_ANGLE.json >> logs/v332_dev_run.log 2>&1 &
$PY scripts/176_pusht_tip.py --seeds $D2 --tip-mode full \
    --tip-k 72 --tip-iou-min 0.55 --label D2_TIP_FULL \
    --out 06_pusht/v332_D2_TIP_FULL.json >> logs/v332_dev_run.log 2>&1 &

wait
echo "=== v3.32 DEV end $(date -Is) ===" >> logs/v332_dev_run.log
n=$(ls 06_pusht/v332_D?_*.json 2>/dev/null | wc -l)
echo "dev_json_files $n" >> logs/v332_dev_run.log
echo "rc=0 files=$n end=$(date -Is)" > logs/v332_dev_done.txt
tail -14 logs/v332_dev_run.log
