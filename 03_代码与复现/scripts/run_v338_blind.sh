#!/usr/bin/env bash
# v3.38 Stage-2: the ONE AND ONLY pre-registered blind test.
# B1 71000..71039 / B2 72000..72039.  Refuses to start twice.
set -uo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
PY=.venv_pusht/bin/python
LOG=logs/v338_blind_run.log

if ls 06_pusht/v338_B?_*.json >/dev/null 2>&1; then
  echo "REFUSE: prior v338 blind results exist" | tee -a "$LOG"
  exit 1
fi

if ! .venv/bin/python scripts/268b_v338_stage2_gate.py 2>&1 | tee -a "$LOG"; then
  echo "REFUSE: stage-2 gate failed" | tee -a "$LOG"
  exit 1
fi
if [ ! -s 06_pusht/v338_selected_arm.txt ]; then
  echo "REFUSE: no selected arm file" | tee -a "$LOG"
  exit 1
fi

read -r ARM MODE < 06_pusht/v338_selected_arm.txt
echo "selected arm: $ARM / $MODE" | tee -a "$LOG"
# Independent, machine-readable blind START timestamp.  v3.36 disclosed a
# timeline deviation where the DEV-selection certificate was regenerated
# AFTER the blind run had started; this file makes that order auditable.
date -Is > logs/v338_blind_start.txt
echo "blind start: $(cat logs/v338_blind_start.txt)" | tee -a "$LOG"
B1=$(seq 71000 71039 | tr '\n' ' ')
B2=$(seq 72000 72039 | tr '\n' ' ')
pids=()
for P in B1 B2; do
  eval "S=\$$P"
  ( $PY scripts/110_pusht_lbx.py --seeds $S --label "V338_${P}_OFF_110" \
      --out "06_pusht/v338_${P}_OFF_110.json" \
      > "logs/v338_blind_${P}_OFF_110.log" 2>&1 ) & pids+=($!)
  ( $PY scripts/266_pusht_pcd.py --pcd-alpha "$MODE" --seeds $S \
      --label "V338_${P}_PCD" --out "06_pusht/v338_${P}_PCD.json" \
      > "logs/v338_blind_${P}_PCD.log" 2>&1 ) & pids+=($!)
done
rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
n=$(ls 06_pusht/v338_B?_*.json 2>/dev/null | wc -l)
echo "rc=$rc files=$n arm=$ARM mode=$MODE end=$(date -Is)" \
  > logs/v338_blind_done.txt
echo "=== V338 BLIND DONE ===" | tee -a "$LOG"
cat logs/v338_blind_done.txt | tee -a "$LOG"
for f in 06_pusht/v338_B?_*.json; do
  printf "%-42s " "$f" | tee -a "$LOG"
  grep -o '"n_success": [0-9]*' "$f" | tail -1 | tee -a "$LOG"
done
exit "$rc"
