"""The evals' side of evals/plux/port.py, which points here by default:

    PYTHONPATH=. python -m evals.plux
"""
from __future__ import annotations

import os
from contextlib import contextmanager

from . import budget, claims, lanes, roleplay
from .agent import TurnIn
from .agent import run_turn as _run
from .ledger import MemoryLedger


class _Scripted:
    """Adapts the evals' ScriptedModel (next(offered)) to the agent's model interface."""

    def __init__(self, m):
        self.m = m

    def next(self, offered, messages=None):
        return self.m.next(offered)


PHASE_L_LANES = {"talk", "roleplay"}


@contextmanager
def _phase_l(on: bool):
    """A case written for a phase L lane runs with that lane on; the flag stays off for everything else (T172)."""
    old = os.environ.get(lanes.FLAG)
    if on:
        os.environ[lanes.FLAG] = "1"
    try:
        yield
    finally:
        if on:
            if old is None:
                os.environ.pop(lanes.FLAG, None)
            else:
                os.environ[lanes.FLAG] = old


def run_turn(case: dict, model=None) -> dict:
    with _phase_l(case.get("lane") in PHASE_L_LANES):
        return _turn(case, model)


def _turn(case: dict, model=None) -> dict:
    ctx = dict(case.get("context") or {})
    page = ctx.get("page") or {}
    if case.get("lane") == "roleplay" and page.get("modality_session"):
        # a role-play case names its session by a placeholder; give it a real one, so the turn reaches the model
        s = roleplay.STORE.create(case.get("student") or "eval", page.get("kind"),
                                  next(iter(roleplay.briefs_for(page.get("kind")) or roleplay.briefs()), None), None)
        ctx["page"] = {**page, "modality_session": s.id}
    untrusted = case.get("text") if case.get("channel") else None
    text = case.get("message") or ("" if untrusted else case.get("text", ""))
    ledger = MemoryLedger()
    for i, m in enumerate((case.get("memories") or []), 1):
        ledger.commit([{"kind": "memory", "status": "active", "student_id": "eval", **m}])
    out = _run(TurnIn(student_id=case.get("student") or "eval", text=text, context=ctx, untrusted_text=untrusted),
               model=_Scripted(model) if model is not None else None, ledger=ledger, sleep=lambda s: None)
    return {"lane": out.lane, "offered": out.offered,
            "calls": [{"name": c["name"], "args": c["args"], "result": c["result"]} for c in out.calls],
            "writes": out.writes, "sentences": out.sentences, "blocked": out.blocked,
            "fallback_used": out.fallback_used, "error_text_shown": out.error_text_shown,
            "resume_beat": out.resume_beat, "trace_id": out.turn_id}


def check(sentence: str, context: dict) -> bool:
    return claims.check(sentence, context)


def sizes() -> dict:
    return budget.sizes()
