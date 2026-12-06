"""The week from the core loop's planner (V2_FINAL_INTEGRATION.md, step 7).

`CoreLoop.plan_week` (experiments/core_loop_final/planner/weekly.py) builds the week from the student's courses and
goal, the loop's skill states and the academics/goal split. This module is the host side of it:

- `sync_student` writes the host's facts (profile, goal, grades, weekly hours, CPI) into the planner's own cl_p2_*
  tables. The host's tables stay the source of truth; the planner's rows are a copy, stamped at a fixed time so a
  sync updates them in place, whatever the student's clock says.
- `week_for` plans (or reads back the plan made for the same facts) and maps the result to the dict that
  `micro.build_week` returns, so every screen that reads `plan["week"]` keeps working, and adds `split`,
  `scenarios` and `source: "core_loop"`.
- `replan_after_answer` re-plans after a recorded answer, once per answer (the answer's id is the event id).

`P1_WEEK_PLANNER=p1_3` keeps the old week (the 60/40 `build_week`). If the planner raises, the caller keeps the old
week and a warning is logged, so a page never breaks.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

log = logging.getLogger("funda.week")

MARK = "core_loop"
PRESETS = ("PROTECT_CPI", "BALANCED", "GOAL_SPRINT")
SYNC_AT = datetime(2020, 1, 1, tzinfo=UTC)  # every synced fact is stamped here: a sync updates the rows in place
_UNKNOWN_GRADE = 0.9  # a completed course with no grade on file: passed, not the DD that opens an improvement
# the planner's block reasons in the host's words (prototype/api/reasons.py reads these)
REASONS = {"review_due": "REVIEW", "weak_skill": "REMEDIATION", "prerequisite": "REMEDIATION",
           "current_course": "COURSE_PATH", "goal_gap": "GOAL_PATH"}
CHECK_KINDS = ("check", "confirm", "review_confirm")
CARRIED = ("self_study", "unverified", "no_check_material", "interest", "mode", "sprint_reason")  # host-only fields


def planner_name() -> str:
    return "p1_3" if os.environ.get("P1_WEEK_PLANNER", "").strip().lower() == "p1_3" else MARK


def enabled() -> bool:
    from prototype.api import core_loop_runtime

    return planner_name() == MARK and core_loop_runtime.enabled()


@contextmanager
def _planner_conn():
    """The planner's connection: tuple rows (its KG reads them), its own transaction."""
    import psycopg
    from psycopg.rows import tuple_row

    from prototype.api.config import get_p1_settings

    with psycopg.connect(get_p1_settings().database_url, row_factory=tuple_row) as conn:
        yield conn


def _onboarding(conn):
    from experiments.core_loop_final.planner.engine import Engine
    from experiments.core_loop_final.planner.onboarding import Onboarding

    return Onboarding(Engine(conn))


# ---------------------------------------------------------------------------------------------------- host facts
def _grades(w, sid: str, profile):
    """Passed courses with their grades in [0, 1]: the academic record first, then the profile's own list."""
    from experiments.core_loop_final.planner.prior import CourseGrade

    out: dict[str, CourseGrade] = {}
    try:
        rows = w.store.latest_academic_record(sid)
    except Exception:  # noqa: BLE001  (a store without the record table: the profile's list below)
        rows = []
    for r in rows:
        if r.result == "passed" and r.grade_scale:
            out[r.course_code] = CourseGrade(r.course_code, round(min(1.0, r.grade / r.grade_scale), 3),
                                             SYNC_AT + timedelta(days=30 * int(r.term)), semester=int(r.term))
    for code, grade in profile.completed_courses.items():
        if code not in out:
            out[code] = CourseGrade(code, _UNKNOWN_GRADE if grade is None else float(grade),
                                    SYNC_AT + timedelta(days=30 * max(1, int(profile.current_semester) - 1)))
    return [out[c] for c in sorted(out)]


