#!/bin/bash
# v26 双臂：一条带 30 局，切 6 份并行（每份 5 局），最后合并
# 用法: bash run_v26.sh <start_seed> <tag>
set -u
cd /personal/wy/13_PJ7_Lift_ACT
START=${1:-60000}
TAG=${2:-old}
PY=.venv/bin/python
OUTDIR=results/v26_handover
mkdir -p "$OUTDIR"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 MUJOCO_GL=egl

rm -f "$OUTDIR"/${TAG}_part*.json
for i in 0 1 2 3 4 5; do
  s0=$((START + i * 5))
  seeds=$(python -c "import sys;print(','.join(str(int(sys.argv[1])+k) for k in range(5)))" $s0)
  (
    $PY handover_v26.py --seeds "$seeds" --out "$OUTDIR/${TAG}_part${i}.json" \
      > "$OUTDIR/${TAG}_part${i}.log" 2>&1
  ) &
done
wait

$PY - "$OUTDIR" "$TAG" <<'EOF'
import glob, json, sys
d, tag = sys.argv[1], sys.argv[2]
rows = []
for f in sorted(glob.glob("%s/%s_part*.json" % (d, tag))):
    rows += json.load(open(f))["rows"]
rows.sort(key=lambda r: r["seed"])
n_ok = sum(1 for r in rows if r.get("success"))
n_hold = sum(1 for r in rows if r.get("success_hold"))
first = sum(1 for r in rows if r.get("success") and r.get("profile") == "near")
prof = {}
for r in rows:
    if r.get("success"):
        prof[r["profile"]] = prof.get(r["profile"], 0) + 1
out = dict(protocol="v26 = v25 + mid profile (0.032) + stage pull-back retry when stage_err>0.10",
           tag=tag, n_total=len(rows), n_ok=n_ok, n_hold=n_hold,
           rate=round(n_ok / max(len(rows), 1), 4),
           near_first_ok=first, winner_profiles=prof, rows=rows)
json.dump(out, open("%s/%s_merged.json" % (d, tag), "w"), indent=2)
print("MERGED %s n_ok=%d/%d near_first=%d profiles=%s" % (tag, n_ok, len(rows), first, prof))
EOF
