#!/usr/bin/env bash
# v3.46 Stage-0 technical PROBE (NOT effect seeds).
# 92000..92004 from the FROZEN 361 pre-registration PROBE pool.
#  (a) frozen 110 baseline
#  (b) derived 370 with --tbf ABSENT  -> must be bit-identical to (a)
#  (c) derived 370 with --tbf PRESENT -> mechanism activation self-check
set -uo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
export CUDA_VISIBLE_DEVICES=1
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
PY=.venv_pusht/bin/python
S=$(seq 92000 92004 | tr '\n' ' ')
pids=()
( $PY scripts/110_pusht_lbx.py --seeds $S --label V346_PROBE_FROZEN \
    --out 06_pusht/v346_probe_frozen.json \
    > logs/v346_probe_frozen.log 2>&1 ) & pids+=($!)
( $PY scripts/370_pusht_tbf.py --seeds $S --label V346_PROBE_OFF \
    --out 06_pusht/v346_probe_off.json \
    > logs/v346_probe_off.log 2>&1 ) & pids+=($!)
( $PY scripts/370_pusht_tbf.py --tbf --seeds $S --label V346_PROBE_ON \
    --out 06_pusht/v346_probe_on.json \
    > logs/v346_probe_on.log 2>&1 ) & pids+=($!)
rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
echo "rc=$rc end=$(date -Is)" > logs/v346_probe_done.txt
echo "=== V346 PROBE DONE ==="
cat logs/v346_probe_done.txt
for f in 06_pusht/v346_probe_*.json; do
  printf "%-46s " "$f"
  grep -o '"n_success": [0-9]*' "$f" | tail -1
done
exit "$rc"
