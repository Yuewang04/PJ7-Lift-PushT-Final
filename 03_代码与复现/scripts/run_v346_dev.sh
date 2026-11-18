#!/usr/bin/env bash
# v3.46 Stage-1 DEV: two DESCRIPTIVE-ONLY pools (NOT a stopping rule).
# D1 92200..92239 / D2 92300..92339, frozen in 361_v346_spec.py.
set -uo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
export CUDA_VISIBLE_DEVICES=1
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
PY=.venv_pusht/bin/python
D1=$(seq 92200 92239 | tr '\n' ' ')
D2=$(seq 92300 92339 | tr '\n' ' ')
pids=()
for P in D1 D2; do
  eval "S=\$$P"
  ( $PY scripts/110_pusht_lbx.py --seeds $S \
      --label "V346_${P}_OFF" --out "06_pusht/v346_${P}_OFF.json" \
      > "logs/v346_dev_${P}_OFF.log" 2>&1 ) & pids+=($!)
  ( $PY scripts/370_pusht_tbf.py --tbf --seeds $S \
      --label "V346_${P}_ON" --out "06_pusht/v346_${P}_ON.json" \
      > "logs/v346_dev_${P}_ON.log" 2>&1 ) & pids+=($!)
done
rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
echo "rc=$rc files=$(ls 06_pusht/v346_D?_*.json 2>/dev/null | wc -l) end=$(date -Is)" \
  > logs/v346_dev_done.txt
echo "=== V346 DEV DONE ==="
cat logs/v346_dev_done.txt
for f in 06_pusht/v346_D?_*.json; do
  printf "%-42s " "$f"
  grep -o '"n_success": [0-9]*' "$f" | tail -1
done
if [ "$rc" -eq 0 ]; then
  echo "=== 364 descriptive (dev is NOT a gate) ==="
  .venv/bin/python scripts/364_v346_dev_descriptive.py || rc=1
fi
exit "$rc"
