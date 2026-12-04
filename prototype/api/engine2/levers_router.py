"""Adobe lever previews for the admin lab, using the live engine's planning rules.

POST /api/engine2/{sid}/levers/{kind}   {value, ...}  -> the change card and the plan diff, or 409 + blocked shape
GET  /api/engine2/{sid}/plan-or-blocked               -> the student's current plan, or "no plan yet" with a first step

Levers solve against the current snapshot. Only a skill-score edit needs a throwaway copy to replay evidence.
No model is involved. A lever that needs unpublished data or hits the solver budget answers 503.
"""

from __future__ import annotations

from math import isfinite
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from experiments.prototype_1_3 import macro
from experiments.prototype_1_3.orchestrator import PlanInvalid
from experiments.prototype_1_3.outcomes import blocked_answer, planning_answer
from prototype.api import admin
from prototype.api.engine import World, world

router = APIRouter(prefix="/api/engine2", tags=["engine2"])

KINDS = ("study_time", "credits", "minor", "offering", "skill_score", "goal")
CREDITS_NOT_WIRED = "the rule table's minimum remaining credits and elective slots are not published (T033)"
MINOR_NOT_WIRED = "the 'minor_cgpa' rule for minor eligibility is not published (T033)"
STRONG_EVIDENCE = 3  # answers recorded when the source says "stronger evidence" (case 6); one answer otherwise


class LeverBody(BaseModel):
    """`value` is the main number or list: study_time the scale (0.5 is half), offering the new semester,
    skill_score the score (0 to 1), goal the goal id (or a list holding it). credits and minor return 503."""
    value: float | int | str | list[str] | None = None
    elective_slots: int | None = None  # credits
    course: str | None = None  # offering
    from_term: int | None = None  # offering: kept for the shape shared with app/planner; the engine reads the course
    skill: str | None = None  # skill_score: a micro-topic id
    source: str = "admin edit"  # skill_score: say "stronger evidence" for case 6
    goal: str | None = None  # accepted and ignored: a prototype student always has a goal


def refusal_response(body: dict) -> JSONResponse:
    rule = body["detail"]["blocked_by"]
    return JSONResponse(status_code=503 if rule in ("solver_unknown", "missing_source") else 409, content=body)


def planning_blocked(error: macro.RulesInfeasible | macro.PlanningTimeout) -> JSONResponse:
    return refusal_response(planning_answer(error))


def _known(sid: str) -> World:
    w = world()
    if "~" in sid or sid not in w.student_ids:
        raise HTTPException(404, f"unknown student {sid}")
    return w


def _need(kind: str, **fields: Any) -> None:
    missing = [k for k, v in fields.items() if v is None]
    if missing:
        raise HTTPException(422, f"{kind} needs {', '.join(missing)}")


def study_hours(w: World, sid: str, body: LeverBody) -> tuple[float, float, float]:
    _need("study_time", value=body.value)
    try:
        scale = float(body.value)
    except (TypeError, ValueError):
        scale = float("nan")
    before = w.profile(sid).weekly_hours_available
    return scale, before, round(before * scale, 2)


def goal_id(w: World, body: LeverBody) -> str:
    _need("goal", value=body.value)
    if body.value == []:
        raise HTTPException(422, "goal needs a goal id")
    gid = body.value[0] if isinstance(body.value, list) else str(body.value)
    if gid not in w.buddy.kg.goals:
        raise HTTPException(422, f"unknown goal {gid}")
    return gid


def placement(w: World, body: LeverBody) -> tuple[str, int]:
    _need("offering", course=body.course, value=body.value)
    try:
        term = float(body.value)
        if not term.is_integer():
            raise ValueError
    except (TypeError, ValueError):
        raise HTTPException(422, "offering needs a whole semester number") from None
    if body.course not in w.buddy.kg.courses:
        raise HTTPException(422, f"unknown course {body.course}")
    return body.course, int(term)


def assessment(w: World, body: LeverBody) -> tuple[str, float, int]:
    _need("skill_score", skill=body.skill, value=body.value)
    if body.skill not in w.buddy.kg.micro:
        raise HTTPException(422, f"unknown skill {body.skill}")
    try:
        score = float(body.value)
    except (TypeError, ValueError):
        score = float("nan")
    if not 0 <= score <= 1:
        raise HTTPException(422, "skill_score needs a score between 0 and 1")
    return body.skill, score, STRONG_EVIDENCE if "stronger" in body.source else 1


def exam_date(body: LeverBody) -> float | None:
    if "value" not in body.model_fields_set:
        raise HTTPException(422, "exam_date needs a day or null to clear it")
    if body.value is None:
        return None
    try:
        day = float(body.value)
        if isfinite(day) and day >= 0:
            return day
    except (TypeError, ValueError):
        pass
    raise HTTPException(422, "exam_date needs a nonnegative day or null to clear it")


# --- reading a plan -------------------------------------------------------------------------------------------


