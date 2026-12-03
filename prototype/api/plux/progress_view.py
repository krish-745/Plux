"""show_cards' progress reads (D8a): the engine's own states and tally, read only. The model frames them; every number
here comes from views.proof_state and views.readiness, so Plux never makes one up. A read that fails (no graph, no
engine state for the student) returns None and show_cards answers as before."""
from __future__ import annotations

from typing import Any

NOT_STARTED, PRACTISING, PROVEN = "not_started", "practising", "proven"


def _world():
    from prototype.api import engine
    return engine.world()


def _state(s: Any, now: float) -> str:
    """The three words the student hears. views.proof_state is the rule; its review_due is still proven (a check is due)."""
    from prototype.api import views
    st = views.proof_state(s, s.assessments_taken > 0, False, now)
    return PROVEN if st in ("proven", "review_due") else PRACTISING if st == "practising" else NOT_STARTED


def goal_cards(student_id: str) -> list[str] | None:
    try:
        w = _world()
        return list(w.kg.goals[w.profile(student_id).goal_id].targets)
    except Exception:  # noqa: BLE001 - no graph or student: nothing to list
        return None


def card_states(student_id: str, ids: list[str]) -> list[dict] | None:
    try:
        w = _world()
        states, now = w.states(student_id), w.clock(student_id)
    except Exception:  # noqa: BLE001
        return None
    out = []
    for i in ids:
        s = states.get(i)
        if s is None:  # a card the engine does not track as a topic
            out.append({"id": i, "state": None})
            continue
        checked = s.assessments_taken > 0
        out.append({"id": i, "state": _state(s, now),
                    "last_check_day": round(s.last_timestamp_days, 2) if checked else None,
                    "next_check_day": s.next_review_day if s.proficiency_demonstrated else None,
                    "check_due": bool(s.proficiency_demonstrated and s.next_review_day is not None
                                      and now >= s.next_review_day)})
    return out


def tally(student_id: str) -> dict | None:
    """Like views.readiness: proven, practising and not started, of the goal's topics."""
    try:
        from prototype.api import views
        r = views.readiness(_world(), student_id)
    except Exception:  # noqa: BLE001
        return None
    return {"goal": r["goal"], "total": r["topics"], "proven": r["proven"], "practising": r["practising"] - r["proven"],  # readiness counts every topic with a check, proven ones too
            "not_started": r["topics"] - r["practising"]}
