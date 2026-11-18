#!/usr/bin/env bash
# v3.35 ASR Stage-2: ONE pre-registered blind test on 80 brand-new paired
# seeds.  The arm is READ from the frozen DEV-selection file; this script
# never chooses, ranks or re-opens anything.
set -u
cd /personal/wy/13_PJ7_Lift_ACT || exit 1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
       NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 SDL_VIDEODRIVER=dummy
PY=.venv_pusht/bin/python
ARMF=06_pusht/v335_selected_arm.txt
SEL=06_pusht/v335_dev_selection.json
SPEC=06_pusht/v335_asr_preregistration.json
B1=$(seq 55000 55039)
B2=$(seq 56000 56039)

read -r ARM MODE < "$ARMF"
echo "=== v3.35 BLIND start $(date -Is) ===" > logs/v335_blind_run.log
echo "selected_arm  $ARM" >> logs/v335_blind_run.log
echo "selected_mode $MODE" >> logs/v335_blind_run.log
sha256sum "$SPEC" "$SEL" "$ARMF" >> logs/v335_blind_run.log
sha256sum scripts/110_pusht_lbx.py scripts/205_pusht_asr.py \
    >> logs/v335_blind_run.log
echo "--- launching 4 arms ---" >> logs/v335_blind_run.log

$PY scripts/110_pusht_lbx.py --seeds $B1 --label B1_OFF_110 \
    --out 06_pusht/v335_B1_OFF_110.json >> logs/v335_blind_run.log 2>&1 &
$PY scripts/205_pusht_asr.py --seeds $B1 --asr-mode "$MODE" \
    --label B1_ASR --out 06_pusht/v335_B1_ASR.json \
    >> logs/v335_blind_run.log 2>&1 &
$PY scripts/110_pusht_lbx.py --seeds $B2 --label B2_OFF_110 \
    --out 06_pusht/v335_B2_OFF_110.json >> logs/v335_blind_run.log 2>&1 &
$PY scripts/205_pusht_asr.py --seeds $B2 --asr-mode "$MODE" \
    --label B2_ASR --out 06_pusht/v335_B2_ASR.json \
    >> logs/v335_blind_run.log 2>&1 &

wait
echo "=== v3.35 BLIND end $(date -Is) ===" >> logs/v335_blind_run.log
n=$(ls 06_pusht/v335_B?_*.json 2>/dev/null | wc -l)
echo "blind_json_files $n" >> logs/v335_blind_run.log
echo "rc=0 arm=$ARM mode=$MODE files=$n end=$(date -Is)" \
    > logs/v335_blind_done.txt
tail -9 logs/v335_blind_run.log
