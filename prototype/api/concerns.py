"""Pushback from data (LLM v2 step 7, PRD v2 AGT-05, 04c §3 "Disagreeing").

Code works out what is unwise about a change or a start, so Plux can say it before agreeing: never from mood, never
from the model's guess. Two concerns exist today:
- hours_short: fewer weekly hours than now, and the engine's dry run drops topics from the plan.
- prereq_skipped: a topic's direct prerequisites aren't proven yet (the topic map and views.proven_set).
A third, readiness short of a real date, waits for deadlines in the engine (decided 2026-12-01).
Student state is read only through views (the engine lane changes the numbers underneath).
"""

from __future__ import annotations

from prototype.api import views
from prototype.api.explain import topic_name


def _names(ids: list[str]) -> str:
    names = [topic_name(i) for i in ids]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def for_start(w, sid: str, topic: str, proven: set[str] | None = None) -> list[dict]:
    """Starting `topic` now: its direct prerequisites the student hasn't proven. [] when ready or proven already."""
    m = w.kg.micro.get(topic)
    if not m:
        return []
    proven = views.proven_set(w, sid) if proven is None else proven
    if topic in proven:
        return []
    missing = [r for r in (m.get("requires") or []) if r not in proven]
    if not missing:
        return []
    return [{"kind": "prereq_skipped", "topic": topic, "missing": missing,
             "words": f"{topic_name(topic)} builds on {_names(missing)}, which you haven't proven yet."}]


def for_change(w, sid: str, kind: str, payload: dict) -> list[dict]:
    """A plan change: what it costs that the student should hear first. [] when nothing is unwise. Read from the
    engine's dry run (World.preview, on a copy of the student), never from raw mastery fields."""
    if kind == "set_hours":
        try:
            asked = float(payload.get("hours_per_week"))
        except (TypeError, ValueError):
            return []
        now = float(w.profile(sid).weekly_hours_available or 0)
        if asked >= now:
            return []
        pv = w.preview(sid, "set_hours", {"hours_per_week": asked})
        dropped = [str(b).split(" ")[0] for b in ((pv.get("delta") or {}).get("pruned_micro_bundles") or [])]
        if not pv.get("valid") or not dropped:
            return []
        goal = [d for d, b in zip(dropped, (pv.get("delta") or {}).get("pruned_micro_bundles") or [])
                if "GOAL_PATH" in str(b)]
        named = (goal or dropped)[:2]
        return [{"kind": "hours_short", "asked": asked, "now": now, "dropped": dropped, "goal_dropped": goal,
                 "words": f"At {asked:g} hour{'' if asked == 1 else 's'} a week, {len(dropped)} topics drop out of "
                          f"your plan, including "
                          f"{_names(named)}" + (", which your goal needs." if goal else ".")}]
    return []


def on_actions(w, sid: str, actions: list[dict]) -> list[dict]:
    """Practise buttons for a topic that isn't ready carry its concerns. Other actions are returned as they are."""
    proven = None
    out = []
    for a in actions or []:
        topic = (a.get("payload") or {}).get("topic") if a.get("type") == "practise" else None
        if topic:
            proven = views.proven_set(w, sid) if proven is None else proven
            found = for_start(w, sid, topic, proven)
            if found:
                a = {**a, "concerns": found}
        out.append(a)
    return out
