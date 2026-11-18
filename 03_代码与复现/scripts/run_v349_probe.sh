#!/usr/bin/env bash
# v3.49 PROBE: technical smoke on the 5 pre-registered PROBE seeds.
# NOT an effect episode.  Three configurations: frozen 110 / IBC OFF / IBC ON.
set -euo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
       NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
PY=.venv_pusht/bin/python
SEEDS="95000 95001 95002 95003 95004"
LOG=logs/v349_probe.log
mkdir -p logs
: > "$LOG"

echo "=== PROBE frozen 110 ===" | tee -a "$LOG"
$PY scripts/110_pusht_lbx.py --seeds $SEEDS --label V349_FROZEN \
    --out 06_pusht/v349_probe_frozen.json 2>&1 | tee -a "$LOG"

echo "=== PROBE IBC OFF (must be bit-identical to frozen) ===" | tee -a "$LOG"
$PY scripts/434_pusht_ibc.py --seeds $SEEDS --label V349_IBC_OFF \
    --out 06_pusht/v349_probe_off.json 2>&1 | tee -a "$LOG"

echo "=== PROBE IBC ON (must activate) ===" | tee -a "$LOG"
$PY scripts/434_pusht_ibc.py --ibc --seeds $SEEDS --label V349_IBC_ON \
    --out 06_pusht/v349_probe_on.json 2>&1 | tee -a "$LOG"

echo "PROBE V349 DONE" | tee -a "$LOG"
