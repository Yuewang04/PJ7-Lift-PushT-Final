#!/usr/bin/env bash
# v3.33 JCAP Stage-2: ONE pre-registered blind test on 80 brand-new paired
# seeds.  The arm is READ from the frozen DEV-selection file; this script
# never chooses, ranks or re-opens anything.
set -u
cd /personal/wy/13_PJ7_Lift_ACT || exit 1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
       NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 SDL_VIDEODRIVER=dummy
PY=.venv_pusht/bin/python
AUD=.venv/bin/python
ARMF=06_pusht/v333_selected_arm.txt
SEL=06_pusht/v333_dev_selection.json
B1="45000 45001 45002 45003 45004 45005 45006 45007 45008 45009 45010 45011 45012 45013 45014 45015 45016 45017 45018 45019 45020 45021 45022 45023 45024 45025 45026 45027 45028 45029 45030 45031 45032 45033 45034 45035 45036 45037 45038 45039"
B2="46000 46001 46002 46003 46004 46005 46006 46007 46008 46009 46010 46011 46012 46013 46014 46015 46016 46017 46018 46019 46020 46021 46022 46023 46024 46025 46026 46027 46028 46029 46030 46031 46032 46033 46034 46035 46036 46037 46038 46039"

read -r ARM MODE < "$ARMF"
echo "=== v3.33 BLIND start $(date -Is) ===" > logs/v333_blind_run.log
echo "selected_arm  $ARM" >> logs/v333_blind_run.log
echo "selected_mode $MODE" >> logs/v333_blind_run.log
sha256sum 06_pusht/v333_jcap_preregistration.json "$SEL" "$ARMF" \
    >> logs/v333_blind_run.log
sha256sum scripts/110_pusht_lbx.py scripts/185_pusht_jcap.py \
    >> logs/v333_blind_run.log
echo "--- launching 4 arms ---" >> logs/v333_blind_run.log

$PY scripts/110_pusht_lbx.py --seeds $B1 --label B1_OFF_110 \
    --out 06_pusht/v333_B1_OFF_110.json >> logs/v333_blind_run.log 2>&1 &
$PY scripts/185_pusht_jcap.py --seeds $B1 --jcap-mode "$MODE" \
    --label B1_JCAP --out 06_pusht/v333_B1_JCAP.json \
    >> logs/v333_blind_run.log 2>&1 &
$PY scripts/110_pusht_lbx.py --seeds $B2 --label B2_OFF_110 \
    --out 06_pusht/v333_B2_OFF_110.json >> logs/v333_blind_run.log 2>&1 &
$PY scripts/185_pusht_jcap.py --seeds $B2 --jcap-mode "$MODE" \
    --label B2_JCAP --out 06_pusht/v333_B2_JCAP.json \
    >> logs/v333_blind_run.log 2>&1 &

wait
echo "=== v3.33 BLIND end $(date -Is) ===" >> logs/v333_blind_run.log
n=$(ls 06_pusht/v333_B?_*.json 2>/dev/null | wc -l)
echo "blind_json_files $n" >> logs/v333_blind_run.log
echo "rc=0 arm=$ARM mode=$MODE files=$n end=$(date -Is)" \
    > logs/v333_blind_done.txt
tail -9 logs/v333_blind_run.log
