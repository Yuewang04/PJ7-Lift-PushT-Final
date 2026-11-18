#!/usr/bin/env bash
# v3.49 descriptive shards: CAL / D1 / D2, four 10-seed shards each.
# CAL is PERMANENTLY EXCLUDED; D1/D2 are descriptive ONLY, never a gate.
# Every shard is paired OFF/ON on identical seeds.  Never re-runs an
# existing output (run_v349_paired.sh refuses).
set -euo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
PAIRED=scripts/run_v349_paired.sh
mkdir -p logs
I_ARG="${1:-ALL}"
if [ "$I_ARG" = "ALL" ]; then INDICES="0 1 2 3"; else INDICES="$I_ARG"; fi
for I in $INDICES; do
  LO=$((I * 10)); HI=$((LO + 10))
  for P in CAL D1 D2; do
    case "$P" in
      CAL) BASE=95100 ;;
      D1)  BASE=95200 ;;
      D2)  BASE=95300 ;;
    esac
    SEEDS=$(seq $((BASE + LO)) $((BASE + HI - 1)))
    OFF="06_pusht/v349_${P}_OFF_s${I}.json"
    ON="06_pusht/v349_${P}_ON_s${I}.json"
    echo "=== DEV SHARD $P s$I [$SEEDS] ==="
    bash "$PAIRED" "$OFF" "$ON" $SEEDS
  done
done
echo "V349 DEV SHARDS DONE"
