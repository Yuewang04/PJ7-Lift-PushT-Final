#!/usr/bin/env bash
# v3.49 paired OFF/ON runner for one 10-seed shard.
# usage: bash run_v349_paired.sh OUT_OFF OUT_ON SEED1 ... SEED10
# CAL / D1 / D2 are descriptive-or-excluded; B1 / B2 are the UNIQUE blind
# test and are guarded by run_v349_blind_shard.sh.  This script itself has NO
# outcome-dependent logic and never re-runs an existing output.
set -euo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
       NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
PY=.venv_pusht/bin/python
OUT_OFF="$1"; OUT_ON="$2"; shift 2
SEEDS="$*"
mkdir -p logs
if [ -f "$OUT_OFF" ] || [ -f "$OUT_ON" ]; then
  echo "REFUSE: output already exists: $OUT_OFF / $OUT_ON" >&2
  exit 1
fi
echo "=== PAIRED OFF: $OUT_OFF [$SEEDS] ==="
$PY scripts/434_pusht_ibc.py --seeds $SEEDS --label V349_OFF \
    --out "$OUT_OFF"
echo "=== PAIRED ON: $OUT_ON [$SEEDS] ==="
$PY scripts/434_pusht_ibc.py --ibc --seeds $SEEDS --label V349_ON \
    --out "$OUT_ON"
echo "PAIRED SHARD DONE $OUT_OFF $OUT_ON"
