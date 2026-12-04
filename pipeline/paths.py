"""Where each graph lives: FUNDA_GRAPH=cs (default) or me picks kg/<graph>/ and work/<graph>/ (D014).

Every pipeline script takes KG and WORK from here, so a CSE run and an ME run can never write over each other.
KG_CODE is kg/ itself, where build.py and load_pg.py live.
"""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GRAPH = os.environ.get("FUNDA_GRAPH", "cs")
if GRAPH not in ("cs", "me", "econ", "founder", "design", "upsc", "common"):  # founder, design: standalone goal graphs (D016)
    raise SystemExit(f"FUNDA_GRAPH must be cs, me, econ, founder, design or common, not {GRAPH!r}")
KG_CODE = REPO / "kg"
KG = KG_CODE / GRAPH
# kg/common: the first year and the IDE/HSS pool, one copy shared by cs and me (written by the cs run's link.py)
COMMON = KG_CODE / "common"
ROOTS = (KG, COMMON) if GRAPH in ("cs", "me", "econ") else (KG,)


def rel(p):
    """A kg/ file's path inside its root (cse/courses/X.json, common/questions/Y.json)."""
    return next(p.relative_to(r) for r in ROOTS if p.is_relative_to(r))


def kg_glob(pattern):
    """Files matching pattern in every root of the active graph, in the order of their path inside the root."""
    return sorted((p for r in ROOTS for p in r.glob(pattern)), key=lambda p: rel(p).as_posix())
WORK = REPO / "work" / ("cs" if GRAPH == "common" else GRAPH)  # common: the cs run tagged, rated and wrote kg/common
SFX = os.environ.get("FUNDA_SFX", "")