def _facts(w, sid: str, onboarding) -> dict:
    from prototype.api import programmes
    from experiments.core_loop_final.planner import store as p2

    p = w.profile(sid)
    known = set(onboarding.eng.kg.goals())
    from prototype.api.todo_dated_goals import GRAPH_TO_ENGINE
    to_kg = {host: kg for kg, host in GRAPH_TO_ENGINE.items()}
    to_kg.update({"GOAL_SWE": "goal_software_engineer", "GOAL_HIGHER_STUDIES": "goal_gate_cs"})
    host_ids = [g for g in [p.goal_id, *p.goal_ids] if g]
    ids = [g for g in dict.fromkeys(to_kg.get(h, h) for h in host_ids) if g in known]
    programme = programmes.key(p.programme) or programmes.MAIN  # an unmapped branch is planned on the main programme
    old = p2.profile_at(onboarding.eng.conn, sid, SYNC_AT)
    semester_plan = dict(old.constraints.get("semester_plan", {}))
    if p.cgpa_known:
        semester_plan["cpi"] = round(float(p.cgpa), 2)
    else:
        semester_plan.pop("cpi", None)
    semester_plan["consecutive_low_cpi_semesters"] = int(p.consecutive_low_cpi_semesters)
    return {
        "programme": programme, "year": int(p.year), "semester": int(p.current_semester),
        "goals": [(g, i == 0) for i, g in enumerate(ids)],
        "grades": _grades(w, sid, p),
        "hours_per_week": float(p.weekly_hours_available) if p.weekly_hours_available else None,
        "constraints": {**old.constraints, "semester_plan": semester_plan},
    }


def _facts_key(facts: dict) -> str:
    raw = {**facts, "grades": [(g.course_id, g.grade, g.semester) for g in facts["grades"]]}
    return hashlib.sha256(json.dumps(raw, sort_keys=True, default=str).encode()).hexdigest()[:16]


def sync_student(conn, w, sid: str, onboarding=None) -> bool:
    """Copy the host's facts for `sid` into the planner's tables (conn: a tuple-row connection). Returns True when
    anything was written. Fields the host has no value for stay None (not touched). The caller commits."""
    from experiments.core_loop_final.planner import store as p2

    onboarding = onboarding or _onboarding(conn)
    facts = _facts(w, sid, onboarding)
    constraints = facts.pop("constraints")
    key = _facts_key({**facts, "cpi": constraints["semester_plan"].get("cpi"),
                      "low": constraints["semester_plan"]["consecutive_low_cpi_semesters"]})
    if constraints.get("host_sync") == key:
        return False
    onboarding.save_facts(sid, SYNC_AT, **{k: v for k, v in facts.items() if v not in (None, [])},
                          grade_source="record", constraints={**constraints, "host_sync": key})
    wanted = {g for g, _ in facts["goals"]}
    for goal in p2.goals_at(conn, sid, SYNC_AT):  # a goal the student dropped stops counting
        if goal.goal_id not in wanted and wanted:
            p2.set_goal(conn, sid, goal.goal_id, SYNC_AT, False, active=False)
    return True


def set_preset(w, sid: str, preset: str) -> str:
    """Save the student's split preset (PROTECT_CPI, BALANCED or GOAL_SPRINT) on the planner's profile."""
    from experiments.core_loop_final.planner import store as p2

    if preset not in PRESETS:
        raise ValueError(f"preset must be one of {PRESETS}")
    with _planner_conn() as conn:
        onboarding = _onboarding(conn)
        sync_student(conn, w, sid, onboarding)
        old = p2.profile_at(conn, sid, SYNC_AT)
        options = {**old.constraints.get("semester_plan", {}), "split_preset": preset}
        p2.set_profile(conn, sid, SYNC_AT, constraints={**old.constraints, "semester_plan": options})
        conn.commit()
    forget(sid)  # the next read plans with the new split, not the cached week
    return preset


def preset_of(sid: str) -> str:
    from experiments.core_loop_final.planner import store as p2

    with _planner_conn() as conn:
        p2.migrate(conn)
        return p2.profile_at(conn, sid, SYNC_AT).constraints.get("semester_plan", {}).get("split_preset", "BALANCED")


