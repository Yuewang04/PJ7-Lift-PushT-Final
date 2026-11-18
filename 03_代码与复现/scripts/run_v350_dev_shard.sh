#!/usr/bin/env bash
# v3.50 descriptive CAL/D1/D2 shards. usage: bash run_v350_dev_shard.sh I
# I in 0..3 (or ALL). CAL is PERMANENTLY EXCLUDED; D1/D2 are DESCRIPTIVE ONLY.
set -euo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
       NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
ARG="${1:?need shard index 0..3 or ALL}"
if [ "$ARG" = "ALL" ]; then IDX="0 1 2 3"; else IDX="$ARG"; fi
mkdir -p logs
for I in $IDX; do
  for POOL in CAL D1 D2; do
    case "$POOL" in
      CAL) BASE=96100 ;; D1) BASE=96200 ;; D2) BASE=96300 ;;
    esac
    S0=$((BASE + I * 10))
    SEEDS=$(seq "$S0" $((S0 + 9)))
    OFF="06_pusht/v350_${POOL}_OFF_s${I}.json"
    ON="06_pusht/v350_${POOL}_ON_s${I}.json"
    if [ -f "$OFF" ] || [ -f "$ON" ]; then
      echo "REFUSE: output already exists: $OFF / $ON" >&2; exit 1
    fi
    bash scripts/run_v350_paired.sh "$OFF" "$ON" $SEEDS
  done
done
echo "DEV SHARD V350 DONE $ARG"
