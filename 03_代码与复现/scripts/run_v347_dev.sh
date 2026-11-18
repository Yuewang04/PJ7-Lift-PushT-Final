#!/usr/bin/env bash
# v3.47 DEV: D1 93300..93339, D2 93400..93439.
# DESCRIPTIVE ONLY, NOT a stopping rule. The blind test MUST run regardless.
set -uo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
export CUDA_VISIBLE_DEVICES=1
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
PY=.venv_pusht/bin/python
D1=$(seq 93300 93339 | tr '\n' ' ')
D2=$(seq 93400 93439 | tr '\n' ' ')
pids=()
for P in D1 D2; do
  eval "S=\$$P"
  ( $PY scripts/110_pusht_lbx.py --seeds $S \
      --label "V347_${P}_OFF" --out "06_pusht/v347_${P}_OFF.json" \
      > "logs/v347_dev_${P}_OFF.log" 2>&1 ) & pids+=($!)
  ( $PY scripts/380_pusht_cep.py --cep --seeds $S \
      --label "V347_${P}_ON" --out "06_pusht/v347_${P}_ON.json" \
      > "logs/v347_dev_${P}_ON.log" 2>&1 ) & pids+=($!)
done
rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
echo "rc=$rc end=$(date -Is)" > logs/v347_dev_done.txt
echo "=== V347 DEV DONE (DESCRIPTIVE ONLY; BLIND MUST STILL RUN) ==="
cat logs/v347_dev_done.txt
exit "$rc"
