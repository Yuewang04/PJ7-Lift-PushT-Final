#!/bin/bash
# v3.35 CALIBRATION ONLY.  All seeds 52000..52007 are PERMANENTLY EXCLUDED
# from every evaluation pool.  No arm selection may use these results.
set -u
cd /personal/wy/13_PJ7_Lift_ACT || exit 1
PY=.venv_pusht/bin/python
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p logs
CAL="52000 52001 52002 52003 52004 52005 52006 52007"
S2="52000 52001"

$PY scripts/110_pusht_lbx.py --seeds $CAL --label V335_CAL_OFF110 \
    --out 06_pusht/v335_cal_off110.json > logs/v335_cal_off110.log 2>&1 &
$PY scripts/205_pusht_asr.py --seeds $CAL --asr-mode off \
    --label V335_CAL_ASROFF \
    --out 06_pusht/v335_cal_asroff.json > logs/v335_cal_asroff.log 2>&1 &
for M in fine ladder adapt; do
    $PY scripts/205_pusht_asr.py --seeds $S2 --asr-mode "$M" \
        --label "V335_SANITY_$M" \
        --out "06_pusht/v335_sanity_$M.json" \
        > "logs/v335_sanity_$M.log" 2>&1 &
done
wait
N=$(ls -1 06_pusht/v335_cal_*.json 06_pusht/v335_sanity_*.json 2>/dev/null | wc -l)
echo "rc=0 files=$N end=$(date -Iseconds)" > logs/v335_cal_done.txt
