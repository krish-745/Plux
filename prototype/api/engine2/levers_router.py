"""The levers as endpoints (T056), on the prototype's own engine (experiments/prototype_1_3), not on app/planner.

POST /api/engine2/{sid}/levers/{kind}   {value, ...}  -> the change card and the plan diff, or 409 + blocked shape
GET  /api/engine2/{sid}/plan-or-blocked               -> the student's current plan, or "no plan yet" with a first step

Every lever is tried on a throwaway copy of the student (the same copy the admin twins use), so the real student's
plan and clock never move. The same snapshot and the same edit give the same answer (the engine is deterministic).
No model is involved. The blocked body is 04h section 2: {"error": "blocked", "detail": {blocked_by, rule_text,
nearest}}. A lever that needs data the prototype does not hold yet answers 503 with the same blocked shape.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from experiments.prototype_1_3 import macro
from experiments.prototype_1_3.orchestrator import PlanInvalid
from prototype.api import admin
from prototype.api.engine import World, world

router = APIRouter(prefix="/api/engine2", tags=["engine2"])

KINDS = ("study_time", "credits", "offering", "skill_score", "goal")
CREDITS_NOT_WIRED = ("the credits lever needs the minimum remaining credits and elective slots from the rule table "
                     "(T033), which the prototype does not hold yet")
STRONG_EVIDENCE = 3  # answers recorded when the source says "stronger evidence" (case 6); one answer otherwise


class LeverBody(BaseModel):
    """`value` is the main number or list: study_time the scale (0.5 is half), offering the new semester,
    skill_score the score (0 to 1), goal the goal id (or a list holding it). credits is not wired (503)."""
    value: float | int | str | list[str] | None = None
    elective_slots: int | None = None  # credits
    course: str | None = None  # offering
    from_term: int | None = None  # offering: kept for the shape shared with app/planner; the engine reads the course
    skill: str | None = None  # skill_score: a micro-topic id
    source: str = "admin edit"  # skill_score: say "stronger evidence" for case 6
    goal: str | None = None  # accepted and ignored: a prototype student always has a goal


def blocked_answer(blocked_by: str, rule_text: str, nearest: str | None) -> dict[str, Any]:
    return {"error": "blocked", "detail": {"blocked_by": blocked_by, "rule_text": rule_text, "nearest": nearest}}


def _blocked(body: dict[str, Any]) -> JSONResponse:
    return JSONResponse(status_code=409, content=body)


def planning_blocked(error: macro.RulesInfeasible | macro.PlanningTimeout) -> JSONResponse:
    if isinstance(error, macro.PlanningTimeout):
        body = blocked_answer("planning_timeout", "The planner ran out of time. Try again.", None)
        return JSONResponse(status_code=503, content=body)
    return _blocked(blocked_answer(
        ", ".join(error.rules) or "academic_rules", "The academic rules conflict for this request.", None,
    ))


def _known(sid: str) -> World:
    w = world()
    if "~" in sid or sid not in w.student_ids:
        raise HTTPException(404, f"unknown student {sid}")
    return w


def _need(kind: str, **fields: Any) -> None:
    missing = [k for k, v in fields.items() if v is None]
    if missing:
        raise HTTPException(422, f"{kind} needs {', '.join(missing)}")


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


# --- the edits, each on a copy ------------------------------------------------------------------------------------


def _apply(w: World, cid: str, kind: str, b: LeverBody) -> str:
    """Make the edit on the copy and return the words for it. Raises PlanInvalid or HTTPException."""
    if kind == "study_time":
        _need(kind, value=b.value)
        scale = float(b.value)
        if scale <= 0:
            raise HTTPException(422, "study_time needs a scale above zero")
        before = w.profile(cid).weekly_hours_available
        after = round(before * scale, 2)
        w.admin_set_profile(cid, {"weekly_hours_available": after})
        return f"study time x{scale:g} ({before:g} to {after:g} hours a week)"
    if kind == "goal":
        _need(kind, value=b.value)
        gid = b.value[0] if isinstance(b.value, list) else str(b.value)
        if gid not in w.buddy.kg.goals:
            raise HTTPException(422, f"unknown goal {gid}")
        old = w.profile(cid).goal_id
        w.command(cid, "change_goal", gid)
        return f"goal changed from {old} to {gid}"
    if kind == "skill_score":
        _need(kind, skill=b.skill, value=b.value)
        if b.skill not in w.buddy.kg.micro:
            raise HTTPException(422, f"unknown skill {b.skill}")
        score = float(b.value)
        if not 0 <= score <= 1:
            raise HTTPException(422, "skill_score needs a score between 0 and 1")
        n = STRONG_EVIDENCE if "stronger" in b.source else 1
        with w.lock:
            now = w._at(cid)
            item = {"id": f"lever-{b.skill}", "activity": "quiz_item", "minutes": 5}
            events = [w._event(cid, b.skill, item, score * 100.0, 1, 5.0, now + 0.01 * (k + 1)) for k in range(n)]
            w.set_clock(cid, now + 0.01 * (n + 1))
            w.buddy.process_events(events)
        return f"score {score:g} for skill {b.skill}" + (f", {n} answers" if n > 1 else "")
    if kind == "offering":
        sem = int(b.value)
        with w.lock:
            w._at(cid)
            out = w.buddy.request_placement(cid, [macro.Request(b.course, sem)])
        placed = _courses(w.latest(cid)[1]).get(b.course)
        if placed != sem:
            mus = list(getattr(out.get("delta"), "mus_conflicts", None) or [])
            raise _Unplaceable(b.course, sem, placed, mus)
        return f"{b.course} placed in semester {sem}"
    raise HTTPException(404, f"unknown lever {kind}; one of {', '.join(KINDS)}")


class _Unplaceable(Exception):
    def __init__(self, course: str, sem: int, now: int | None, mus: list[str]) -> None:
        self.course, self.sem, self.now, self.mus = course, sem, now, mus


@router.post("/{sid}/levers/{kind}")
def pull_lever(sid: str, kind: str, body: LeverBody) -> Any:
    if kind not in KINDS:
        raise HTTPException(404, f"unknown lever {kind}; one of {', '.join(KINDS)}")
    w = _known(sid)
    if kind == "credits":
        return JSONResponse(status_code=503, content=blocked_answer("missing_source", CREDITS_NOT_WIRED, None))
    with w.lock:
        before_v, before = w.latest(sid)
        if kind == "offering":
            _need(kind, course=body.course, value=body.value)
            sem = int(body.value)
            course = w.buddy.kg.courses.get(body.course)
            if course is None:
                raise HTTPException(422, f"unknown course {body.course}")
            profile = w.profile(sid)
            if (reason := macro.cgpa_exclusion(profile, course)) is not None:
                result = blocked_answer(reason, f"{course.code} cannot be placed in semester {sem}: {reason}", None)
                if not profile.cgpa_known:
                    result["detail"]["ask"] = macro.cgpa_question([{"course": course.code, "min_cgpa": course.min_cgpa}])
                return _blocked(result)
        cid = admin._copy(w, sid, "lv")
        try:
            base = w.latest(cid)[1]
            try:
                words = _apply(w, cid, kind, body)
            except (macro.RulesInfeasible, macro.PlanningTimeout) as error:
                return planning_blocked(error)
            except PlanInvalid as e:
                return _blocked(blocked_answer("plan_invalid", str(e)[:300], None))
            except _Unplaceable as e:
                why = ", ".join(e.mus) or f"USER_PLACE_{e.course}_S{e.sem}"
                near = f"{e.course} stays in semester {e.now}" if e.now is not None else None
                return _blocked(blocked_answer(why, f"{e.course} cannot be placed in semester {e.sem}", near))
            after_v, after = w.latest(cid)
            changes = diff_plans(base, after)
            return {"ok": True, "kind": kind, "card": f"Edit: {words}. Plan: {diff_text(changes)}.",
                    "changes": changes, "version_from": before_v, "plan": after, "week": after.get("week", {})}
        finally:
            admin._drop(w, cid)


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
