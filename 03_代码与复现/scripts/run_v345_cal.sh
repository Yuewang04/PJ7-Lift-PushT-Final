#!/usr/bin/env bash
# v3.45 Stage-0 CAL: 40 FRESH seeds, PERMANENTLY EXCLUDED from the effect.
# Also runs the OFF-path bit-identity probe on 4 CAL seeds.
# Seed pools declared in the FROZEN 341_v345_spec.py pre-registration.
set -uo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
export CUDA_VISIBLE_DEVICES=1
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
PY=.venv_pusht/bin/python
CAL=$(seq 91100 91139 | tr '\n' ' ')
BIT=$(seq 91100 91103 | tr '\n' ' ')

pids=()
job() {
  local tag="$1"; shift
  ( "$@" --seeds $CAL --label "V345_CAL_${tag}" \
      --out "06_pusht/v345_cal_${tag}.json" \
      > "logs/v345_cal_${tag}.log" 2>&1 ) &
  pids+=($!)
}
job OFF $PY scripts/110_pusht_lbx.py
job ON  $PY scripts/350_pusht_orb.py --orb

# OFF path of the derived runner MUST be bit-identical to frozen 110.
( $PY scripts/350_pusht_orb.py --seeds $BIT --label V345_BIT \
    --out "06_pusht/v345_bit_identity.json" \
    > "logs/v345_bit.log" 2>&1 ) &
pids+=($!)

rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
echo "rc=$rc files=$(ls 06_pusht/v345_cal_*.json 2>/dev/null | wc -l) end=$(date -Is)" \
  > logs/v345_cal_done.txt
echo "=== V345 CAL DONE ==="
cat logs/v345_cal_done.txt
for f in 06_pusht/v345_cal_*.json; do
  printf "%-42s " "$f"
  grep -o '"n_success": [0-9]*' "$f" | tail -1
done
exit "$rc"
