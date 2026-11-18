#!/usr/bin/env bash
# v3.37 Stage-2: the ONE AND ONLY pre-registered blind test.
# B1 65000..65039 / B2 66000..66039.  Refuses to start twice.
set -uo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
PY=.venv_pusht/bin/python
LOG=logs/v337_blind_run.log

if ls 06_pusht/v337_B?_*.json >/dev/null 2>&1; then
  echo "REFUSE: prior v337 blind results exist" | tee -a "$LOG"
  exit 1
fi

if ! $PY scripts/246b_v337_stage2_gate.py 2>&1 | tee -a "$LOG"; then
  echo "REFUSE: stage-2 gate failed" | tee -a "$LOG"
  exit 1
fi
# The stage-2 gate already verified the frozen DEV selection certificate and
# the arm file.  Do NOT re-run 246 here: rewriting selection artefacts after
# the gate would break the prospective temporal ordering (v3.36 lesson).
if [ ! -s 06_pusht/v337_selected_arm.txt ]; then
  echo "REFUSE: no selected arm file" | tee -a "$LOG"
  exit 1
fi

read -r ARM MODE < 06_pusht/v337_selected_arm.txt
echo "selected arm: $ARM / $MODE" | tee -a "$LOG"
B1=$(seq 65000 65039 | tr '\n' ' ')
B2=$(seq 66000 66039 | tr '\n' ' ')
pids=()
for P in B1 B2; do
  eval "S=\$$P"
  ( $PY scripts/110_pusht_lbx.py --seeds $S --label "V337_${P}_OFF_110" \
      --out "06_pusht/v337_${P}_OFF_110.json" \
      > "logs/v337_blind_${P}_OFF_110.log" 2>&1 ) & pids+=($!)
  ( $PY scripts/242_pusht_rpr.py --rpr-mode "$MODE" --seeds $S \
      --label "V337_${P}_RPR" --out "06_pusht/v337_${P}_RPR.json" \
      > "logs/v337_blind_${P}_RPR.log" 2>&1 ) & pids+=($!)
done
rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
n=$(ls 06_pusht/v337_B?_*.json 2>/dev/null | wc -l)
echo "rc=$rc files=$n arm=$ARM mode=$MODE end=$(date -Is)" \
  > logs/v337_blind_done.txt
echo "=== V337 BLIND DONE ===" | tee -a "$LOG"
cat logs/v337_blind_done.txt | tee -a "$LOG"
for f in 06_pusht/v337_B?_*.json; do
  printf "%-42s " "$f" | tee -a "$LOG"
  grep -o '"n_success": [0-9]*' "$f" | tail -1 | tee -a "$LOG"
done
exit "$rc"
