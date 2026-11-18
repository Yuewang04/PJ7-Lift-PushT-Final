#!/usr/bin/env bash
# v3.26 UBS: 4 arms x 2 DEV pools, 8 independent processes, all launched
# ONLY after 06_pusht/v326_probe_spec.json has been frozen by script 133.
set -u
cd /personal/wy/13_PJ7_Lift_ACT || exit 1
mkdir -p logs

test -f 06_pusht/v326_probe_spec.json || { echo "SPEC MISSING"; exit 1; }

CAL=$(seq 18000 18039 | tr '\n' ' ')
GEN=$(seq 22000 22039 | tr '\n' ' ')

run_one() {
  local pool="$1" seeds="$2" arm="$3" mode="$4"
  .venv_pusht/bin/python scripts/132_pusht_ubs.py \
      --seeds $seeds \
      --ubs-mode "$mode" \
      --ubs-gap-hi 0.15 --ubs-n2-hi 18 --ubs-stall-th 55 \
      --label "V326_${pool}_${arm}" \
      --out "06_pusht/v326_probe_${pool}_${arm}.json" \
      > "logs/v326_${pool}_${arm}.log" 2>&1
  echo "DONE ${pool}_${arm} rc=$?" >> logs/v326_done.txt
}

: > logs/v326_done.txt
for spec in "OFF off" "GATE gate" "GATE_STALL gate_stall" "FIX_B3 fixed_b3"; do
  set -- $spec
  arm="$1"; mode="$2"
  run_one CAL "$CAL" "$arm" "$mode" &
  run_one GEN "$GEN" "$arm" "$mode" &
done
wait
echo "ALL DONE"
cat logs/v326_done.txt
