#!/usr/bin/env bash
# v3.37 Stage-1 DEV grid: 2 pools x 4 conditions, 40 fresh seeds each.
# Seeds 63000..63039 / 64000..64039 declared in the FROZEN preregistration.
set -uo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
PY=.venv_pusht/bin/python
D1=$(seq 63000 63039 | tr '\n' ' ')
D2=$(seq 64000 64039 | tr '\n' ' ')

pids=()
job() {
  local pool="$1" seeds="$2" tag="$3"; shift 3
  ( "$@" --seeds $seeds --label "V337_${pool}_${tag}" \
      --out "06_pusht/v337_${pool}_${tag}.json" \
      > "logs/v337_dev_${pool}_${tag}.log" 2>&1 ) &
  pids+=($!)
}

for P in D1 D2; do
  eval "S=\$$P"
  job "$P" "$S" OFF_110     $PY scripts/110_pusht_lbx.py
  for M in low mid high; do
    U=$(echo "$M" | tr '[:lower:]' '[:upper:]')
    job "$P" "$S" "RPR_${U}" $PY scripts/242_pusht_rpr.py --rpr-mode "$M"
  done
done

rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
n=$(ls 06_pusht/v337_D?_*.json 2>/dev/null | wc -l)
echo "rc=$rc files=$n end=$(date -Is)" > logs/v337_dev_done.txt
echo "=== V337 DEV DONE ==="
cat logs/v337_dev_done.txt
for f in 06_pusht/v337_D?_*.json; do
  printf "%-42s " "$f"
  grep -o '"n_success": [0-9]*' "$f" | tail -1
done
exit "$rc"
