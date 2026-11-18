#!/usr/bin/env bash
# v3.59 ONE-BATCH submission of ALL 256 pre-registered shards.
# Hard rule from 764: NO intermediate inspection, NO conditional branch.
# H/DEV outcomes therefore CANNOT influence whether/how B1+B2 is executed.
set -euo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
mkdir -p logs
JOBS=logs/v359_jobs.txt
: > "$JOBS"
for POOL in H DEV B1 B2; do
  case "$POOL" in
    H)   BASE=3300000; NS=4  ;;
    DEV) BASE=3300100; NS=4  ;;
    B1)  BASE=3300200; NS=60 ;;
    B2)  BASE=3301000; NS=60 ;;
  esac
  for ARM in OFF510 ON; do
    for ((I=0; I<NS; I++)); do
      echo "$ARM $POOL $BASE $I" >> "$JOBS"
    done
  done
done
N=$(wc -l < "$JOBS")
echo "V359 ONE-BATCH SUBMISSION: $N shards, PAR=28, NO intermediate look"
if [ "$N" -ne 256 ]; then echo "bad shard count $N" >&2; exit 1; fi
cat "$JOBS" | xargs -P 28 -n 4 bash -c '
  ARM="$1"; POOL="$2"; BASE="$3"; I="$4"
  OUT="06_pusht/v359_${POOL}_${ARM}_s${I}.json"
  LOG="logs/v359_${POOL}_${ARM}_s${I}.log"
  if [ -f "$OUT" ]; then
    echo "SKIP (already exists) $POOL $ARM s$I"
  elif bash scripts/run_v359_shard.sh "$ARM" "$POOL" "$BASE" "$I" > "$LOG" 2>&1; then
    echo "DONE $POOL $ARM s$I"
  else
    echo "FAIL $POOL $ARM s$I"
    tail -6 "$LOG"
  fi
' _
echo "V359 ONE-BATCH FINISHED"
