#!/usr/bin/env bash
# v3.29 TSA -- three independent blocks, eight arms, real episodes.
# Single-thread BLAS: the 152-core host is shared; without this, each python
# process opens 16+ threads and all arms stall (observed in v3.27).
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
SPEC=06_pusht/v329_tsa_preregistration.json
[ -f "$SPEC" ] || { echo "FATAL: pre-registration $SPEC missing"; exit 1; }
echo "=== v3.29 start $(date '+%F %T') ===" > logs/v329_run.log
echo "spec_mtime $(stat -c %y "$SPEC")" >> logs/v329_run.log
echo "spec_sha   $(sha256sum "$SPEC" | cut -d' ' -f1)" >> logs/v329_run.log

# Explicit standalone commands (no shell functions in background: a '&'
# backgrounded function runs in a subshell and silently loses state).

$PY scripts/110_pusht_lbx.py --seeds $(seq 24000 24039) \
    --label A_OFF --out 06_pusht/v329_A_OFF.json \
    > logs/v329_A_OFF.log 2>&1 &                                    P1=$!
$PY scripts/154_pusht_tsa.py --seeds $(seq 24000 24039) --tsa-k 1 \
    --label A_TSA_K1 --out 06_pusht/v329_A_TSA_K1.json \
    > logs/v329_A_TSA_K1.log 2>&1 &                                P2=$!
$PY scripts/154_pusht_tsa.py --seeds $(seq 24000 24039) --tsa-k 5 \
    --label A_TSA_K5 --out 06_pusht/v329_A_TSA_K5.json \
    > logs/v329_A_TSA_K5.log 2>&1 &                                P3=$!
$PY scripts/110_pusht_lbx.py --seeds $(seq 25000 25039) \
    --label B_OFF --out 06_pusht/v329_B_OFF.json \
    > logs/v329_B_OFF.log 2>&1 &                                    P4=$!
$PY scripts/154_pusht_tsa.py --seeds $(seq 25000 25039) --tsa-k 5 \
    --label B_TSA_K5 --out 06_pusht/v329_B_TSA_K5.json \
    > logs/v329_B_TSA_K5.log 2>&1 &                                P5=$!
$PY scripts/110_pusht_lbx.py --seeds $(seq 26000 26039) \
    --label C_OFF --out 06_pusht/v329_C_OFF.json \
    > logs/v329_C_OFF.log 2>&1 &                                    P6=$!
$PY scripts/154_pusht_tsa.py --seeds $(seq 26000 26039) --tsa-k 3 \
    --label C_TSA_K3 --out 06_pusht/v329_C_TSA_K3.json \
    > logs/v329_C_TSA_K3.log 2>&1 &                                P7=$!
$PY scripts/154_pusht_tsa.py --seeds $(seq 26000 26039) --tsa-k 9 \
    --label C_TSA_K9 --out 06_pusht/v329_C_TSA_K9.json \
    > logs/v329_C_TSA_K9.log 2>&1 &                                P8=$!

rc=0
for p in $P1 $P2 $P3 $P4 $P5 $P6 $P7 $P8; do
    wait "$p" || rc=1
done

echo "=== v3.29 done $(date '+%F %T') rc=$rc ===" >> logs/v329_run.log
for f in 06_pusht/v329_A_OFF.json 06_pusht/v329_A_TSA_K1.json \
         06_pusht/v329_A_TSA_K5.json 06_pusht/v329_B_OFF.json \
         06_pusht/v329_B_TSA_K5.json 06_pusht/v329_C_OFF.json \
         06_pusht/v329_C_TSA_K3.json 06_pusht/v329_C_TSA_K9.json; do
    if [ -f "$f" ]; then
        echo "OK   $f" >> logs/v329_run.log
    else
        echo "MISS $f" >> logs/v329_run.log
        rc=1
    fi
done
echo "$rc" > logs/v329_done.txt
cat logs/v329_run.log
exit "$rc"
