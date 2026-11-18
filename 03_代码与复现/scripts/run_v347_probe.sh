#!/usr/bin/env bash
# v3.47 Stage-0 technical PROBE (NOT effect seeds): 93000..93004.
#  (a) frozen 110 baseline
#  (b) derived 380 WITHOUT --cep -> must be bit-identical to (a)
#  (c) derived 380 WITH    --cep -> prior activation self-check
set -uo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
export CUDA_VISIBLE_DEVICES=1
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
PY=.venv_pusht/bin/python

if [ ! -s 06_pusht/v347_cep_prior.json ]; then
  echo "REFUSE: no frozen TRAIN-derived a0" >&2
  exit 1
fi
S=$(seq 93000 93004 | tr '\n' ' ')
pids=()
( $PY scripts/110_pusht_lbx.py --seeds $S --label V347_PROBE_FROZEN \
    --out 06_pusht/v347_probe_frozen.json \
    > logs/v347_probe_frozen.log 2>&1 ) & pids+=($!)
( $PY scripts/380_pusht_cep.py --seeds $S --label V347_PROBE_OFF \
    --out 06_pusht/v347_probe_off.json \
    > logs/v347_probe_off.log 2>&1 ) & pids+=($!)
( $PY scripts/380_pusht_cep.py --cep --seeds $S --label V347_PROBE_ON \
    --out 06_pusht/v347_probe_on.json \
    > logs/v347_probe_on.log 2>&1 ) & pids+=($!)
rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
echo "rc=$rc end=$(date -Is)" > logs/v347_probe_done.txt
echo "=== V347 PROBE DONE ==="
cat logs/v347_probe_done.txt
for f in 06_pusht/v347_probe_*.json; do
  printf "%-46s " "$f"
  grep -o '"n_success": [0-9]*' "$f" | tail -1
done
exit "$rc"
