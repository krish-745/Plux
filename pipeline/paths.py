"""Where each graph lives: FUNDA_GRAPH=cs (default) or me picks kg/<graph>/ and work/<graph>/ (D014).

Every pipeline script takes KG and WORK from here, so a CSE run and an ME run can never write over each other.
KG_CODE is kg/ itself, where build.py and load_pg.py live.
"""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GRAPH = os.environ.get("FUNDA_GRAPH", "cs")
if GRAPH not in ("cs", "me", "founder", "design"):  # founder, design: standalone goal graphs (D016)
    raise SystemExit(f"FUNDA_GRAPH must be cs, me, founder or design, not {GRAPH!r}")
KG_CODE = REPO / "kg"
KG = KG_CODE / GRAPH
WORK = REPO / "work" / GRAPH
SFX = os.environ.get("FUNDA_SFX", "")
