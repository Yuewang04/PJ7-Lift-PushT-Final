#!/usr/bin/env bash
# v3.44 Stage-0 CAL: 40 FRESH seeds, permanently excluded from all effects.
# Also runs the OFF-path bit-identity probe on 4 of those CAL seeds.
# Seeds declared in FROZEN 325b_v344_revise.py (rev1).
set -uo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
export CUDA_VISIBLE_DEVICES=1
# Single-thread BLAS caps are the standard runtime configuration adopted
# after the v3.43 thread-oversubscription incident.  They change ONLY
# runtime thread counts, never seeds, mechanism, criteria or Tier.
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
PY=.venv_pusht/bin/python
CAL=$(seq 89100 89139 | tr '\n' ' ')
BIT=$(seq 89100 89103 | tr '\n' ' ')

pids=()
job() {
  local tag="$1"; shift
  ( "$@" --seeds $CAL --label "V344_CAL_${tag}" \
      --out "06_pusht/v344_cal_${tag}.json" \
      > "logs/v344_cal_${tag}.log" 2>&1 ) &
  pids+=($!)
}

job OFF $PY scripts/110_pusht_lbx.py
job ON  $PY scripts/328_pusht_tdb.py --tdb

# OFF path of the derived runner MUST be bit-identical to frozen 110.
( $PY scripts/328_pusht_tdb.py --seeds $BIT --label V344_BIT \
    --out "06_pusht/v344_bit_identity.json" \
    > "logs/v344_bit.log" 2>&1 ) &
pids+=($!)

rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
echo "rc=$rc files=$(ls 06_pusht/v344_cal_*.json 2>/dev/null | wc -l) end=$(date -Is)" \
  > logs/v344_cal_done.txt
echo "=== V344 CAL DONE ==="
cat logs/v344_cal_done.txt
for f in 06_pusht/v344_cal_*.json; do
  printf "%-42s " "$f"
  grep -o '"n_success": [0-9]*' "$f" | tail -1
done
exit "$rc"
