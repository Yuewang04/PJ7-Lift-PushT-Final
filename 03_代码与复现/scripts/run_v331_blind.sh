#!/usr/bin/env bash
# Stage-2 blind for v3.31 PPRS.  4 arms x 40 completely fresh paired seeds.
# The chosen (delta, window) is READ from the frozen Stage-1 selection file;
# this script NEVER chooses or tunes an arm.
set -euo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
       NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
       SDL_VIDEODRIVER=dummy
PY=.venv_pusht/bin/python
SPEC=06_pusht/v331_pprs_preregistration.json
SELF=06_pusht/v331_dev_selection.json
TAUF=06_pusht/v331_selected_arm.txt
LOG=logs/v331_blind_run.log

echo "spec_sha256 $(sha256sum "$SPEC" | cut -d' ' -f1)" > "$LOG"
echo "selection_sha256 $(sha256sum "$SELF" | cut -d' ' -f1)" >> "$LOG"
read ARM DELTA WINDOW < "$TAUF"
echo "selected_arm $ARM delta $DELTA window $WINDOW" >> "$LOG"
echo "started $(date -Is)" >> "$LOG"

B1=$(seq 35000 35039 | tr '\n' ' ')
B2=$(seq 36000 36039 | tr '\n' ' ')

$PY scripts/110_pusht_lbx.py --seeds $B1 --label B1_OFF \
    --out 06_pusht/v331_B1_OFF.json > logs/v331_B1_OFF.log 2>&1 &
$PY scripts/168_pusht_pprs.py --seeds $B1 --pprs-mode on \
    --pprs-delta "$DELTA" --pprs-window "$WINDOW" \
    --label B1_PPRS --out 06_pusht/v331_B1_PPRS.json \
    > logs/v331_B1_PPRS.log 2>&1 &
$PY scripts/110_pusht_lbx.py --seeds $B2 --label B2_OFF \
    --out 06_pusht/v331_B2_OFF.json > logs/v331_B2_OFF.log 2>&1 &
$PY scripts/168_pusht_pprs.py --seeds $B2 --pprs-mode on \
    --pprs-delta "$DELTA" --pprs-window "$WINDOW" \
    --label B2_PPRS --out 06_pusht/v331_B2_PPRS.json \
    > logs/v331_B2_PPRS.log 2>&1 &
wait
echo "finished $(date -Is)" >> "$LOG"
for f in 06_pusht/v331_B1_*.json 06_pusht/v331_B2_*.json; do
  echo "  $(basename "$f") $($PY -c "import json,sys;d=json.load(open(sys.argv[1]));print(d['n_success'],'/',d['n'])" "$f")" >> "$LOG"
done
echo "rc=0" > logs/v331_blind_done.txt
echo "BLIND DONE"
