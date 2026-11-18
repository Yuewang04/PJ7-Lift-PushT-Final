#!/usr/bin/env bash
# v3.43 Stage-0 CAL: 40 FRESH seeds, permanently excluded from all effects.
# Also runs the OFF-path bit-identity probe on 4 of those CAL seeds.
# Seeds declared in FROZEN 312_v343_spec.py.
set -uo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
export CUDA_VISIBLE_DEVICES=1
# Runtime fix (disclosed in v343_runtime_env_note.json): the first launch
# let OpenBLAS spawn 128 threads per process x 7 processes = 898 threads on
# a 152-core host (load 548), so no episode finished in 4 minutes.  This is
# a THREAD-CONFIG fix only: seeds, mechanism, criteria and Tier unchanged.
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
PY=.venv_pusht/bin/python
CAL=$(seq 88000 88039 | tr '\n' ' ')
BIT=$(seq 88000 88003 | tr '\n' ' ')

pids=()
job() {
  local tag="$1"; shift
  ( "$@" --seeds $CAL --label "V343_CAL_${tag}" \
      --out "06_pusht/v343_cal_${tag}.json" \
      > "logs/v343_cal_${tag}.log" 2>&1 ) &
  pids+=($!)
}

job OFF $PY scripts/110_pusht_lbx.py
job ON  $PY scripts/314_pusht_pbma.py --pbma

# OFF path of the derived runner MUST be bit-identical to frozen 110.
( $PY scripts/314_pusht_pbma.py --seeds $BIT --label V343_BIT \
    --out "06_pusht/v343_bit_identity.json" \
    > "logs/v343_bit.log" 2>&1 ) &
pids+=($!)

rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
echo "rc=$rc files=$(ls 06_pusht/v343_cal_*.json 2>/dev/null | wc -l) end=$(date -Is)" \
  > logs/v343_cal_done.txt
echo "=== V343 CAL DONE ==="
cat logs/v343_cal_done.txt
for f in 06_pusht/v343_cal_*.json; do
  printf "%-42s " "$f"
  grep -o '"n_success": [0-9]*' "$f" | tail -1
done
exit "$rc"
