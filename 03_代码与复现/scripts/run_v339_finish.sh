#!/usr/bin/env bash
# v3.39 POST-DEV frozen chain.  Zero rule changes, zero extra blind tests.
#
# Waits for the Stage-1 DEV marker, then executes EXACTLY the pre-registered
# order: 285 DEV arm selection -> 285b Stage-2 gate -> the ONE blind test
# -> 286 verdict -> 287 figure -> 288 docs -> 289 archive keys.
# It never re-runs DEV, never re-opens the blind test, never edits the spec,
# and never regenerates the DEV-selection certificate after blind starts.
set -euo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
PY=.venv/bin/python
DONE=logs/v339_finish_done.txt
LOCK=logs/v339_finish.lock

if [ -f "$DONE" ]; then
  echo "REFUSE: v3.39 post-DEV chain already completed"
  exit 1
fi
if [ -f "$LOCK" ]; then
  echo "REFUSE: another post-DEV chain holds the lock ($(cat "$LOCK"))"
  exit 1
fi
echo "pid=$$ start=$(date -Is)" > "$LOCK"

echo "=== waiting for Stage-1 DEV marker ==="
while [ ! -s logs/v339_dev_done.txt ]; do
  sleep 30
done
cat logs/v339_dev_done.txt
n=$(ls 06_pusht/v339_D?_*.json 2>/dev/null | wc -l)
if [ "$n" -ne 8 ]; then
  echo "REFUSE: DEV produced $n JSONs, expected 8"
  exit 1
fi
if ! grep -q "rc=0" logs/v339_dev_done.txt; then
  echo "REFUSE: DEV rc != 0"
  exit 1
fi
if ls 06_pusht/v339_B?_*.json >/dev/null 2>&1; then
  echo "REFUSE: prior v3.39 blind results already exist"
  exit 1
fi

echo "=== 285 Stage-1 DEV arm selection (zero episode) ==="
$PY scripts/285_v339_dev_select.py
echo "=== 285b Stage-2 gate (zero episode) ==="
$PY scripts/285b_v339_stage2_gate.py
echo "=== selected arm ==="
cat 06_pusht/v339_selected_arm.txt

echo "=== the ONE pre-registered blind test ==="
bash scripts/run_v339_blind.sh
n=$(ls 06_pusht/v339_B?_*.json 2>/dev/null | wc -l)
if [ "$n" -ne 4 ]; then
  echo "REFUSE: blind produced $n JSONs, expected 4"
  exit 1
fi

echo "=== 286 verdict (zero episode) ==="
$PY scripts/286_v339_verdict.py
echo "=== 287 300 DPI figure + PPT asset (zero episode) ==="
$PY scripts/287_v339_figure.py
echo "=== 288 docs / audit constants / archive docstring ==="
$PY scripts/288_finalize_v339.py
echo "=== 289 archive required keys ==="
$PY scripts/289_extend_archive_v339.py

echo "rc=0 end=$(date -Is) | blind measured exactly once" > "$DONE"
rm -f "$LOCK"
echo "=== V339 POST-DEV CHAIN DONE ==="
cat "$DONE"
