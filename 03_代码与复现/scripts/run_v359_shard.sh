#!/usr/bin/env bash
# v3.59 ONE 10-seed shard. usage: bash run_v359_shard.sh ARM POOL BASE I
#   ARM:  OFF510 = frozen 510 --vabe --vabe-arm BR   (PRIMARY comparator)
#         ON     = derived 521 --vabe --vabe-arm BR --ldp --cab
#   POOL: H | DEV  -> --diagnose (development, descriptive ONLY)
#         B1 | B2  -> NO diagnose (blind shards read NO privileged state)
# Refuses to overwrite any existing shard output.
set -euo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
       NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
ARM="${1:?arm}"
POOL="${2:?pool}"
BASE="${3:?base seed}"
I="${4:?shard index}"
case "$ARM" in
  OFF510) RUN="scripts/510_pusht_vabe.py"; FLAGS="--vabe --vabe-arm BR" ;;
  ON)     RUN="scripts/521_pusht_cab.py"; FLAGS="--vabe --vabe-arm BR --ldp --cab" ;;
  *) echo "bad arm $ARM" >&2; exit 1 ;;
esac
case "$POOL" in
  H|DEV) DIAG="--diagnose" ;;
  B1|B2) DIAG="" ;;
  *) echo "bad pool $POOL" >&2; exit 1 ;;
esac
S0=$((BASE + I * 10))
SEEDS=$(seq "$S0" $((S0 + 9)))
OUT="06_pusht/v359_${POOL}_${ARM}_s${I}.json"
if [ -f "$OUT" ]; then echo "REFUSE: $OUT exists" >&2; exit 1; fi
echo "=== V359 SHARD arm=$ARM pool=$POOL i=$I seeds=[$SEEDS] ==="
.venv_pusht/bin/python "$RUN" $FLAGS $DIAG \
    --seeds $SEEDS --label "V359_${POOL}_${ARM}" --out "$OUT"
echo "=== V359 SHARD DONE $OUT ==="
