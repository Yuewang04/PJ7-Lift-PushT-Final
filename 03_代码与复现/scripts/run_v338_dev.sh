#!/usr/bin/env bash
# v3.38 Stage-1 DEV grid: 2 pools x 4 conditions, 40 fresh seeds each.
# Seeds 69000..69039 / 70000..70039 declared in the FROZEN preregistration.
set -uo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
PY=.venv_pusht/bin/python
D1=$(seq 69000 69039 | tr '\n' ' ')
D2=$(seq 70000 70039 | tr '\n' ' ')

pids=()
job() {
  local pool="$1" seeds="$2" tag="$3"; shift 3
  ( "$@" --seeds $seeds --label "V338_${pool}_${tag}" \
      --out "06_pusht/v338_${pool}_${tag}.json" \
      > "logs/v338_dev_${pool}_${tag}.log" 2>&1 ) &
  pids+=($!)
}

for P in D1 D2; do
  eval "S=\$$P"
  job "$P" "$S" OFF_110     $PY scripts/110_pusht_lbx.py
  job "$P" "$S" PCD_LOW     $PY scripts/266_pusht_pcd.py --pcd-alpha 0.35
  job "$P" "$S" PCD_MID     $PY scripts/266_pusht_pcd.py --pcd-alpha 0.70
  job "$P" "$S" PCD_HIGH    $PY scripts/266_pusht_pcd.py --pcd-alpha 1.00
done

rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
n=$(ls 06_pusht/v338_D?_*.json 2>/dev/null | wc -l)
echo "rc=$rc files=$n end=$(date -Is)" > logs/v338_dev_done.txt
echo "=== V338 DEV DONE ==="
cat logs/v338_dev_done.txt
for f in 06_pusht/v338_D?_*.json; do
  printf "%-42s " "$f"
  grep -o '"n_success": [0-9]*' "$f" | tail -1
done
exit "$rc"
