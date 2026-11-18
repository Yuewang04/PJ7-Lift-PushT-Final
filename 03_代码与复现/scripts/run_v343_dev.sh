#!/usr/bin/env bash
# v3.43 Stage-1 DEV: 2 pools x 40 FRESH seeds x 2 arms, paired.
# DESCRIPTIVE ONLY.  This is NOT a stopping rule and is NOT the primary
# effect estimate; the blind test is run regardless of what DEV shows.
set -uo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
export CUDA_VISIBLE_DEVICES=1
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
PY=.venv_pusht/bin/python
D1=$(seq 88100 88139 | tr '\n' ' ')
D2=$(seq 88200 88239 | tr '\n' ' ')

pids=()
job() {
  local pool="$1" tag="$2"; shift 2
  ( "$@" --label "V343_${pool}_${tag}" \
      --out "06_pusht/v343_${pool}_${tag}.json" \
      > "logs/v343_dev_${pool}_${tag}.log" 2>&1 ) &
  pids+=($!)
}

for P in D1 D2; do
  eval "S=\$$P"
  job "$P" OFF $PY scripts/110_pusht_lbx.py --seeds $S
  job "$P" ON  $PY scripts/314_pusht_pbma.py --pbma --seeds $S
done

rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
echo "rc=$rc files=$(ls 06_pusht/v343_D?_*.json 2>/dev/null | wc -l) end=$(date -Is)" \
  > logs/v343_dev_done.txt
echo "=== V343 DEV DONE ==="
cat logs/v343_dev_done.txt
for f in 06_pusht/v343_D?_*.json; do
  printf "%-42s " "$f"
  grep -o '"n_success": [0-9]*' "$f" | tail -1
done
exit "$rc"
