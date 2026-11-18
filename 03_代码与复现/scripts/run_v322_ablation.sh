#!/bin/bash
# v3.22 MCL 16-seed DEV ablation.  Independent processes, one frozen script.
cd /personal/wy/13_PJ7_Lift_ACT || exit 1
S="18000 18001 18002 18003 18004 18005 18006 18007 18008 18009 18010 18011 18012 18013 18014 18015"

run_one() {
  local n="$1"; shift
  .venv_pusht/bin/python scripts/119_pusht_mcl.py \
      --seeds $S "$@" \
      --label "MCL_$n" \
      --out "06_pusht/v322_probe_$n.json" \
      > "/tmp/mcl_$n.log" 2>&1
}

run_one SOFT       --mcl-aggregate soft                       &
run_one GOAL       --mcl-goal                                 &
run_one SOFT_GOAL  --mcl-aggregate soft --mcl-goal           &
run_one SOFT_B3    --mcl-aggregate soft --lb-B 3             &
run_one GOAL_B3    --mcl-goal --lb-B 3                       &
run_one MACRO_SOFT --mcl-macro --mcl-aggregate soft          &
wait

for n in OFF SOFT GOAL SOFT_GOAL SOFT_B3 GOAL_B3 MACRO_SOFT; do
  echo "=== $n ==="
  tail -1 "/tmp/mcl_$n.log"
done
