#!/usr/bin/env bash
# v3.48 UNIQUE pre-registered blind test, shard I (0..3).
# Guard: the blind-start marker must exist, and NO prior B?_* result may
# exist.  This is the ONE and ONLY blind test; no re-run, no seed top-up.
set -euo pipefail
cd /personal/wy/13_PJ7_Lift_ACT
I="$1"
if [ ! -f 06_pusht/v348_blind_started.json ]; then
  echo "REFUSE: blind-start marker missing" >&2; exit 1
fi
if ls 06_pusht/v348_B?_*.json >/dev/null 2>&1; then
  echo "REFUSE: prior v348 blind results exist" >&2; exit 1
fi
case "$I" in
 0) P="94400 94401 94402 94403 94404 94405 94406 94407 94408 94409"; \
    Q="94500 94501 94502 94503 94504 94505 94506 94507 94508 94509";;
 1) P="94410 94411 94412 94413 94414 94415 94416 94417 94418 94419"; \
    Q="94510 94511 94512 94513 94514 94515 94516 94517 94518 94519";;
 2) P="94420 94421 94422 94423 94424 94425 94426 94427 94428 94429"; \
    Q="94520 94521 94522 94523 94524 94525 94526 94527 94528 94529";;
 3) P="94430 94431 94432 94433 94434 94435 94436 94437 94438 94439"; \
    Q="94530 94531 94532 94533 94534 94535 94536 94537 94538 94539";;
 *) echo "bad shard $I" >&2; exit 1;;
esac
echo "=== UNIQUE BLIND SHARD $I B1 ==="
bash scripts/run_v348_paired.sh \
     "06_pusht/v348_B1_OFF_s${I}.json" \
     "06_pusht/v348_B1_ON_s${I}.json" $P
echo "=== UNIQUE BLIND SHARD $I B2 ==="
bash scripts/run_v348_paired.sh \
     "06_pusht/v348_B2_OFF_s${I}.json" \
     "06_pusht/v348_B2_ON_s${I}.json" $Q
echo "UNIQUE BLIND SHARD $I DONE"
