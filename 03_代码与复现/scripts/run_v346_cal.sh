#!/usr/bin/env bash
# v3.46 Stage-0 CAL: 40 FRESH seeds, PERMANENTLY EXCLUDED from the effect.
# Seed pool declared in FROZEN 361_v346_spec.py (92100..92139).
# OFF = frozen 110 ; ON = derived 370 with --tbf.
set -uo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
export CUDA_VISIBLE_DEVICES=1
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
PY=.venv_pusht/bin/python
CAL=$(seq 92100 92139 | tr '\n' ' ')
pids=()
( $PY scripts/110_pusht_lbx.py --seeds $CAL --label V346_CAL_OFF \
    --out 06_pusht/v346_cal_OFF.json \
    > logs/v346_cal_OFF.log 2>&1 ) & pids+=($!)
( $PY scripts/370_pusht_tbf.py --tbf --seeds $CAL --label V346_CAL_ON \
    --out 06_pusht/v346_cal_ON.json \
    > logs/v346_cal_ON.log 2>&1 ) & pids+=($!)
rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
echo "rc=$rc files=$(ls 06_pusht/v346_cal_*.json 2>/dev/null | wc -l) end=$(date -Is)" \
  > logs/v346_cal_done.txt
echo "=== V346 CAL DONE ==="
cat logs/v346_cal_done.txt
for f in 06_pusht/v346_cal_*.json; do
  printf "%-42s " "$f"
  grep -o '"n_success": [0-9]*' "$f" | tail -1
done
exit "$rc"
