#!/usr/bin/env bash
# Stage-1 DEV for v3.31 PPRS.  9 arms x 40 fresh seeds, all real episodes.
set -euo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
       NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
       SDL_VIDEODRIVER=dummy
PY=.venv_pusht/bin/python
SPEC=06_pusht/v331_pprs_preregistration.json
LOG=logs/v331_dev_run.log

echo "spec_sha256 $(sha256sum "$SPEC" | cut -d' ' -f1)" > "$LOG"
echo "started $(date -Is)" >> "$LOG"
$PY -c "import json;g=json.load(open('$SPEC'))['stage1_dev']['param_grid'];print('param_grid',json.dumps(g,sort_keys=True))" >> "$LOG"

grid() {
  .venv/bin/python -c "import json,sys;g=json.load(open('$SPEC'))['stage1_dev']['param_grid'][sys.argv[1]];print(g['delta'],g['window'])" "$1"
}
read LO_D LO_W <<< "$(grid PPRS_LO)"
read MI_D MI_W <<< "$(grid PPRS_MID)"
read HI_D HI_W <<< "$(grid PPRS_HI)"

D1=$(seq 33000 33039 | tr '\n' ' ')
D2=$(seq 34000 34039 | tr '\n' ' ')

$PY scripts/110_pusht_lbx.py --seeds $D1 --label D1_OFF_110 \
    --out 06_pusht/v331_D1_OFF_110.json > logs/v331_D1_OFF_110.log 2>&1 &
$PY scripts/168_pusht_pprs.py --seeds $D1 --pprs-mode off \
    --label D1_PPRS_OFF --out 06_pusht/v331_D1_PPRS_OFF.json \
    > logs/v331_D1_PPRS_OFF.log 2>&1 &
$PY scripts/168_pusht_pprs.py --seeds $D1 --pprs-mode on \
    --pprs-delta "$LO_D" --pprs-window "$LO_W" \
    --label D1_PPRS_LO --out 06_pusht/v331_D1_PPRS_LO.json \
    > logs/v331_D1_PPRS_LO.log 2>&1 &
$PY scripts/168_pusht_pprs.py --seeds $D1 --pprs-mode on \
    --pprs-delta "$MI_D" --pprs-window "$MI_W" \
    --label D1_PPRS_MID --out 06_pusht/v331_D1_PPRS_MID.json \
    > logs/v331_D1_PPRS_MID.log 2>&1 &
$PY scripts/168_pusht_pprs.py --seeds $D1 --pprs-mode on \
    --pprs-delta "$HI_D" --pprs-window "$HI_W" \
    --label D1_PPRS_HI --out 06_pusht/v331_D1_PPRS_HI.json \
    > logs/v331_D1_PPRS_HI.log 2>&1 &
$PY scripts/110_pusht_lbx.py --seeds $D2 --label D2_OFF_110 \
    --out 06_pusht/v331_D2_OFF_110.json > logs/v331_D2_OFF_110.log 2>&1 &
$PY scripts/168_pusht_pprs.py --seeds $D2 --pprs-mode on \
    --pprs-delta "$LO_D" --pprs-window "$LO_W" \
    --label D2_PPRS_LO --out 06_pusht/v331_D2_PPRS_LO.json \
    > logs/v331_D2_PPRS_LO.log 2>&1 &
$PY scripts/168_pusht_pprs.py --seeds $D2 --pprs-mode on \
    --pprs-delta "$MI_D" --pprs-window "$MI_W" \
    --label D2_PPRS_MID --out 06_pusht/v331_D2_PPRS_MID.json \
    > logs/v331_D2_PPRS_MID.log 2>&1 &
$PY scripts/168_pusht_pprs.py --seeds $D2 --pprs-mode on \
    --pprs-delta "$HI_D" --pprs-window "$HI_W" \
    --label D2_PPRS_HI --out 06_pusht/v331_D2_PPRS_HI.json \
    > logs/v331_D2_PPRS_HI.log 2>&1 &
wait
echo "finished $(date -Is)" >> "$LOG"
for f in 06_pusht/v331_D1_*.json 06_pusht/v331_D2_*.json; do
  echo "  $(basename "$f") $($PY -c "import json,sys;d=json.load(open(sys.argv[1]));print(d['n_success'],'/',d['n'])" "$f")" >> "$LOG"
done
echo "rc=0" > logs/v331_dev_done.txt
echo "DEV DONE"