def _courses(plan: dict) -> dict[str, int]:
    return {c: int(s) for s, cs in plan.get("semesters", {}).items() for c in cs}


def _week(plan: dict) -> dict[str, int]:
    return {b["micro"]: round(sum(i["minutes"] for i in b["items"])) for b in plan.get("week", {}).get("blocks", [])}


def diff_plans(old: dict, new: dict) -> dict[str, Any]:
    a, b = _courses(old), _courses(new)
    wa, wb = _week(old), _week(new)
    return {
        "added": sorted(set(b) - set(a)),
        "dropped": sorted(set(a) - set(b)),
        "moved": [{"course": c, "from": a[c], "to": b[c]} for c in sorted(set(a) & set(b)) if a[c] != b[c]],
        "week": {
            "added": sorted(set(wb) - set(wa)),
            "dropped": sorted(set(wa) - set(wb)),
            "minutes": {t: [wa[t], wb[t]] for t in sorted(set(wa) & set(wb)) if wa[t] != wb[t]},
            "total": [sum(wa.values()), sum(wb.values())],
        },
    }


def diff_text(d: dict[str, Any]) -> str:
    parts = []
    if d["added"]:
        parts.append("added " + ", ".join(d["added"]))
    if d["dropped"]:
        parts.append("dropped " + ", ".join(d["dropped"]))
    if d["moved"]:
        parts.append("moved " + ", ".join(f"{m['course']} semester {m['from']} to {m['to']}" for m in d["moved"]))
    wk = d["week"]
    if wk["total"][0] != wk["total"][1]:
        parts.append(f"week {wk['total'][0]} to {wk['total'][1]} minutes")
    if wk["minutes"]:
        parts.append("more or less time on " + ", ".join(wk["minutes"]))
    if wk["added"] or wk["dropped"]:
        parts.append("topics " + "; ".join(x for x in (
            "in: " + ", ".join(wk["added"]) if wk["added"] else "", "out: " + ", ".join(wk["dropped"])
            if wk["dropped"] else "") if x))
    return "; ".join(parts) if parts else "nothing else changed"


# --- lever previews ----------------------------------------------------------------------------------------------


def _preview(w: World, sid: str, kind: str, b: LeverBody) -> tuple[str, dict]:
    if kind == "study_time":
        scale, before, after = study_hours(w, sid, b)
        return f"study time x{scale:g} ({before:g} to {after:g} hours a week)", w.preview_hours(w.profile(sid), after)
    if kind == "goal":
        gid = goal_id(w, b)
        old = w.profile(sid).goal_id
        return f"goal changed from {old} to {gid}", w.buddy.preview_goal(sid, gid)
    if kind == "offering":
        course, sem = placement(w, b)
        return f"{course} placed in semester {sem}", w.buddy.preview_placement(sid, [macro.Request(course, sem)])
    skill, score, n = assessment(w, b)
    cid = admin._copy(w, sid, "lv")
    try:
        w._at(cid)
        with w.store.write_batch():
            w.buddy.record_assessment(cid, skill, score, n)
        words = f"score {score:g} for skill {skill}" + (f", {n} answers" if n > 1 else "")
        return words, {"plan": w.latest(cid)[1]}
    finally:
        admin._drop(w, cid)


@router.post("/{sid}/levers/{kind}")
def pull_lever(sid: str, kind: str, body: LeverBody) -> Any:
    if kind not in KINDS:
        raise HTTPException(404, f"unknown lever {kind}; one of {', '.join(KINDS)}")
    w = _known(sid)
    if kind in ("credits", "minor"):
        reason = CREDITS_NOT_WIRED if kind == "credits" else MINOR_NOT_WIRED
        return refusal_response(blocked_answer("missing_source", reason, None))
    with w.lock:
        before_v, before = w.latest(sid)
        w._at(sid)
        try:
            words, outcome = _preview(w, sid, kind, body)
        except (macro.RulesInfeasible, macro.PlanningTimeout) as error:
            return planning_blocked(error)
        except PlanInvalid:
            return refusal_response(blocked_answer("plan_invalid", "The proposed plan failed verification."))
        if "error" in outcome:
            return refusal_response(outcome)
        after = outcome["plan"]
        changes = diff_plans(before, after)
        return {"ok": True, "kind": kind, "card": f"Edit: {words}. Plan: {diff_text(changes)}.",
                "changes": changes, "version_from": before_v, "plan": after, "week": after.get("week", {})}


@router.get("/{sid}/plan-or-blocked")
def plan_or_blocked(sid: str) -> Any:
    w = _known(sid)
    latest = w.store.latest_plan(sid)
    if latest is None:
        return {"status": "no_plan_yet", "say": "You have no plan yet.",
                "first_step": {"action": "choose_goal",
                              "say": "Pick the goal you are aiming at; the plan starts there."}}
    version, plan = latest
    return {"status": "plan", "version": version, "plan": plan,
            "not_placed": plan.get("programme", {}).get("not_placed", {})}
