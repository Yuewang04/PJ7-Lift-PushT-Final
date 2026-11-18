#!/usr/bin/env bash
# v3.27 CBE: 4 coverage arms x 2 DEV pools, 8 independent processes.
# Launched ONLY after 06_pusht/v327_probe_spec.json has been frozen by 138.
# The FROZEN runner 110_pusht_lbx.py is used unchanged; only --lb-n2 varies.
set -u
cd /personal/wy/13_PJ7_Lift_ACT || exit 1
mkdir -p logs

# The remote host is shared and heavily loaded (load average > 700).
# The frozen runner only does tiny 9-D dot products; BLAS multithreading
# here costs far more than it saves and makes 8 jobs fight for ~160 cores.
# Pinning to one thread is an EXECUTION detail only: it is NOT a policy
# variable, does not touch the success rule, and OFF-vs-frozen bit identity
# is checked by script 140 afterwards.
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1

test -f 06_pusht/v327_probe_spec.json || { echo "SPEC MISSING"; exit 1; }

CAL=$(seq 18000 18039 | tr '\n' ' ')
GEN=$(seq 22000 22039 | tr '\n' ' ')

run_one() {
  local pool="$1" seeds="$2" arm="$3" n2="$4"
  .venv_pusht/bin/python scripts/110_pusht_lbx.py \
      --seeds $seeds \
      --lb-n2 "$n2" \
      --label "V327_${pool}_${arm}" \
      --out "06_pusht/v327_probe_${pool}_${arm}.json" \
      > "logs/v327_${pool}_${arm}.log" 2>&1
  echo "DONE ${pool}_${arm} rc=$?" >> logs/v327_done.txt
}

: > logs/v327_done.txt
for spec in "OFF 12" "N2_24 24" "N2_36 36" "N2_ALL 48"; do
  set -- $spec
  arm="$1"; n2="$2"
  run_one CAL "$CAL" "$arm" "$n2" &
  run_one GEN "$GEN" "$arm" "$n2" &
done
wait
echo "ALL DONE"
cat logs/v327_done.txt
