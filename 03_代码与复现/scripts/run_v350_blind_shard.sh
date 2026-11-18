#!/usr/bin/env bash
# v3.50 UNIQUE pre-registered blind test. usage: bash run_v350_blind_shard.sh I
# I in 0..3. Refuses to run without the frozen blind-start marker and refuses
# to overwrite ANY existing B1/B2 output. Exactly one blind test, ever.
set -euo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
       NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
I="${1:?need shard index 0..3}"
if [ ! -f 06_pusht/v350_blind_started.json ]; then
  echo "REFUSE: v350_blind_started.json missing" >&2; exit 1
fi
mkdir -p logs
for POOL in B1 B2; do
  case "$POOL" in B1) BASE=96400 ;; B2) BASE=96500 ;; esac
  S0=$((BASE + I * 10))
  SEEDS=$(seq "$S0" $((S0 + 9)))
  OFF="06_pusht/v350_${POOL}_OFF_s${I}.json"
  ON="06_pusht/v350_${POOL}_ON_s${I}.json"
  if [ -f "$OFF" ] || [ -f "$ON" ]; then
    echo "REFUSE: this shard already ran: $OFF / $ON" >&2; exit 1
  fi
  echo "=== BLIND SHARD $I $POOL [$SEEDS] ==="
  bash scripts/run_v350_paired.sh "$OFF" "$ON" $SEEDS
done
echo "BLIND SHARD V350 $I DONE"
