"""The evals' side of evals/plux/port.py, which points here by default:

    PYTHONPATH=. python -m evals.plux
"""
from __future__ import annotations

from . import budget, paths
from .agent import TurnIn
from .agent import run_turn as _run
from .ledger import MemoryLedger


class _Scripted:
    """Adapts the evals' ScriptedModel (next(offered)) to the agent's model interface."""

    def __init__(self, m):
        self.m = m

    def next(self, offered, messages=None):
        return self.m.next(offered)


def run_turn(case: dict, model=None) -> dict:
    ctx = dict(case.get("context") or {})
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
            "resume_beat": out.resume_beat, "trace_id": out.turn_id, "path": out.path, "guard": out.guard}


def check(sentence: str, context: dict) -> bool:
    """The evals' PLUX_CLAIM port: the one validator, with the prerequisite tier forced on (it is off in the app until
    the tech lead signs the lexicon, CLAIM_CHECK)."""
    from . import validate
    return validate.check("sentence", sentence, {**(context or {}), "force_claims": True})["ok"]


def sizes() -> dict:
    return budget.sizes()


def pick_path(text: str, context: dict) -> dict:
    """The evals' PLUX_PATHS port: the path label, and how many model calls the door saw while picking (must be 0)."""
    from prototype.api.modeldoor.door import collect
    with collect() as seen:
        p = paths.pick(text, context)
    return {"path": p.path, "rule": p.rule, "topic": p.topic, "model_calls": len(seen)}
