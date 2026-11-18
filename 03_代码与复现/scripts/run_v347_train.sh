#!/usr/bin/env bash
# v3.47 TRAIN pool ONLY: 93100..93179, 80 brand-new seeds.
# Runs the FROZEN 110 (NOT the derived runner). Its ONLY purpose is to
# collect `final_expert_weights` from rows so 381 can form a0.
# TRAIN outcomes are NEVER used to select/filter/weight rows, NEVER used
# for tuning, and NEVER merged into the main effect.
set -uo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
export CUDA_VISIBLE_DEVICES=1
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
PY=.venv_pusht/bin/python

if [ ! -s 06_pusht/v347_cep_preregistration.json ]; then
  echo "REFUSE: no frozen pre-registration" >&2
  exit 1
fi
if ls 06_pusht/v347_train_?.json >/dev/null 2>&1; then
  echo "REFUSE: prior v347 TRAIN results exist" >&2
  exit 1
fi

date -Is > logs/v347_train_start.txt
S1=$(seq 93100 93119 | tr '\n' ' ')
S2=$(seq 93120 93139 | tr '\n' ' ')
S3=$(seq 93140 93159 | tr '\n' ' ')
S4=$(seq 93160 93179 | tr '\n' ' ')
pids=()
i=0
for S in "$S1" "$S2" "$S3" "$S4"; do
  i=$((i+1))
  case $i in 1) T=a;; 2) T=b;; 3) T=c;; 4) T=d;; esac
  ( $PY scripts/110_pusht_lbx.py --seeds $S \
      --label "V347_TRAIN_${T}" --out "06_pusht/v347_train_${T}.json" \
      > "logs/v347_train_${T}.log" 2>&1 ) & pids+=($!)
done
rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
echo "rc=$rc end=$(date -Is)" > logs/v347_train_done.txt
echo "=== V347 TRAIN COLLECTION DONE (TRAINING DATA ONLY) ==="
cat logs/v347_train_done.txt
for f in 06_pusht/v347_train_?.json; do
  printf "%-42s " "$f"
  .venv/bin/python -c "
import json,sys
d=json.load(open(sys.argv[1],encoding='utf-8'))
print('rows',len(d['rows']),'with_final_expert_weights',
      sum('final_expert_weights' in r for r in d['rows']))
" "$f"
done
exit "$rc"
