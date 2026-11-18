#!/usr/bin/env bash
# v3.30 AGP -- Stage-1 DEV grid, nine arms, real episodes.
# The pre-registration MUST already be frozen; this script never writes it.
# Single-thread BLAS: the shared 152-core host otherwise stalls (v3.27).
set -u
cd /personal/wy/13_PJ7_Lift_ACT || exit 1
mkdir -p logs

export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
export SDL_VIDEODRIVER=dummy

PY=.venv_pusht/bin/python
SPEC=06_pusht/v330_agp_preregistration.json
[ -f "$SPEC" ] || { echo "FATAL: pre-registration $SPEC missing"; exit 1; }
echo "=== v3.30 DEV start $(date '+%F %T') ===" > logs/v330_dev_run.log
echo "spec_mtime $(stat -c %y "$SPEC")" >> logs/v330_dev_run.log
echo "spec_sha   $(sha256sum "$SPEC" | cut -d' ' -f1)" >> logs/v330_dev_run.log

D1=$(seq 27000 27039)
D2=$(seq 28000 28039)

$PY scripts/110_pusht_lbx.py   --seeds $D1 \
    --label D1_OFF_110  --out 06_pusht/v330_D1_OFF_110.json \
    > logs/v330_D1_OFF_110.log 2>&1 &                       P1=$!
$PY scripts/160_pusht_agp.py  --seeds $D1 --agp-mode off \
    --label D1_AGP_OFF  --out 06_pusht/v330_D1_AGP_OFF.json \
    > logs/v330_D1_AGP_OFF.log 2>&1 &                      P2=$!
$PY scripts/160_pusht_agp.py  --seeds $D1 --agp-mode gated \
    --agp-tau 0.02 --agp-win 5 --agp-k 5 \
    --label D1_TAU_LO   --out 06_pusht/v330_D1_TAU_LO.json \
    > logs/v330_D1_TAU_LO.log 2>&1 &                       P3=$!
$PY scripts/160_pusht_agp.py  --seeds $D1 --agp-mode gated \
    --agp-tau 0.05 --agp-win 5 --agp-k 5 \
    --label D1_TAU_MID  --out 06_pusht/v330_D1_TAU_MID.json \
    > logs/v330_D1_TAU_MID.log 2>&1 &                      P4=$!
$PY scripts/160_pusht_agp.py  --seeds $D1 --agp-mode gated \
    --agp-tau 0.10 --agp-win 5 --agp-k 5 \
    --label D1_TAU_HI   --out 06_pusht/v330_D1_TAU_HI.json \
    > logs/v330_D1_TAU_HI.log 2>&1 &                       P5=$!

$PY scripts/110_pusht_lbx.py   --seeds $D2 \
    --label D2_OFF_110  --out 06_pusht/v330_D2_OFF_110.json \
    > logs/v330_D2_OFF_110.log 2>&1 &                       P6=$!
$PY scripts/160_pusht_agp.py  --seeds $D2 --agp-mode gated \
    --agp-tau 0.02 --agp-win 5 --agp-k 5 \
    --label D2_TAU_LO   --out 06_pusht/v330_D2_TAU_LO.json \
    > logs/v330_D2_TAU_LO.log 2>&1 &                        P7=$!
$PY scripts/160_pusht_agp.py  --seeds $D2 --agp-mode gated \
    --agp-tau 0.05 --agp-win 5 --agp-k 5 \
    --label D2_TAU_MID  --out 06_pusht/v330_D2_TAU_MID.json \
    > logs/v330_D2_TAU_MID.log 2>&1 &                       P8=$!
$PY scripts/160_pusht_agp.py  --seeds $D2 --agp-mode gated \
    --agp-tau 0.10 --agp-win 5 --agp-k 5 \
    --label D2_TAU_HI   --out 06_pusht/v330_D2_TAU_HI.json \
    > logs/v330_D2_TAU_HI.log 2>&1 &                        P9=$!

rc=0
for p in $P1 $P2 $P3 $P4 $P5 $P6 $P7 $P8 $P9; do
    wait "$p" || rc=1
done

echo "=== v3.30 DEV done $(date '+%F %T') rc=$rc ===" >> logs/v330_dev_run.log
for a in D1_OFF_110 D1_AGP_OFF D1_TAU_LO D1_TAU_MID D1_TAU_HI \
         D2_OFF_110 D2_TAU_LO D2_TAU_MID D2_TAU_HI; do
    f=06_pusht/v330_${a}.json
    if [ -f "$f" ]; then
        echo "OK   $f" >> logs/v330_dev_run.log
    else
        echo "MISS $f" >> logs/v330_dev_run.log
        rc=1
    fi
done
echo "$rc" > logs/v330_dev_done.txt
cat logs/v330_dev_run.log
exit "$rc"