# ---------------------------------------------------------------------------------------------------- the week
def _fingerprint(loop_conn, sid: str, facts_key: str, at: datetime) -> str:
    n = loop_conn.execute("SELECT count(*) AS n, coalesce(max(id), 0) AS last FROM cl_answer_log WHERE learner_id=%s",
                          (sid,)).fetchone()
    return hashlib.sha256(f"{facts_key}|{n['n']}|{n['last']}|{at.date().isoformat()}".encode()).hexdigest()[:20]


def _sync_key(conn, sid: str) -> str:
    """What the planner's copy of the student was built from, and the split preset on it."""
    from experiments.core_loop_final.planner import store as p2

    c = p2.profile_at(conn, sid, SYNC_AT).constraints
    return f"{c.get('host_sync', '')}|{c.get('semester_plan', {}).get('split_preset', '')}"


def _plan(loop, onboarding, conn, sid: str, at: datetime) -> dict:
    """The saved week plan when it was made for the same facts, answers and day; else a new one. A clock that went
    back past the saved plan serves the saved plan."""
    from experiments.core_loop_final.planner.weekly import week_start

    fp = _fingerprint(conn, sid, _sync_key(onboarding.eng.conn, sid), at)
    saved = loop.store.get_week_plan(sid, week_start(at).isoformat())
    if saved and (saved.get("event") or {}).get("fp") == fp:
        return saved
    try:
        return loop.plan_week(onboarding, sid, at, event_id=f"host:{sid}:{fp}", event={"type": "host_read", "fp": fp})
    except ValueError:
        if saved:
            return saved
        raise


def _block(b: dict) -> dict:
    from prototype.api import core_loop_runtime

    questions = b.get("source") == "kg_questions"
    reason = "BRIDGE_VERIFY" if b.get("kind") in CHECK_KINDS else REASONS.get(b.get("reason"), "COURSE_PATH")
    item = {"id": core_loop_runtime.resource_of(b["item_id"]) if questions else b["item_id"],
            "activity": "quiz_item" if questions else "reading", "minutes": b["minutes"],
            "passive": not questions, "format": None}
    out = {"micro": b["skill_id"], "reason": reason, "items": [item]}
    if b.get("course_id"):
        out["course"] = b["course_id"]
    if b.get("serves_goal") and not b.get("course_id"):
        out["goal_topic"] = True
    for k in ("kind", "mode", "study_date", "source", "serves_goal", "serves_academics", "course_ids", "item_id"):
        if b.get(k) is not None:
            out[k] = b[k]
    out["planner_reason"] = b.get("reason")
    return out


def to_week(plan_row: dict, due: list[str], stored: dict | None = None) -> dict:
    """The planner's result as the host's week dict (what micro.build_week returns) plus the planner's own fields."""
    plan = plan_row["plan"]
    blocks = [_block(b) for b in plan.get("blocks", [])]
    held = [{"micro": h["skill_id"] if isinstance(h, dict) and "skill_id" in h else h,
             "waiting_on": (h.get("waiting_on") if isinstance(h, dict) else None)} for h in plan.get("held", [])]
    deferred = [d.get("id") if isinstance(d, dict) else d for d in plan.get("deferred", [])]
    split = plan.get("split") or {}
    week = {
        "blocks": blocks,
        "minutes": plan.get("minutes", sum(b["items"][0]["minutes"] for b in blocks)),
        "budget_minutes": plan.get("budget_minutes", 0),
        "deferred": [d for d in dict.fromkeys(deferred) if d],
        "held": held,
        "unverified": [], "no_material": list(plan.get("no_material", [])), "self_study": [], "no_check_material": [],
        "reviews_due": list(due),
        "split": split,
        "scenarios": {mode: {k: s.get(k) for k in ("applied_mode", "locked", "lock_reason", "academic_minutes",
                                                      "goal_minutes", "overlap_minutes", "unallocated_minutes",
                                                      "required_shortfall_minutes", "budget_minutes")}
                      for mode, s in (plan_row.get("scenarios") or {}).items()},
        "preset": split.get("applied_preset"),
        "next_action": plan.get("next_action"),
        "week_start": plan.get("week_start"),
        "planned_version": plan_row.get("version"),
        "source": MARK,
    }
    for k in CARRIED:  # host-only: what the planner has no field for stays as the host's own week had it
        if stored and k in stored:
            week[k] = stored[k]
    return week


