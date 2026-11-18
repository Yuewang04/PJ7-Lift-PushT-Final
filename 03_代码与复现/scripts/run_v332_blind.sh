#!/usr/bin/env bash
# v3.32 TIP Stage-2: ONE pre-registered blind test on 80 brand-new paired
# seeds.  The arm is READ from the frozen DEV-selection file; this script
# never chooses, ranks or re-opens anything.
set -u
cd /personal/wy/13_PJ7_Lift_ACT || exit 1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
       NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 SDL_VIDEODRIVER=dummy
PY=.venv_pusht/bin/python
AUD=.venv/bin/python
ARMF=06_pusht/v332_selected_arm.txt
SEL=06_pusht/v332_dev_selection.json
B1="40000 40001 40002 40003 40004 40005 40006 40007 40008 40009 40010 40011 40012 40013 40014 40015 40016 40017 40018 40019 40020 40021 40022 40023 40024 40025 40026 40027 40028 40029 40030 40031 40032 40033 40034 40035 40036 40037 40038 40039"
B2="41000 41001 41002 41003 41004 41005 41006 41007 41008 41009 41010 41011 41012 41013 41014 41015 41016 41017 41018 41019 41020 41021 41022 41023 41024 41025 41026 41027 41028 41029 41030 41031 41032 41033 41034 41035 41036 41037 41038 41039"

read -r ARM MODE < "$ARMF"
echo "=== v3.32 BLIND start $(date -Is) ===" > logs/v332_blind_run.log
echo "selected_arm  $ARM" >> logs/v332_blind_run.log
echo "selected_mode $MODE" >> logs/v332_blind_run.log
sha256sum 06_pusht/v332_tip_preregistration.json "$SEL" "$ARMF" \
    >> logs/v332_blind_run.log
sha256sum scripts/110_pusht_lbx.py scripts/176_pusht_tip.py \
    >> logs/v332_blind_run.log
echo "--- launching 4 arms ---" >> logs/v332_blind_run.log

$PY scripts/110_pusht_lbx.py --seeds $B1 --label B1_OFF_110 \
    --out 06_pusht/v332_B1_OFF_110.json >> logs/v332_blind_run.log 2>&1 &
$PY scripts/176_pusht_tip.py --seeds $B1 --tip-mode "$MODE" \
    --tip-k 72 --tip-iou-min 0.55 --label B1_TIP \
    --out 06_pusht/v332_B1_TIP.json >> logs/v332_blind_run.log 2>&1 &
$PY scripts/110_pusht_lbx.py --seeds $B2 --label B2_OFF_110 \
    --out 06_pusht/v332_B2_OFF_110.json >> logs/v332_blind_run.log 2>&1 &
$PY scripts/176_pusht_tip.py --seeds $B2 --tip-mode "$MODE" \
    --tip-k 72 --tip-iou-min 0.55 --label B2_TIP \
    --out 06_pusht/v332_B2_TIP.json >> logs/v332_blind_run.log 2>&1 &

wait
echo "=== v3.32 BLIND end $(date -Is) ===" >> logs/v332_blind_run.log
n=$(ls 06_pusht/v332_B?_*.json 2>/dev/null | wc -l)
echo "blind_json_files $n" >> logs/v332_blind_run.log
echo "rc=0 arm=$ARM mode=$MODE files=$n end=$(date -Is)" \
    > logs/v332_blind_done.txt
tail -9 logs/v332_blind_run.log
