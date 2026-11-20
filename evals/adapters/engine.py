"""Seam to stream 5's engine. The harness never copies engine code; it imports it from a checkout.

Set ENGINE_PATH to a directory holding `engine/` (for example a git worktree of wbs/5.1-research).
Unset, every engine measure reports "not wired". The engine is read-only here.
"""
from __future__ import annotations

import importlib
import json
import os
import statistics
import subprocess
import sys
import types
from pathlib import Path

from evals.sim.items import bank
from evals.sim.model import SimStudent, from_elo, to_elo

# M-07 "usable diagnosis" (PROPOSED by tech-pm, 2026-11-12; needs tech-2 and tech-lead's yes):
# at stop, the engine's belief, mapped to 0..1, is within USABLE of the hidden mastery.
USABLE = 0.15


def load():
    path = os.environ.get("ENGINE_PATH")
    if not path or not (Path(path) / "engine").is_dir():
        return None
    if path not in sys.path:
        sys.path.insert(0, path)
    # engine/__init__.py imports check -> app.validator -> sqlalchemy (a DB driver) even though diagnose is pure.
    # Load only the modules we need, under a bare package, so the harness needs no database libraries.
    if "engine" not in sys.modules:
        pkg = types.ModuleType("engine")
        pkg.__path__ = [str(Path(path) / "engine")]
        sys.modules["engine"] = pkg
    return {m: importlib.import_module(f"engine.{m}") for m in ("types", "diagnose")}


def _commit(path: str) -> str:
    """Provenance as a commit id, never a local path (paths carry usernames)."""
    r = subprocess.run(["git", "-C", path, "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip() or "unknown"


def _outside_cards(path: str) -> list[str]:
    """Cards the engine itself models as one leaf (`topics: []`). Graph-backed cards have many leaves,
    and the simulator has no leaf-level truth yet, so they are not measured."""
    sample = Path(path) / "engine" / "data" / "cards.sample.json"
    raw = json.loads(sample.read_text(encoding="utf-8"))["cards"]
    return sorted(c["id"] for c in raw if not c["topics"])


def m07(hidden: list[dict]):
    """Run the real diagnose('gaps') against simulated students, on the engine's one-leaf cards only.
    Reported beside a prior-only baseline (belief 0.5, zero questions)."""
    eng = load()
    if eng is None:
        return None
    T, D = eng["types"], eng["diagnose"]
    path = os.environ["ENGINE_PATH"]
    items = bank()
    cards = [c for c in _outside_cards(path) if c in items]
    asked, usable, baseline, runs = [], [], [], 0
    for h in hidden:
        sim = SimStudent.from_hidden(h, run_seed=7)
        for card in cards:
            leaf = f"card:{card}"
            cdef = T.CardDef(id=card, name=card, topics=(), leaves=frozenset({leaf}), journeys=())
            ebank = {it.id: T.Item(it.id, {leaf: 1.0}, to_elo(it.difficulty)) for it in items[card]}
            answers = []
            diag = D.diagnose(cdef, answers, ebank, "gaps")
            while diag.next_item:
                it = next(i for i in items[card] if i.id == diag.next_item)
                a = sim.answer(it, day=0.0)
                answers.append(T.Answer(it.id, a.correct, a.hinted))
                diag = D.diagnose(cdef, answers, ebank, "gaps")
            runs += 1
            asked.append(diag.asked)
            usable.append(abs(from_elo(diag.ability[leaf]) - h["mastery"][card]) <= USABLE)
            baseline.append(abs(0.5 - h["mastery"][card]) <= USABLE)
    return {"runs": runs, "cards": len(cards), "median_questions": statistics.median(asked),
            "max_questions": max(asked), "usable_share": round(statistics.mean(usable), 3),
            "baseline_share": round(statistics.mean(baseline), 3),
            "usable_definition": f"|belief - hidden| <= {USABLE}", "engine_commit": _commit(path),
            "scope": "engine one-leaf cards only; graph-backed cards not measured (needs leaf-level truth)"}
