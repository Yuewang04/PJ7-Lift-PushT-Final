#!/usr/bin/env bash
# v3.45 Stage-2: THE ONE AND ONLY pre-registered blind test.
# B1 91400..91439 / B2 91500..91539.  Refuses to start twice.
# The Stage-2 gate is INTEGRITY-ONLY: a bad DEV cannot stop this test.
set -uo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
export CUDA_VISIBLE_DEVICES=1
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
PY=.venv_pusht/bin/python
LOG=logs/v345_blind_run.log

if ls 06_pusht/v345_B?_*.json >/dev/null 2>&1; then
  echo "REFUSE: prior v345 blind results exist" | tee -a "$LOG"
  exit 1
fi
if [ ! -s 06_pusht/v345_stage2_gate.json ]; then
  echo "REFUSE: no stage-2 integrity gate certificate" | tee -a "$LOG"
  exit 1
fi
if ! .venv/bin/python -c "
import json
g=json.load(open('06_pusht/v345_stage2_gate.json'))
assert g['gate_pass'] is True and g['blind_prior']==0 and g['dev_json']==4
assert g['integrity_only'] is True and g['outcome_direction_used_as_gate'] is False
print('stage2 integrity gate verified', g['n_pass'],'/',g['n_checks'])
" 2>&1 | tee -a "$LOG"; then
  echo "REFUSE: stage-2 gate failed" | tee -a "$LOG"
  exit 1
fi

date -Is > logs/v345_blind_start.txt
echo "blind start: $(cat logs/v345_blind_start.txt)" | tee -a "$LOG"

B1=$(seq 91400 91439 | tr '\n' ' ')
B2=$(seq 91500 91539 | tr '\n' ' ')
pids=()
for P in B1 B2; do
  eval "S=\$$P"
  ( $PY scripts/110_pusht_lbx.py --seeds $S \
      --label "V345_${P}_OFF" --out "06_pusht/v345_${P}_OFF.json" \
      > "logs/v345_blind_${P}_OFF.log" 2>&1 ) & pids+=($!)
  ( $PY scripts/350_pusht_orb.py --orb --seeds $S \
      --label "V345_${P}_ON" --out "06_pusht/v345_${P}_ON.json" \
      > "logs/v345_blind_${P}_ON.log" 2>&1 ) & pids+=($!)
done
rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
n=$(ls 06_pusht/v345_B?_*.json 2>/dev/null | wc -l)
echo "rc=$rc files=$n end=$(date -Is)" > logs/v345_blind_done.txt
echo "=== V345 BLIND DONE ===" | tee -a "$LOG"
cat logs/v345_blind_done.txt | tee -a "$LOG"
for f in 06_pusht/v345_B?_*.json; do
  printf "%-42s " "$f" | tee -a "$LOG"
  grep -o '"n_success": [0-9]*' "$f" | tail -1 | tee -a "$LOG"
done
exit "$rc"
