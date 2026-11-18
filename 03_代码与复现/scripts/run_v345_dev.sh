#!/usr/bin/env bash
# v3.45 Stage-1 DEV: D1/D2, 40 paired seeds each.
# DESCRIPTIVE ONLY: is_gate=False, cannot stop the blind test, never merged
# into the primary effect.  The one blind test MUST run regardless.
set -uo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
export CUDA_VISIBLE_DEVICES=1
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
PY=.venv_pusht/bin/python
D1=$(seq 91200 91239 | tr '\n' ' ')
D2=$(seq 91300 91339 | tr '\n' ' ')

pids=()
job() {
  local P="$1"; local tag="$2"; shift 2
  eval "S=\$$P"
  ( "$@" --seeds $S --label "V345_${P}_${tag}" \
      --out "06_pusht/v345_${P}_${tag}.json" \
      > "logs/v345_dev_${P}_${tag}.log" 2>&1 ) &
  pids+=($!)
}
for P in D1 D2; do
  job "$P" OFF $PY scripts/110_pusht_lbx.py
  job "$P" ON  $PY scripts/350_pusht_orb.py --orb
done
rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
echo "rc=$rc files=$(ls 06_pusht/v345_D?_*.json 2>/dev/null | wc -l) end=$(date -Is)" \
  > logs/v345_dev_done.txt
echo "=== V345 DEV DONE (descriptive only) ==="
cat logs/v345_dev_done.txt
for f in 06_pusht/v345_D?_*.json; do
  printf "%-42s " "$f"
  grep -o '"n_success": [0-9]*' "$f" | tail -1
done
exit "$rc"
