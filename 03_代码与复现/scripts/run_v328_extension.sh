#!/usr/bin/env bash
# v3.28 CPE - ONE evaluator, three frozen arms, 40 fresh seeds.
# Single-threaded on purpose: the 152-core host is heavily shared and BLAS
# oversubscription previously slowed the first seed by ~10x (see v3.27 log).
set -u
cd /personal/wy/13_PJ7_Lift_ACT || exit 1
mkdir -p logs

export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
export SDL_VIDEODRIVER=dummy

.venv_pusht/bin/python scripts/111_pusht_eval_spec7.py \
  --spec v328_cpe_preregistration.json \
  --out 06_pusht/v328_cpe_formal.json \
  2>&1 | tee logs/v328_eval.log
echo "rc=${PIPESTATUS[0]}" >> logs/v328_eval.log
echo "v328_eval finished $(date -Is)" >> logs/v328_eval.log
