#!/usr/bin/env bash
# v3.30 AGP -- Stage-2 pre-registered paired BLIND test, four arms.
# tau is read from the Stage-1 selection output; it is NEVER chosen here.
# No episode may be added, removed or re-run after this script starts.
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
SEL=06_pusht/v330_dev_selection.json
TAUF=06_pusht/v330_selected_tau.txt
[ -f "$SPEC" ] || { echo "FATAL: pre-registration missing"; exit 1; }
[ -f "$SEL" ]  || { echo "FATAL: Stage-1 selection missing"; exit 1; }
[ -f "$TAUF" ] || { echo "FATAL: selected tau missing"; exit 1; }
TAU=$(tr -d '[:space:]' < "$TAUF")

echo "=== v3.30 BLIND start $(date '+%F %T') ===" > logs/v330_blind_run.log
echo "spec_mtime    $(stat -c %y "$SPEC")" >> logs/v330_blind_run.log
echo "spec_sha      $(sha256sum "$SPEC" | cut -d' ' -f1)" >> logs/v330_blind_run.log
echo "selection_sha $(sha256sum "$SEL" | cut -d' ' -f1)" >> logs/v330_blind_run.log
echo "selected_tau  $TAU" >> logs/v330_blind_run.log

B1=$(seq 29000 29039)
B2=$(seq 30000 30039)

$PY scripts/110_pusht_lbx.py  --seeds $B1 \
    --label B1_OFF --out 06_pusht/v330_B1_OFF.json \
    > logs/v330_B1_OFF.log 2>&1 &                             P1=$!
$PY scripts/160_pusht_agp.py --seeds $B1 --agp-mode gated \
    --agp-tau "$TAU" --agp-win 5 --agp-k 5 \
    --label B1_AGP --out 06_pusht/v330_B1_AGP.json \
    > logs/v330_B1_AGP.log 2>&1 &                            P2=$!
$PY scripts/110_pusht_lbx.py  --seeds $B2 \
    --label B2_OFF --out 06_pusht/v330_B2_OFF.json \
    > logs/v330_B2_OFF.log 2>&1 &                             P3=$!
$PY scripts/160_pusht_agp.py --seeds $B2 --agp-mode gated \
    --agp-tau "$TAU" --agp-win 5 --agp-k 5 \
    --label B2_AGP --out 06_pusht/v330_B2_AGP.json \
    > logs/v330_B2_AGP.log 2>&1 &                            P4=$!

rc=0
for p in $P1 $P2 $P3 $P4; do
    wait "$p" || rc=1
done

echo "=== v3.30 BLIND done $(date '+%F %T') rc=$rc ===" >> logs/v330_blind_run.log
for a in B1_OFF B1_AGP B2_OFF B2_AGP; do
    f=06_pusht/v330_${a}.json
    if [ -f "$f" ]; then
        echo "OK   $f" >> logs/v330_blind_run.log
    else
        echo "MISS $f" >> logs/v330_blind_run.log
        rc=1
    fi
done
echo "$rc" > logs/v330_blind_done.txt
cat logs/v330_blind_run.log
exit "$rc"
