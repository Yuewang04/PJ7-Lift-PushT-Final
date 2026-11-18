#!/usr/bin/env bash
# v3.39 Stage-2: the ONE AND ONLY pre-registered blind test.
# B1 76000..76039 / B2 77000..77039.  Refuses to start twice.
set -uo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
PY=.venv_pusht/bin/python
LOG=logs/v339_blind_run.log

if ls 06_pusht/v339_B?_*.json >/dev/null 2>&1; then
  echo "REFUSE: prior v339 blind results exist" | tee -a "$LOG"
  exit 1
fi
if [ ! -s 06_pusht/v339_stage2_gate.json ]; then
  echo "REFUSE: no stage-2 gate certificate" | tee -a "$LOG"
  exit 1
fi
if ! .venv/bin/python -c "
import json
g=json.load(open('06_pusht/v339_stage2_gate.json'))
assert g['gate_pass'] is True and g['blind_prior']==0 and g['dev_json']==8
print('stage2 gate verified', g['n_pass'],'/',g['n_checks'])
" 2>&1 | tee -a "$LOG"; then
  echo "REFUSE: stage-2 gate failed" | tee -a "$LOG"
  exit 1
fi
if [ ! -s 06_pusht/v339_selected_arm.txt ]; then
  echo "REFUSE: no selected arm file" | tee -a "$LOG"
  exit 1
fi

read -r ARM MODE < 06_pusht/v339_selected_arm.txt
echo "selected arm: $ARM / $MODE" | tee -a "$LOG"
# Independent, machine-readable blind START.  v3.39 audits compare against
# THIS FILE'S mtime (nanosecond mtime), NOT against the second-truncated
# text -- that was the v3.38 instrument defect, disclosed in report §10.37.7.
date -Is > logs/v339_blind_start.txt
echo "blind start: $(cat logs/v339_blind_start.txt)" | tee -a "$LOG"
B1=$(seq 76000 76039 | tr '\n' ' ')
B2=$(seq 77000 77039 | tr '\n' ' ')
pids=()
for P in B1 B2; do
  eval "S=\$$P"
  ( $PY scripts/110_pusht_lbx.py --seeds $S --label "V339_${P}_OFF_110" \
      --out "06_pusht/v339_${P}_OFF_110.json" \
      > "logs/v339_blind_${P}_OFF_110.log" 2>&1 ) & pids+=($!)
  ( $PY scripts/283_pusht_cvr.py --cvr-mode "$MODE" --seeds $S \
      --label "V339_${P}_CVR" --out "06_pusht/v339_${P}_CVR.json" \
      > "logs/v339_blind_${P}_CVR.log" 2>&1 ) & pids+=($!)
done
rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
n=$(ls 06_pusht/v339_B?_*.json 2>/dev/null | wc -l)
echo "rc=$rc files=$n arm=$ARM mode=$MODE end=$(date -Is)" \
  > logs/v339_blind_done.txt
echo "=== V339 BLIND DONE ===" | tee -a "$LOG"
cat logs/v339_blind_done.txt | tee -a "$LOG"
for f in 06_pusht/v339_B?_*.json; do
  printf "%-42s " "$f" | tee -a "$LOG"
  grep -o '"n_success": [0-9]*' "$f" | tail -1 | tee -a "$LOG"
done
exit "$rc"
