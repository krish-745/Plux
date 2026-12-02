"""Session goal (B-2d.6, context block 3b): code proposes, the model may adjust, code checks.

- propose: the next plan step (views.today), as {topic, name, minutes, why, by: "code"}.
- check:   a goal must point to a real skill (in the graph) that is in the student's plan this week (a block or a
           review due), with minutes between MIN_MINUTES and MAX_MINUTES. This is the validator rule ARCHITECTURE §4.5
           lists for `plux/validate.check("session_goal", …)`, which calls this function.
- adjust:  the model's change (another topic, other minutes) is taken only if it passes check; else the code goal
           stands and the refusal is counted in `degraded`.
- ensure:  one goal per thread, kept in p1_threads.state, set at the thread's first main call.
Shared code: the Professor uses it today, and Plux reuses it as a library (N2, DECISIONS §6 3 Dec).
"""

from __future__ import annotations

from typing import Any

MIN_MINUTES, MAX_MINUTES = 5, 180


def plan_topics(w, sid: str) -> set[str]:
    from prototype.api import views

    wk = views.week(w, sid)
    out = {b.get("topic") for b in wk["blocks"]}
    for r in wk.get("reviews_due") or []:
        out.add(r.get("topic") if isinstance(r, dict) else r)
    return {x for x in out if x}


def propose(w, sid: str, minutes: int = 30) -> dict | None:
    from prototype.api import views
    from prototype.api.explain import topic_name

    step = views.today(w, sid, minutes)["step"]
    if not step:
        return None
    return {"topic": step["topic"], "name": topic_name(step["topic"]), "minutes": int(step["minutes"]),
            "why": step.get("reason_words") or "", "by": "code"}


def check(w, sid: str, goal: Any) -> tuple[bool, str | None]:
    """(ok, why not). The rule: a real skill in the plan, for a sensible time."""
    if not isinstance(goal, dict) or not goal.get("topic"):
        return False, "no topic"
    tid = str(goal["topic"])
    if tid not in w.kg.micro:
        return False, f"{tid} is not a skill in the graph"
    if tid not in plan_topics(w, sid):
        return False, f"{tid} is not in this week's plan"
    try:
        m = int(goal.get("minutes"))
    except (TypeError, ValueError):
        return False, "minutes missing"
    if not MIN_MINUTES <= m <= MAX_MINUTES:
        return False, f"{m} minutes is outside {MIN_MINUTES}-{MAX_MINUTES}"
    return True, None


def adjust(w, sid: str, goal: dict, change: dict) -> tuple[dict, str | None]:
    """The model's adjustment, if it passes the check; else the code goal and the reason it was refused."""
    from prototype.api import degraded
    from prototype.api.explain import topic_name

    cand = {**goal, **{k: change[k] for k in ("topic", "minutes", "why") if k in change}, "by": "model"}
    if cand.get("topic") != goal.get("topic"):
        cand["name"] = topic_name(str(cand["topic"])) if cand.get("topic") in w.kg.micro else str(cand.get("topic"))
    ok, why = check(w, sid, cand)
    if ok:
        return cand, None
    degraded.note("validator", "session_goal_refused")
    return goal, why


def ensure(w, thread: dict) -> dict | None:
    """The thread's session goal: the stored one, else a new proposal stored on the thread. Never raises."""
    try:
        state = thread.get("state") or {}
        if isinstance(state, dict) and state.get("session_goal"):
            return state["session_goal"]
        goal = propose(w, thread["student_id"])
        if goal is None:
            return None
        from psycopg.types.json import Jsonb

        from prototype.api import db

        with db.cursor() as cur:
            cur.execute("UPDATE p1_threads SET state = coalesce(state, '{}'::jsonb) || %s WHERE id=%s",
                        (Jsonb({"session_goal": goal}), thread["id"]))
        thread["state"] = {**(state if isinstance(state, dict) else {}), "session_goal": goal}
        return goal
    except Exception:  # noqa: BLE001 - a missing goal never breaks a turn
        return None


def render(goal: dict | None) -> str:
    if not goal:
        return ""
    why = f", because it's {goal['why']}" if goal.get("why") else ""
    return f"Session goal: {goal.get('name') or goal['topic']} (`{goal['topic']}`), about {goal['minutes']} minutes{why}."
