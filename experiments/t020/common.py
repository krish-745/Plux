"""Shared setup for T020 experiments: load the harness (sim-1, item bank, hidden students) and the engine's pure
modules without database libraries. Every experiment imports from here so all of them see the same students."""
from __future__ import annotations

import importlib
import json
import os
import subprocess
import sys
import types
from functools import lru_cache
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "experiments" / "t020" / "out"
GRAPH_REF = "1d32a5d"  # Graph snapshot used in the paired e12 cohort run.
GOAL_LEVEL = 0.70  # a card's goal level (master plan §0: "the goal's 0.70")
HARNESS_BAR = 0.80  # the harness's stricter bar, reported beside it


@lru_cache(maxsize=None)
def harness(*, include_hidden=True):
    hp = os.environ.get("HARNESS_PATH")
    if not hp or not (Path(hp) / "evals").is_dir():
        sys.exit("set HARNESS_PATH to a checkout of wbs/2.2-harness")
    for p in (hp, str(REPO)):
        if p not in sys.path:
            sys.path.insert(0, p)
    if "engine" not in sys.modules:
        pkg = types.ModuleType("engine")
        pkg.__path__ = [str(REPO / "engine")]
        sys.modules["engine"] = pkg
    from evals.sim import model
    if os.environ.get("T020_GUESS"):  # side run only: change sim-1's guessing floor
        model.GUESS = float(os.environ["T020_GUESS"])
    from evals.sim.items import bank
    from evals.sim.validity import load_hidden
    return types.SimpleNamespace(
        path=hp, model=model, bank=bank(), hidden=load_hidden() if include_hidden else [], SimStudent=model.SimStudent,
        to_elo=model.to_elo, from_elo=model.from_elo, version=model.VERSION,
        T=importlib.import_module("engine.types"), D=importlib.import_module("engine.diagnose"))


def commit(path) -> str:
    r = subprocess.run(["git", "-C", str(path), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip() or "unknown"


def one_leaf_cards() -> list[str]:
    raw = json.loads((REPO / "engine" / "data" / "cards.sample.json").read_text(encoding="utf-8"))["cards"]
    h = harness()
    return sorted(c["id"] for c in raw if not c["topics"] and c["id"] in h.bank)


def provenance() -> dict:
    h = harness()
    return {"harness": f"{h.version}@{commit(h.path)}", "engine": commit(REPO)}


def write(name: str, obj) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / name
    p.write_text(json.dumps(obj, indent=1, default=float), encoding="utf-8")
    return p
