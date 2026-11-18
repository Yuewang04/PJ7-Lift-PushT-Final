#!/usr/bin/env bash
# v3.49 UNIQUE pre-registered blind test, one 10-seed shard of B1 and B2.
# usage: bash run_v349_blind_shard.sh 0|1|2|3
# Guard: the one-and-only blind start marker MUST exist; this shard refuses
# to overwrite any of its own outputs.  No outcome-dependent logic here.
set -euo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
I="${1:?usage: run_v349_blind_shard.sh 0|1|2|3}"
case "$I" in 0|1|2|3) ;; *) echo "REFUSE: bad shard index $I" >&2; exit 1 ;; esac
MARK=06_pusht/v349_blind_started.json
[ -f "$MARK" ] || { echo "REFUSE: blind start marker missing" >&2; exit 1; }
LO=$((I * 10)); HI=$((LO + 10))
B1=$(seq $((95400 + LO)) $((95400 + HI - 1)))
B2=$(seq $((95500 + LO)) $((95500 + HI - 1)))
for F in "06_pusht/v349_B1_OFF_s${I}.json" \
         "06_pusht/v349_B1_ON_s${I}.json" \
         "06_pusht/v349_B2_OFF_s${I}.json" \
         "06_pusht/v349_B2_ON_s${I}.json"; do
  [ ! -f "$F" ] || { echo "REFUSE: blind output already exists: $F" >&2; exit 1; }
done
PAIRED=scripts/run_v349_paired.sh
echo "=== BLIND SHARD $I B1 [$B1] ==="
bash "$PAIRED" "06_pusht/v349_B1_OFF_s${I}.json" \
               "06_pusht/v349_B1_ON_s${I}.json" $B1
echo "=== BLIND SHARD $I B2 [$B2] ==="
bash "$PAIRED" "06_pusht/v349_B2_OFF_s${I}.json" \
               "06_pusht/v349_B2_ON_s${I}.json" $B2
echo "BLIND SHARD $I DONE"
