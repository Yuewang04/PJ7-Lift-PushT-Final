#!/usr/bin/env bash
# v3.36 PAM Stage-2: ONE pre-registered blind test, 80 paired fresh seeds.
# Refuses to run if ANY prior v336 blind result exists (no re-seeding,
# no optional stopping, no second look).  The arm is read from the FROZEN
# zero-episode DEV selector output; nothing here chooses or re-ranks arms.
set -u
cd /personal/wy/13_PJ7_Lift_ACT || exit 1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
       NUMEXPR_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 SDL_VIDEODRIVER=dummy
PY=.venv_pusht/bin/python
AUD=.venv/bin/python
SPEC=06_pusht/v336_pam_preregistration.json
SEL=06_pusht/v336_dev_selection.json
ARMF=06_pusht/v336_selected_arm.txt
B1=$(seq 60000 60039)
B2=$(seq 61000 61039)

if ls 06_pusht/v336_B?_*.json >/dev/null 2>&1; then
  echo "REFUSE: prior v336 blind results exist"; exit 1
fi
test -s "$ARMF" || { echo "REFUSE: no selected arm"; exit 1; }
read -r ARM MODE < "$ARMF"
case "$MODE" in low|mid|high) ;; *) echo "REFUSE: bad mode $MODE"; exit 1;; esac

echo "=== v3.36 BLIND start $(date -Is) arm=$ARM mode=$MODE ===" \
    > logs/v336_blind_run.log
# 218 --check also asserts "no v336_D* results", which is a FREEZE-TIME
# condition and is false once Stage-1 DEV has legitimately run.  Use the
# dedicated Stage-2 gate instead; it re-verifies the frozen spec self-hash,
# all freeze-time claims AND that no prior BLIND result exists.
$AUD scripts/219b_v336_stage2_gate.py >> logs/v336_blind_run.log 2>&1
grep -q "V336 STAGE2 GATE PASS" logs/v336_blind_run.log || {
    echo "STAGE2 GATE FAILED"; exit 1; }
sha256sum "$SPEC" "$SEL" "$ARMF" scripts/110_pusht_lbx.py \
    scripts/216_pusht_pam.py >> logs/v336_blind_run.log
echo "selected_arm $ARM $MODE" >> logs/v336_blind_run.log
echo "prior_v336_blind_json 0" >> logs/v336_blind_run.log

$PY scripts/110_pusht_lbx.py --seeds $B1 --label B1_OFF_110 \
    --out 06_pusht/v336_B1_OFF_110.json >> logs/v336_blind_run.log 2>&1 &
$PY scripts/216_pusht_pam.py --seeds $B1 --pam-mode "$MODE" \
    --label "B1_$ARM" --out 06_pusht/v336_B1_PAM.json \
    >> logs/v336_blind_run.log 2>&1 &
$PY scripts/110_pusht_lbx.py --seeds $B2 --label B2_OFF_110 \
    --out 06_pusht/v336_B2_OFF_110.json >> logs/v336_blind_run.log 2>&1 &
$PY scripts/216_pusht_pam.py --seeds $B2 --pam-mode "$MODE" \
    --label "B2_$ARM" --out 06_pusht/v336_B2_PAM.json \
    >> logs/v336_blind_run.log 2>&1 &
wait

echo "=== v3.36 BLIND end $(date -Is) ===" >> logs/v336_blind_run.log
n=$(ls 06_pusht/v336_B?_*.json 2>/dev/null | wc -l)
echo "blind_json_files $n" >> logs/v336_blind_run.log
echo "rc=0 files=$n arm=$ARM mode=$MODE end=$(date -Is)" \
    > logs/v336_blind_done.txt
tail -14 logs/v336_blind_run.log
