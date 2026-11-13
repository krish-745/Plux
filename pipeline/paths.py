"""Where pipeline state lives, per graph: FUNDA_GRAPH=cs (default) or me picks work/<graph>/.

Every pipeline script takes WORK from here, so a CSE run and an ME run can never write over each other.
"""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GRAPH = os.environ.get("FUNDA_GRAPH", "cs")
if GRAPH != "cs":
    # shortcut: only cs until kg/ is split into kg/cs and kg/me (Part 2); before that, link.py with me would delete CSE files
    raise SystemExit(f"FUNDA_GRAPH must be cs for now, not {GRAPH!r}")
WORK = REPO / "work" / GRAPH
SFX = os.environ.get("FUNDA_SFX", "")
