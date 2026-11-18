#!/usr/bin/env bash
# v3.39 Stage-1 DEV grid: 2 pools x 4 conditions, 40 fresh seeds each.
# Seeds 74000..74039 / 75000..75039 declared in the FROZEN preregistration.
set -uo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
PY=.venv_pusht/bin/python
D1=$(seq 74000 74039 | tr '\n' ' ')
D2=$(seq 75000 75039 | tr '\n' ' ')

pids=()
job() {
  local pool="$1" seeds="$2" tag="$3"; shift 3
  ( "$@" --seeds $seeds --label "V339_${pool}_${tag}" \
      --out "06_pusht/v339_${pool}_${tag}.json" \
      > "logs/v339_dev_${pool}_${tag}.log" 2>&1 ) &
  pids+=($!)
}

for P in D1 D2; do
  eval "S=\$$P"
  job "$P" "$S" OFF_110   $PY scripts/110_pusht_lbx.py
  job "$P" "$S" CVR_LOW   $PY scripts/283_pusht_cvr.py --cvr-mode low
  job "$P" "$S" CVR_MID   $PY scripts/283_pusht_cvr.py --cvr-mode mid
  job "$P" "$S" CVR_HIGH  $PY scripts/283_pusht_cvr.py --cvr-mode high
done

rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
n=$(ls 06_pusht/v339_D?_*.json 2>/dev/null | wc -l)
echo "rc=$rc files=$n end=$(date -Is)" > logs/v339_dev_done.txt
echo "=== V339 DEV DONE ==="
cat logs/v339_dev_done.txt
for f in 06_pusht/v339_D?_*.json; do
  printf "%-42s " "$f"
  grep -o '"n_success": [0-9]*' "$f" | tail -1
done
exit "$rc"
