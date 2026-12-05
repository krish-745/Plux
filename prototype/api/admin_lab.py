"""Academic previews and readouts for the admin lab, on the live planning engine."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from experiments.prototype_1_3 import settings, verify
from experiments.prototype_1_3.kt_engine import GATE_N
from experiments.prototype_1_3.macro import PlanningTimeout, RulesInfeasible
from experiments.prototype_1_3.orchestrator import PlanInvalid, diff
from prototype.api import db, kg_read, lab, outside, retrieve, timemachine, views
from prototype.api.engine import World, world


router = APIRouter(prefix="/api/admin/lab", tags=["admin academic lab"])
Preset = Literal["up", "down", "hours", "course", "goal", "new"]
Trust = Literal["all", "proposed", "machine-checked", "person-checked", "calibrated"]
ESTIMATES = {
    "hours_left": {"status": "not_computed", "reason": "The engine sets session minutes, not time left to prove a skill."},
    "weeks_required": {"status": "not_computed", "reason": "Weekly plans do not predict time to goal readiness."},
    "weeks_left": {"status": "not_computed", "reason": "The stored plan horizon is in semesters, without a dated goal deadline."},
    "fit_band": {"status": "not_computed", "reason": "The live planner reports plan coverage and constraint violations."},
}


def _known(student_id: str) -> World:
    w = world()
    if student_id not in w.student_ids:
        raise HTTPException(404, f"unknown student {student_id}")
    return w


@router.get("/readiness")
def readiness(student_id: str) -> dict:
    w = _known(student_id)
    with w.lock:
        return views.readiness(w, student_id)


def _snapshot(w: World, sid: str, public_id: str) -> dict:
    version, plan = w.store.latest_plan(sid) or (None, None)
    return {"student_id": public_id, "version": version, "plan": plan,
            "weekly_hours": w.profile(sid).weekly_hours_available,
            "readiness": views.readiness(w, sid), "estimates": ESTIMATES}


@router.get("/snapshot")
def snapshot(student_id: str) -> dict:
    w = _known(student_id)
    with w.lock:
        return _snapshot(w, student_id, student_id)


def _first_week(w: World, sid: str) -> dict:
    latest = w.store.latest_plan(sid)
    if latest is None:
        return {"first_plan_ready": False, "version": None, "week": None, "violations": []}
    version, plan = latest
    violations = _plan_violations(w, sid, plan)
    return {"first_plan_ready": not violations, "version": version, "violations": violations,
            "week": views.week(w, sid) if not violations else None}


def _plan_violations(w: World, sid: str, plan: dict) -> list[str]:
    profile = w.profile(sid)
    if plan.get("goal_id") != profile.goal_id or not {"semesters", "week"} <= plan.keys():
        return ["Stored plan is incomplete or belongs to another goal."]
    # World installs programme dispatch on this module at startup.
    return verify.verify_plan(plan, profile, w.kg, w.states(sid), w.buddy.rules)


@router.get("/first-week")
def first_week(student_id: str) -> dict:
    w = _known(student_id)
    with w.lock:
        return _first_week(w, student_id)


class PresetInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    student_id: str
    topic: str | None = None
    event_id: int | None = Field(None, ge=1)
    course: str | None = None
    goal_id: str | None = None


class LeverCase(PresetInput):
    preset: Preset


class LeverSuiteInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cases: list[LeverCase] = Field(min_length=1, max_length=30)


def _preset_inputs(w: World, preset: Preset, body: PresetInput) -> None:
    supplied = body.model_fields_set - {"student_id", "preset"}
    if preset in {"up", "down"}:
        valid = (supplied == {"topic"} and body.topic in w.kg.micro
                 or supplied == {"event_id"} and body.event_id is not None)
    elif preset == "course":
        valid = supplied == {"course"} and body.course in w.kg.courses
    elif preset == "goal":
        valid = supplied == {"goal_id"} and body.goal_id in w.kg.goals
    else:
        valid = not supplied
    if not valid:
        raise HTTPException(422, f"invalid inputs for {preset} preset")


def _score(w: World, cid: str, preset: Preset, body: PresetInput, copied_event: int | None) -> dict:
    score = 100.0 if preset == "up" else 0.0
    if copied_event is not None:
        # The engine store assigns new event IDs during copying. Edit only the copy's own event.
        w._at(cid)
        return w.buddy.admin_edit_score(cid, copied_event, score)
    assert body.topic is not None
    return w.submit_block(cid, body.topic, lab._answers(w, cid, body.topic, score))


def _blocked(w: World, preset: Preset, sid: str, rule: str, before: dict | None) -> dict:
    nearest = None
    if before and before["plan"] is not None and not _plan_violations(w, sid, before["plan"]):
        nearest = f"Keep plan version {before['version']}."
    return {"status": "blocked", "preset": preset, "student_id": sid, "error": "blocked",
            "detail": {"blocked_by": rule, "rule_text": rule, "nearest": nearest},
            "source_version": before["version"] if before else None}


def _apply_preset(w: World, cid: str, preset: Preset, body: PresetInput, event_index: int | None) -> dict:
    if preset == "new":
        profile = w.profile(body.student_id).model_copy(update={
            "student_id": cid, "self_declared_skills": {}, "registered_courses": [], "locked_out_nodes": set(),
        })
        version = w.add_student(profile.model_dump(), [])
        row = w.store.plan_history(cid)[-1]
        assert row["version"] == version
        return {"triggers": [row["trigger"]], "delta": row["delta"]}
    if preset in {"up", "down"}:
        copied_event = w.store.events(cid)[event_index].event_id if event_index is not None else None
        return _score(w, cid, preset, body, copied_event)
    if preset == "hours":
        return w.apply(cid, "set_hours", {"hours_per_week": w.profile(cid).weekly_hours_available / 2})
    if preset == "course":
        return w.apply(cid, "reject_course", {"code": body.course})
    return w.apply(cid, "change_goal", {"goal_id": body.goal_id})


def _checks(w: World, cid: str, preset: Preset, body: PresetInput, base: dict | None,
            after: dict, proven: set[str]) -> dict[str, bool]:
    checks = {"verified": True}
    if preset in {"up", "down"}:
        assert base is not None
        old = base["readiness"]["proven_share"]
        new = after["readiness"]["proven_share"]
        checks["readiness_direction"] = new >= old if preset == "up" else new <= old
    elif preset == "hours":
        assert base is not None
        checks["weekly_load_not_increased"] = after["plan"]["week"]["minutes"] <= base["plan"]["week"]["minutes"]
    elif preset == "course":
        assert base is not None
        checks["course_was_planned"] = any(body.course in courses for courses in base["plan"]["semesters"].values())
        checks["course_absent"] = all(body.course not in courses for courses in after["plan"]["semesters"].values())
    elif preset == "goal":
        checks["goal_selected"] = after["plan"]["goal_id"] == body.goal_id
        checks["proof_retained"] = proven <= views.proven_set(w, cid)
    return checks


def _preview(w: World, preset: Preset, body: PresetInput) -> dict:
    _preset_inputs(w, preset, body)
    sid = body.student_id
    with w.lock:
        event_index = None
        if body.event_id is not None:
            source_events = w.store.events(sid)
            event_index = next((i for i, event in enumerate(source_events) if event.event_id == body.event_id), None)
            if event_index is None:
                raise HTTPException(422, "event is not an assessment of the selected student")
            if source_events[event_index].signal_type == "module_completion":
                raise HTTPException(422, "module completion is not a scored assessment")
        before = None if preset == "new" else _snapshot(w, sid, sid)
        if before is not None and before["plan"] is None:
            return _blocked(w, preset, sid, "This student has no current plan to change.", before)
        tag = "lab-new" if preset == "new" else "academic"
        cid = f"{sid}~{tag}"
        try:
            if preset == "new":
                w.drop(cid)
            else:
                cid = w.copy(sid, tag)
            base = None if preset == "new" else _snapshot(w, cid, sid)
            proven = views.proven_set(w, cid) if preset == "goal" else set()
            change = _apply_preset(w, cid, preset, body, event_index)
            if change.get("valid") is False or change.get("invalid"):
                return _blocked(w, preset, sid, change.get("blocked_by") or change["invalid"], before)
            after = _snapshot(w, cid, sid)
            first = _first_week(w, cid)
            if not first["first_plan_ready"]:
                return _blocked(w, preset, sid, " ".join(first["violations"]), before)
            delta = change.get("delta")
            if delta is None:
                trigger = next(iter(change.get("triggers", [])), "NO_TRIGGER")
                delta = diff(base["plan"] if base else {}, after["plan"], base["version"] if base else 0,
                             after["version"], trigger, "The engine kept the current plan.", {}, [])
            if hasattr(delta, "model_dump"):
                delta = delta.model_dump(mode="json")
            return {"status": "preview", "preset": preset, "student_id": sid, "before": base, "after": after,
                    "source_version": before["version"] if before else None,
                    "first_plan_ready": first["first_plan_ready"], "week": first["week"],
                    "diff": delta, "checks": _checks(w, cid, preset, body, base, after, proven)}
        except (PlanInvalid, RulesInfeasible) as exc:
            return _blocked(w, preset, sid, str(exc), before)
        except PlanningTimeout:
            raise HTTPException(503, "the planner ran out of time") from None
        finally:
            w.drop(cid)
            w.store.forget_cached(cid)


@router.post("/presets/{preset}", responses={409: {"description": "The engine blocked the preview"}})
def run_preset(preset: Preset, body: PresetInput):
    result = _preview(_known(body.student_id), preset, body)
    return JSONResponse(status_code=409, content=result) if result["status"] == "blocked" else result


@router.post("/lever-suite")
def lever_suite(body: LeverSuiteInput) -> dict:
    rows = []
    for case in body.cases:
        result = _preview(_known(case.student_id), case.preset, case)
        if result["status"] == "blocked":
            rows.append({"student_id": case.student_id, "preset": case.preset, "result": "blocked",
                         "detail": result["detail"]})
        else:
            rows.append({"student_id": case.student_id, "preset": case.preset,
                         "result": "pass" if all(result["checks"].values()) else "fail",
                         "checks": result["checks"]})
    return {"rows": rows}


class SimulationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    student_id: str
    days: Literal[1, 3, 7, 30]
    persona: str = "as_profile"
    seed: int = Field(0, ge=0, le=10**9)


@router.post("/simulate")
def simulate(body: SimulationInput) -> dict:
    return timemachine.create(timemachine.ScenarioIn(students=[body.student_id], days=body.days,
                                                      persona=body.persona, seed=body.seed))


@router.get("/simulate/{scenario_id}")
def simulation_result(scenario_id: str) -> dict:
    return timemachine.one(scenario_id)


def _bank(graph: str, skill: str) -> list[dict]:
    try:
        visible = retrieve.visible(graph)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    with db.cursor() as cur:
        cur.execute("SELECT 1 FROM kg_nodes WHERE id=%s AND kind='skill' AND graph=ANY(%s)", (skill, list(visible)))
        if not cur.fetchone():
            raise HTTPException(404, "skill is outside the selected graph")
        cur.execute(
            """SELECT DISTINCT q.id, q.question_text AS text, q.trust, q.needs_figure, q.format, q.bank_version
               FROM kg_skill_material m
               JOIN kg_questions q ON q.id=m.item AND q.kind='question'
               JOIN kg_nodes n ON n.id=q.id AND n.kind='question'
               WHERE m.skill=%s AND m.type='tests' AND n.graph=ANY(%s) ORDER BY q.id""",
            (skill, list(visible)),
        )
        rows = cur.fetchall()
    candidates = retrieve.questions_for(graph, skill, return_check=True, with_sources=False, limit=len(rows))
    eligible = {row["id"] for row in candidates if (key := kg_read.key_for(row["id"])) and outside.check_key(key[0])}
    return [{**row, "servable": row["id"] in eligible, "can_prove_with": row["id"] in eligible} for row in rows]


@router.get("/bank")
def bank(graph: str, skill: str, trust: Trust = "all", figures_only: bool = False) -> dict:
    rows = _bank(graph, skill)
    return {"graph": graph, "skill": skill,
            "items": [row for row in rows if (trust == "all" or row["trust"] == trust)
                      and (not figures_only or row["needs_figure"])]}


@router.get("/bank/coverage")
def bank_coverage(graph: str, skill: str) -> dict:
    rows = _bank(graph, skill)
    servable = sum(row["servable"] for row in rows)
    return {"graph": graph, "skill": skill, "total": len(rows), "servable": servable,
            "r3": servable >= 3, "proves_skill_alone": False}  # R-027 is a bank coverage bar.


@router.get("/proof-rule")
def proof_rule(student_id: str | None = None, topic: str | None = None) -> dict:
    w = _known(student_id) if student_id is not None else world()
    if w.preset not in {"confident", "d017"}:
        raise HTTPException(503, "proof rule metadata is unavailable for the running preset")
    if topic is not None and student_id is None:
        raise HTTPException(422, "topic needs a student_id")
    rows = []
    if student_id is not None:
        with w.lock:
            profile, states, now = w.profile(student_id), w.states(student_id), w.clock(student_id)
            if topic is not None and topic not in states:
                raise HTTPException(404, f"unknown topic {topic}")
            for name, state in states.items():
                if (topic is not None and name == topic) or (topic is None and state.assessments_taken > 0):
                    claimed = name in profile.self_declared_skills
                    rows.append({"topic": name, "state": views.proof_state(state, state.assessments_taken > 0,
                                                                            claimed, now),
                                 "progress": views.progress(state)})
    if w.preset == "confident":
        passes = settings.CONF_DISTINCT_PASSES
        return {
            "preset": w.preset,
            "rule_text": f"Proven requires right answers on {passes} different questions, no miss on the latest "
                         f"answer, and a confidence lower bound of at least {settings.CONF_BAR:.0%}.",
            "params": {"CONF_Z": settings.CONF_Z, "CONF_BAR": settings.CONF_BAR,
                       "CONF_PRIOR_VAR": settings.CONF_PRIOR_VAR, "CONF_DRIFT_PER_DAY": settings.CONF_DRIFT_PER_DAY,
                       "distinct_passes_needed": passes, "latest_not_miss": True},
            "topics": rows,
        }
    gates = {"checks_needed": GATE_N, "distinct_passes_needed": 2,
             "latest_not_miss": True, "ability_needed": settings.ELO_PROVEN}
    return {
        "preset": w.preset,
        "rule_text": f"Proven requires {GATE_N} checks, right answers on two different questions, no miss on "
                     f"the latest answer, and an ability estimate of at least {settings.ELO_PROVEN:.0%}.",
        "params": gates, "rule": "D017", "gates": gates,
        "shadow": {"fast_k": "not in this build"}, "topics": rows,
    }


# ---------------------------------------------------------------- read-only catalogue, bank and eval-bar views

_EVAL_OUT = Path(__file__).resolve().parents[2] / "evals" / "out"


@router.get("/catalogue/summary")
def catalogue_summary() -> dict:
    """Counts for the admin Catalogue tab: courses, and questions by trust and by needs_figure. Read only."""
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM kg_courses")
        courses = cur.fetchone()["n"]
        cur.execute("SELECT trust, count(*) AS n, count(*) FILTER (WHERE needs_figure) AS figures "
                    "FROM kg_questions WHERE kind='question' GROUP BY trust ORDER BY trust")
        rows = cur.fetchall()
    by_trust = {r["trust"]: r["n"] for r in rows}
    return {"courses": courses, "questions": sum(by_trust.values()), "by_trust": by_trust,
            "needs_figure": sum(r["figures"] for r in rows)}


@router.get("/catalogue/courses")
def catalogue_courses(q: str = "", limit: int = 50, offset: int = 0) -> dict:
    """A page of the course catalogue, by code. Read only."""
    like = f"%{q.strip()}%"
    limit, offset = max(1, min(int(limit), 200)), max(0, int(offset))
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM kg_courses WHERE course_code ILIKE %s OR name ILIKE %s", (like, like))
        total = cur.fetchone()["n"]
        cur.execute("SELECT course_code AS code, name, credits, semester, course_type, programmes, has_lab "
                    "FROM kg_courses WHERE course_code ILIKE %s OR name ILIKE %s ORDER BY course_code LIMIT %s OFFSET %s",
                    (like, like, limit, offset))
        rows = [{**dict(r), "credits": float(r["credits"]) if r["credits"] is not None else None} for r in cur.fetchall()]
    return {"total": total, "limit": limit, "offset": offset, "rows": rows}


@router.get("/catalogue/questions")
def catalogue_questions(trust: Trust = "all", figures_only: bool = False,
                        limit: int = 50, offset: int = 0) -> dict:
    """A page of the question bank with trust and needs_figure. Read only."""
    limit, offset = max(1, min(int(limit), 200)), max(0, int(offset))
    where = "q.kind='question' AND (%s='all' OR q.trust=%s) AND (NOT %s OR q.needs_figure)"
    args = (trust, trust, figures_only)
    with db.cursor() as cur:
        cur.execute(f"SELECT count(*) AS n FROM kg_questions q WHERE {where}", args)
        total = cur.fetchone()["n"]
        cur.execute(f"SELECT q.id, left(q.question_text, 160) AS text, q.format, q.trust, q.needs_figure "
                    f"FROM kg_questions q WHERE {where} ORDER BY q.id LIMIT %s OFFSET %s", (*args, limit, offset))
        rows = [dict(r) for r in cur.fetchall()]
    return {"total": total, "limit": limit, "offset": offset, "rows": rows}


def _read_eval(name: str) -> dict | None:
    try:
        return json.loads((_EVAL_OUT / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


@router.get("/eval-bars")
def eval_bars() -> dict:
    """The eval lab's bars from the repo's recorded runs in evals/out/*.json. Read only; a missing file is skipped."""
    bars: list[dict] = []
    meta = _read_eval("metamorphic.json")
    if meta:
        for key, lever in (meta.get("levers") or {}).items():
            applicable = lever.get("applicable") or 0
            if not applicable:
                bars.append({"id": f"lever:{key}", "title": f"Lever relation: {key.replace('_', ' ')}", "source": "metamorphic.json",
                             "now": None, "bar": 1.0, "unit": "share", "status": lever.get("status") or "NOT_IMPLEMENTED",
                             "detail": f"{lever.get('not_implemented', 0)} not implemented"})
                continue
            rate = lever.get("pass_rate")
            bars.append({"id": f"lever:{key}", "title": f"Lever relation: {key.replace('_', ' ')}", "source": "metamorphic.json",
                         "now": rate, "bar": 1.0, "unit": "share", "status": lever.get("status") or ("PASS" if rate == 1 else "FAIL"),
                         "detail": f"{lever.get('passed', 0)} of {applicable} students"})
    side = _read_eval("side_questions.json")
    if side:
        for gate, ok in (side.get("gates") or {}).items():
            bars.append({"id": f"side:{gate}", "title": f"Side questions: {gate.replace('_', ' ')}", "source": "side_questions.json",
                         "now": None, "bar": None, "unit": "gate", "status": "PASS" if ok else "FAIL", "detail": ""})
    cov = _read_eval("source_coverage.json")
    if cov:
        for graph, kinds in cov.items():
            q = (kinds or {}).get("questions") if isinstance(kinds, dict) else None
            if isinstance(q, dict) and q.get("share") is not None:
                bars.append({"id": f"source:{graph}", "title": f"Questions with a recorded source: {graph}", "source": "source_coverage.json",
                             "now": q["share"], "bar": 1.0, "unit": "share", "status": "PASS" if q["share"] >= 1 else "FAIL",
                             "detail": f"{q.get('recorded', 0)} of {q.get('total', 0)}"})
    return {"bars": bars, "generated_at": (meta or {}).get("generated_at")}