def week_for(w, sid: str, rolling: bool = False, stored: dict | None = None) -> dict:
    """The week the app serves, from the core loop's planner. `rolling` only changes how the calendar lays blocks
    out (views.week), not the plan. `stored` is the host's saved week, used for the fields only the host has.
    Raises on a planner failure: the caller keeps the old week (see `serve`)."""
    from prototype.api import core_loop_runtime

    at = core_loop_runtime.now_for(w, sid)
    if stored is None:
        stored = (w.store.latest_plan(sid) or (0, {}))[1].get("week", {})
    with _planner_conn() as conn, core_loop_runtime._loop() as (loop, loop_conn):
        onboarding = _onboarding(conn)
        sync_student(conn, w, sid, onboarding)
        conn.commit()
        row = _plan(loop, onboarding, loop_conn, sid, at)
        due = [s["skill_id"] for s in loop.due_reviews(sid, at)]
    return to_week(row, due, stored)


_SEEN: dict[tuple, tuple[float, dict]] = {}
_SEEN_S = 20.0  # a page reads the plan several times; the planner runs once per student, plan version and day


def forget(sid: str | None = None) -> None:
    """Drop the cached weeks (one student's after an answer, or all after a reset)."""
    for k in [k for k in _SEEN if sid is None or k[0] == sid]:
        _SEEN.pop(k, None)


def with_core_loop_week(w, sid: str, row: tuple[int, dict]) -> tuple[int, dict]:
    """World.latest: the saved plan with the core loop's week in place of the saved one."""
    import time

    v, plan = row
    if not enabled() or (plan.get("week") or {}).get("source") == MARK:
        return row
    try:
        key = (sid, v, round(float(w.clock(sid)), 3))
    except Exception:  # noqa: BLE001
        key = (sid, v, None)
    hit = _SEEN.get(key)
    if hit and time.monotonic() - hit[0] < _SEEN_S:
        return v, {**plan, "week": hit[1]}
    week = serve(w, sid, plan.get("week") or {})
    if week.get("source") == MARK:
        _SEEN[key] = (time.monotonic(), week)
    return v, {**plan, "week": week}


def serve(w, sid: str, stored: dict | None) -> dict:
    """The week for a screen: the core loop's, or the host's saved week when the flag says so or the planner failed."""
    stored = stored or {}
    if not enabled():
        return stored
    try:
        week = week_for(w, sid, stored=stored)
        if not week.get("blocks") and stored.get("blocks"):  # never a blank week on screen: the saved one, logged
            log.warning("core loop week planner returned no blocks for a student; serving the saved week")
            return stored
        return week
    except Exception:  # noqa: BLE001  (a page never breaks: the old week, and a warning)
        log.warning("core loop week planner failed for a student; serving the saved week", exc_info=True)
        return stored


def replan_after_answer(w, sid: str, attempt_id: str, skill_id: str, item_id: str, seconds: float) -> dict | None:
    """Re-plan once for a recorded answer: the answer's id is the event id, so a retry does not plan twice. Returns
    the plan row, or None when the planner is off or failed (the next week read plans for the new answer)."""
    from prototype.api import core_loop_runtime

    if not enabled():
        return None
    forget(sid)
    try:
        at = core_loop_runtime.now_for(w, sid)
        with _planner_conn() as conn, core_loop_runtime._loop() as (loop, loop_conn):
            onboarding = _onboarding(conn)
            sync_student(conn, w, sid, onboarding)
            conn.commit()
            fp = _fingerprint(loop_conn, sid, _sync_key(conn, sid), at)
            return loop.plan_week(onboarding, sid, at, event_id=attempt_id,
                                  event={"type": "session_completed", "answer_event_id": attempt_id, "fp": fp,
                                         "skill_id": skill_id, "item_id": item_id,
                                         "actual_minutes": max(1, round(seconds / 60))})
    except Exception:  # noqa: BLE001
        log.warning("core loop week: re-plan after an answer failed", exc_info=True)
        return None
