#!/usr/bin/env bash
# v3.38 POST-DEV frozen chain.  Zero rule changes, zero extra blind tests.
#
# Waits for the Stage-1 DEV marker, then executes EXACTLY the pre-registered
# order: 268 DEV arm selection -> 268b Stage-2 gate -> the ONE blind test
# -> 269 verdict -> 270 figure -> 271 docs -> 272 archive keys.
# It never re-runs DEV, never re-opens the blind test, never edits the spec,
# and never regenerates the DEV-selection certificate after blind starts
# (that was the v3.36 timeline deviation; this script exists to avoid it).
set -euo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
PY=.venv/bin/python
DONE=logs/v338_finish_done.txt
LOCK=logs/v338_finish.lock

if [ -f "$DONE" ]; then
  echo "REFUSE: v3.38 post-DEV chain already completed"
  exit 1
fi
if [ -f "$LOCK" ]; then
  echo "REFUSE: another post-DEV chain holds the lock ($(cat "$LOCK"))"
  exit 1
fi
echo "pid=$$ start=$(date -Is)" > "$LOCK"

echo "=== waiting for Stage-1 DEV marker ==="
while [ ! -s logs/v338_dev_done.txt ]; do
  sleep 30
done
cat logs/v338_dev_done.txt
n=$(ls 06_pusht/v338_D?_*.json 2>/dev/null | wc -l)
if [ "$n" -ne 8 ]; then
  echo "REFUSE: DEV produced $n JSONs, expected 8"
  exit 1
fi
if ! grep -q "rc=0" logs/v338_dev_done.txt; then
  echo "REFUSE: DEV rc != 0"
  exit 1
fi
if ls 06_pusht/v338_B?_*.json >/dev/null 2>&1; then
  echo "REFUSE: prior v3.38 blind results already exist"
  exit 1
fi

echo "=== 268 Stage-1 DEV arm selection (zero episode) ==="
$PY scripts/268_v338_dev_select.py
echo "=== 268b Stage-2 gate (zero episode) ==="
$PY scripts/268b_v338_stage2_gate.py
echo "=== selected arm ==="
cat 06_pusht/v338_selected_arm.txt

echo "=== the ONE pre-registered blind test ==="
bash scripts/run_v338_blind.sh
n=$(ls 06_pusht/v338_B?_*.json 2>/dev/null | wc -l)
if [ "$n" -ne 4 ]; then
  echo "REFUSE: blind produced $n JSONs, expected 4"
  exit 1
fi

echo "=== 269 verdict (zero episode) ==="
$PY scripts/269_v338_verdict.py
echo "=== 270 300 DPI figure + PPT asset (zero episode) ==="
$PY scripts/270_v338_figure.py
echo "=== 271 docs / audit constants / archive docstring ==="
$PY scripts/271_finalize_v338.py
echo "=== 272 archive required keys ==="
$PY scripts/272_extend_archive_v338.py

echo "rc=0 end=$(date -Is)" > "$DONE"
rm -f "$LOCK"
echo "=== V338 POST-DEV CHAIN DONE ==="
cat "$DONE"
