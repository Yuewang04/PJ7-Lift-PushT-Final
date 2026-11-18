#!/usr/bin/env bash
# v3.47 Stage-2: THE ONE AND ONLY pre-registered blind test.
# B1 93500..93539 / B2 93600..93639. Refuses to start twice.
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
LOG=logs/v347_blind_run.log

if ls 06_pusht/v347_B?_*.json >/dev/null 2>&1; then
  echo "REFUSE: prior v347 blind results exist" | tee -a "$LOG"
  exit 1
fi
if [ ! -s 06_pusht/v347_stage2_gate.json ]; then
  echo "REFUSE: no stage-2 integrity gate certificate" | tee -a "$LOG"
  exit 1
fi
if ! .venv/bin/python -c "
import json
g=json.load(open('06_pusht/v347_stage2_gate.json'))
assert g['gate_pass'] is True and g['blind_prior']==0 and g['dev_json']==4
assert g['integrity_only'] is True and g['outcome_direction_used_as_gate'] is False
assert g['train_outcome_used_for_tuning'] is False
print('stage2 integrity gate verified', g['n_pass'],'/',g['n_checks'])
" 2>&1 | tee -a "$LOG"; then
  echo "REFUSE: stage-2 gate failed" | tee -a "$LOG"
  exit 1
fi

date -Is > logs/v347_blind_start.txt
echo "blind start: $(cat logs/v347_blind_start.txt)" | tee -a "$LOG"

B1=$(seq 93500 93539 | tr '\n' ' ')
B2=$(seq 93600 93639 | tr '\n' ' ')
pids=()
for P in B1 B2; do
  eval "S=\$$P"
  ( $PY scripts/110_pusht_lbx.py --seeds $S \
      --label "V347_${P}_OFF" --out "06_pusht/v347_${P}_OFF.json" \
      > "logs/v347_blind_${P}_OFF.log" 2>&1 ) & pids+=($!)
  ( $PY scripts/380_pusht_cep.py --cep --seeds $S \
      --label "V347_${P}_ON" --out "06_pusht/v347_${P}_ON.json" \
      > "logs/v347_blind_${P}_ON.log" 2>&1 ) & pids+=($!)
done
rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
n=$(ls 06_pusht/v347_B?_*.json 2>/dev/null | wc -l)
echo "rc=$rc files=$n end=$(date -Is)" > logs/v347_blind_done.txt
echo "=== V347 BLIND DONE ===" | tee -a "$LOG"
cat logs/v347_blind_done.txt | tee -a "$LOG"
for f in 06_pusht/v347_B?_*.json; do
  printf "%-42s " "$f" | tee -a "$LOG"
  grep -o '"n_success": [0-9]*' "$f" | tail -1 | tee -a "$LOG"
done
exit "$rc"
