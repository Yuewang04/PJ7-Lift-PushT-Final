#!/usr/bin/env bash
# v3.48 PROBE: technical smoke on the 5 pre-registered PROBE seeds.
# NOT an effect episode.  Three configurations: frozen 110 / CLC OFF / CLC ON.
set -euo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
       NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
PY=.venv_pusht/bin/python
SEEDS="94000 94001 94002 94003 94004"
LOG=logs/v348_probe.log
mkdir -p logs
: > "$LOG"

echo "=== PROBE frozen 110 ===" | tee -a "$LOG"
$PY scripts/110_pusht_lbx.py --seeds $SEEDS --label V348_FROZEN \
    --out 06_pusht/v348_probe_frozen.json 2>&1 | tee -a "$LOG"

echo "=== PROBE CLC OFF (must be bit-identical to frozen) ===" | tee -a "$LOG"
$PY scripts/404_pusht_clc.py --seeds $SEEDS --label V348_CLC_OFF \
    --out 06_pusht/v348_probe_off.json 2>&1 | tee -a "$LOG"

echo "=== PROBE CLC ON (must activate) ===" | tee -a "$LOG"
$PY scripts/404_pusht_clc.py --clc --seeds $SEEDS --label V348_CLC_ON \
    --out 06_pusht/v348_probe_on.json 2>&1 | tee -a "$LOG"

echo "PROBE V348 DONE" | tee -a "$LOG"
