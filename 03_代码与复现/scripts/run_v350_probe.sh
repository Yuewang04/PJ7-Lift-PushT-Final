#!/usr/bin/env bash
# v3.50 PROBE: technical smoke on the 5 pre-registered PROBE seeds.
# NOT an effect episode. Three configs: frozen 110 / TCA OFF / TCA ON.
set -euo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
       NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
PY=.venv_pusht/bin/python
SEEDS="96000 96001 96002 96003 96004"
LOG=logs/v350_probe.log
mkdir -p logs
: > "$LOG"

echo "=== PROBE frozen 110 ===" | tee -a "$LOG"
$PY scripts/110_pusht_lbx.py --seeds $SEEDS --label V350_FROZEN \
    --out 06_pusht/v350_probe_frozen.json 2>&1 | tee -a "$LOG"

echo "=== PROBE TCA OFF (must be bit-identical to frozen) ===" | tee -a "$LOG"
$PY scripts/454_pusht_tca.py --seeds $SEEDS --label V350_TCA_OFF \
    --out 06_pusht/v350_probe_off.json 2>&1 | tee -a "$LOG"

echo "=== PROBE TCA ON (must activate) ===" | tee -a "$LOG"
$PY scripts/454_pusht_tca.py --tca --seeds $SEEDS --label V350_TCA_ON \
    --out 06_pusht/v350_probe_on.json 2>&1 | tee -a "$LOG"

echo "PROBE V350 DONE" | tee -a "$LOG"
