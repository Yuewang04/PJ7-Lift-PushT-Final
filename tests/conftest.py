"""Make pj7 and reference_experiments importable for offline tests (no MuJoCo / robosuite needed)."""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CODE = REPO / "03_代码与复现"
for p in (CODE, CODE / "reference_experiments"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
