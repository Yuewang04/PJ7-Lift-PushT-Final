#!/usr/bin/env bash
set -euo pipefail

MODE="${1:-auto}"
echo "============================================================"
echo "  PJ7 Robotic Imitation Learning: End-to-End Reproduction"
echo "  Fudan University Machine Learning Course Project"
echo "============================================================"

if [ "$MODE" = "auto" ]; then
  if python -c "import robosuite, mujoco, torch" >/dev/null 2>&1; then
    echo "[INFO] Detected robosuite + mujoco + torch -> running FULL LIVE reproduction (pytest + audit + e11-smoke + smoke + ext-smoke + eval-main + eval-color + train-smoke)"
    python -m pytest tests -q
    python reproduce.py --mode all --workers 4 --device cpu --color-n 10
  else
    echo "[INFO] MuJoCo/robosuite not installed locally -> running static audit, E11 CPU smoke & offline pytest."
    echo "       Install requirements.txt to run live simulation: ./reproduce.sh eval-main"
    python reproduce.py --mode audit
    python reproduce.py --mode e11-smoke
    python -m pytest tests -q
  fi
else
  python reproduce.py --mode "$MODE" "${@:2}"
fi
