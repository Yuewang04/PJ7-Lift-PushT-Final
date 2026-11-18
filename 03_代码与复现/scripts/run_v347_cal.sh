#!/usr/bin/env bash
# v3.47 CAL: 93200..93239. PERMANENTLY EXCLUDED from the effect.
# Described once, never used as a stopping rule, never merged into main effect.
set -uo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
export CUDA_VISIBLE_DEVICES=1
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
PY=.venv_pusht/bin/python
S=$(seq 93200 93239 | tr '\n' ' ')
pids=()
( $PY scripts/110_pusht_lbx.py --seeds $S --label V347_CAL_OFF \
    --out 06_pusht/v347_CAL_OFF.json \
    > logs/v347_cal_off.log 2>&1 ) & pids+=($!)
( $PY scripts/380_pusht_cep.py --cep --seeds $S --label V347_CAL_ON \
    --out 06_pusht/v347_CAL_ON.json \
    > logs/v347_cal_on.log 2>&1 ) & pids+=($!)
rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
echo "rc=$rc end=$(date -Is)" > logs/v347_cal_done.txt
echo "=== V347 CAL DONE (PERMANENTLY EXCLUDED) ==="
cat logs/v347_cal_done.txt
exit "$rc"
