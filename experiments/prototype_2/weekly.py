"""Build a budgeted study week from the verified term and Prototype 2's skill state."""

from __future__ import annotations

from collections import defaultdict, deque
from datetime import date, datetime, time, timedelta
from math import isfinite
from typing import Literal

from pydantic import AliasChoices, BaseModel, Field, model_validator

from experiments.prototype_2 import store
from experiments.prototype_2.engine import utc
from experiments.prototype_2.evidence import AnswerEvent
from experiments.prototype_2.mastery import DUE, PROVEN

ACADEMIC_SHARE = 0.60
QUESTION_MINUTES = 5
NOTE_MINUTES = 10


class WorkItem(BaseModel):
    """A real commitment supplied by the caller or in the student's weekly_plan constraints."""

    id: str = Field(min_length=1)
    kind: Literal["mandatory", "exam", "optional"]
    minutes: int = Field(gt=0, strict=True)
    due_on: date | None = Field(default=None, validation_alias=AliasChoices("due_on", "exam_date"))

    @model_validator(mode="after")
    def exam_has_a_date(self):
        if self.kind == "exam" and self.due_on is None:
            raise ValueError("exam preparation needs an actual exam date")
        return self

    def block(self, minutes: int, part: int) -> dict:
        return {
            "item_id": self.id, "kind": self.kind, "minutes": minutes, "part": part,
            "source": "weekly_commitment", "reason": self.kind, "expected_evidence": None,
            "due_on": self.due_on.isoformat() if self.due_on else None,
        }


class WeekOptions(BaseModel):
    items: list[WorkItem] = Field(default_factory=list)
    rejected_items: set[str] = Field(default_factory=set)

    @model_validator(mode="after")
    def unique_items(self):
        if len({item.id for item in self.items}) != len(self.items):
            raise ValueError("weekly commitment IDs must be unique")
        return self


def week_start(at: datetime) -> date:
    utc(at)  # validate the clock while retaining the caller's calendar timezone
    return at.date() - timedelta(days=at.weekday())


def _minutes(value: float | None, scale: int = 1) -> int:
    if value is None:
        return 0
    if not isfinite(value) or value < 0:
        raise ValueError("study hours and session minutes must be finite and nonnegative")
    return int(value * scale)


def _workload(options: WeekOptions, start: date, remaining: int, session: int):
    required, optional = [], []
    for item in options.items:
        if item.due_on and item.due_on >= start + timedelta(days=7):
            continue
        (optional if item.kind == "optional" else required).append(item)
    required.sort(key=lambda item: (item.due_on or date.max, item.id))
    scheduled, deferred = [], []
    required_minutes = sum(item.minutes for item in required)
    for item in required:
        minutes = min(item.minutes, remaining) if session else 0
        remaining -= minutes
        for offset in range(0, minutes, session or 1):
            scheduled.append(item.block(min(session, minutes - offset), offset // session + 1))
    scheduled_required = sum(block["minutes"] for block in scheduled)
    for item in optional:
        if item.id in options.rejected_items or not session or item.minutes > remaining:
            deferred.append({"id": item.id, "minutes": item.minutes})
            continue
        remaining -= item.minutes
        for offset in range(0, item.minutes, session):
            scheduled.append(item.block(min(session, item.minutes - offset), offset // session + 1))
    return scheduled, deferred, required_minutes, scheduled_required


def _targets(kg, courses, goal_weights, proven):
    """Carry the priority and course of a blocked target back to its foundations."""
    course_for = {}
    weights = dict(goal_weights)
    pending = deque((skill, None, weight) for skill, weight in goal_weights.items())
    for course in courses:
        pending.extend((skill, course, 0.0) for skill in kg.course_skills(course))
    seen = set()
    while pending:
        skill, course, weight = pending.popleft()
        key = skill, course, weight
        if key in seen:
            continue
        seen.add(key)
        if course:
            course_for.setdefault(skill, course)
        weights[skill] = max(weights.get(skill, 0.0), weight)
        if skill not in proven:
            pending.extend((parent, course, weight) for parent in kg.prereqs(skill))
    return weights, course_for


def _study_blocks(onboarding, student, at, courses, goal_weights, session, rejected):
    engine = onboarding.eng
    kg = engine.kg
    views = {view.skill_id: view for view in engine.read_all(student, at)}
    proven = {skill for skill, view in views.items() if view.status in (PROVEN, DUE)}
    weights, course_for = _targets(kg, courses, goal_weights, proven)
    due = {skill for skill, view in views.items() if view.status == DUE}
    missing = sorted(weights.keys() - views.keys())
    views.update((view.skill_id, view) for view in engine.read_many(student, missing, at))
    waiting = {
        skill: [parent for parent in kg.prereqs(skill) if views[parent].status not in (PROVEN, DUE)]
        for skill in weights if views[skill].status not in (PROVEN, DUE)
    }
    held = {skill: parents for skill, parents in sorted(waiting.items()) if parents}
    foundations = {parent for parents in held.values() for parent in parents}
    ready = [skill for skill in waiting if skill not in held]
    ordered = sorted(due, key=lambda skill: (views[skill].due_at or at, skill))
    ordered += sorted(ready, key=lambda skill: (skill not in foundations, -weights[skill], skill))
    questions, notes = kg.study_material(tuple(sorted(ordered)))
    seen = store.asked_questions(engine.conn, student)
    chosen_ids = set(rejected)
    blocks, no_material = [], []
    for skill in ordered:
        view = views[skill]
        review = skill in due
        candidates = [item for item in questions.get(skill, ()) if item[0] not in chosen_ids]
        fresh = [item for item in candidates if item[0] not in seen]
        weak = len(view.missed_items) >= 2 or (view.n_answers and view.state.last_was_miss)
        note = next((item for item in notes.get(skill, ()) if item not in chosen_ids), None)
        question = fresh or (candidates if review else [])
        if question:
            item, _ = onboarding.diag._best_question(student, view.theta, question)
            source, minutes = "kg_questions", QUESTION_MINUTES
            if review:
                kind = "review"
            elif weak:
                kind = "repair"
            elif skill in foundations or view.cautious >= engine.cfg.known_cautious:
                kind = "check"
            else:
                kind = "practice"
        elif not review and note:
            item, source, minutes, kind = note, "kg_notes", NOTE_MINUTES, "lesson"
        else:
            no_material.append(skill)
            continue
        chosen_ids.add(item)
        course = course_for.get(skill)
        block = {
            "item_id": item, "skill_id": skill, "kind": kind, "minutes": minutes,
            "source": source, "course_id": course,
            "reason": "review_due" if review else "weak_skill" if weak else "prerequisite"
            if skill in foundations else "current_course" if course else "goal_gap",
            "expected_evidence": "graded_answer" if source == "kg_questions" else None,
        }
        if kind == "repair" and note and session >= QUESTION_MINUTES + NOTE_MINUTES:
            block["supporting_note_id"] = note
            block["minutes"] += NOTE_MINUTES
        blocks.append(block)
    return blocks, held, no_material


def _schedule_study(candidates, remaining, session):
    reviews, goal, courses = [], [], defaultdict(deque)
    for block in candidates:
        if block["kind"] == "review":
            reviews.append(block)
        elif block["course_id"]:
            courses[block["course_id"]].append(block)
        else:
            goal.append(block)
    academic = []
    while any(courses.values()):
        academic.extend(queue.popleft() for queue in courses.values() if queue)
    selected, deferred = [], []

    def fit(blocks, cap):
        nonlocal remaining
        used, left = 0, []
        for block in blocks:
            minutes = block["minutes"]
            limit = min(session, remaining, cap - used)
            if minutes > limit and "supporting_note_id" in block and QUESTION_MINUTES <= limit:
                block = {key: value for key, value in block.items() if key != "supporting_note_id"}
                block["minutes"] = minutes = QUESTION_MINUTES
            if minutes > limit:
                left.append(block)
                continue
            selected.append(block)
            remaining -= minutes
            used += minutes
        return left

    deferred.extend(fit(reviews, remaining))
    academic = fit(academic, int(remaining * ACADEMIC_SHARE))
    deferred.extend(fit(goal, remaining))
    deferred.extend(fit(academic, remaining))
    return selected, deferred


def _build(onboarding, student: str, at: datetime, courses: list[str] | None = None) -> dict:
    engine = onboarding.eng
    start = week_start(at)
    facts = store.facts_at(engine.conn, student, utc(at))
    profile = facts.profile
    options = WeekOptions.model_validate(profile.constraints.get("weekly_plan", {}))
    budget = _minutes(profile.hours_per_week, 60)
    session = _minutes(profile.session_minutes) if profile.session_minutes is not None else 25
    since = datetime.combine(start, time.min, at.tzinfo)
    spent = store.week_answer_minutes(engine.conn, student, since, at)
    remaining = max(0, budget - spent)
    if courses is None:
        term_plan = onboarding.semester_plan(student, at)
        courses = term_plan["semesters"].get(profile.semester, [])
    goal_weights = engine.kg.goal_needs(facts.goals[0].goal_id) if facts.goals else {}
    workload, optional, required, scheduled_required = _workload(options, start, remaining, session)
    candidates, held, no_material = _study_blocks(
        onboarding, student, utc(at), courses, goal_weights, session, options.rejected_items,
    )
    study, deferred = _schedule_study(candidates, remaining - sum(b["minutes"] for b in workload), session)
    required_blocks = [block for block in workload if block["kind"] != "optional"]
    optional_blocks = [block for block in workload if block["kind"] == "optional"]
    reviews = [block for block in study if block["kind"] == "review"]
    blocks = required_blocks + reviews + optional_blocks + [block for block in study if block["kind"] != "review"]
    minutes = sum(block["minutes"] for block in blocks)
    if minutes > remaining or any(block["minutes"] > session for block in blocks):
        raise RuntimeError("weekly plan exceeds the study budget or session limit")
    if any(block.get("skill_id") in held for block in study if block["kind"] != "review"):
        raise RuntimeError("weekly plan includes work with an unmet prerequisite")
    return {
        "week_start": start.isoformat(), "semester": profile.semester, "course_ids": courses, "budget_minutes": budget,
        "spent_minutes": spent, "minutes": minutes, "blocks": blocks,
        "next_action": blocks[0] if blocks else None, "held": held, "no_material": no_material,
        "unmapped_courses": [course for course in courses if not engine.kg.course_skills(course)],
        "deferred": deferred, "deferred_optional": optional, "required_minutes": required,
        "required_minutes_scheduled": scheduled_required,
        "required_shortfall_minutes": required - scheduled_required,
    }


def _save(onboarding, student, at, reason, event_id=None):
    conn = onboarding.eng.conn
    start = week_start(at)
    previous = store.latest_week(conn, student, start)
    if previous and utc(at) < previous["planned_at"]:
        raise ValueError("cannot replace a newer weekly plan")
    courses = previous["plan"]["course_ids"] if event_id and previous else None
    plan = _build(onboarding, student, at, courses)
    if previous and previous["plan"] == plan:
        return previous
    old = previous["plan"]["blocks"] if previous else []
    if previous and previous["plan"]["budget_minutes"] != plan["budget_minutes"] and event_id is None:
        reason = "study_time_changed"
    change = {
        "reason": reason, "event_id": event_id,
        "added": [block for block in plan["blocks"] if block not in old],
        "removed": [block for block in old if block not in plan["blocks"]],
    }
    version = previous["version"] + 1 if previous else 1
    recorded_at = utc(at)
    store.save_week(conn, student, start, version, recorded_at, plan, change)
    return {"version": version, "planned_at": recorded_at, "plan": plan, "change": change}


def plan_week(onboarding, student: str, at: datetime) -> dict:
    conn = onboarding.eng.conn
    with conn.transaction():
        store.lock_week_student(conn, student)
        return _save(onboarding, student, at, "weekly_plan_requested")


def answer_week(onboarding, answer: AnswerEvent) -> dict:
    """Apply one already-graded practice answer and save its resulting week atomically."""
    if answer.context != "practice":
        raise ValueError("weekly plan answers must use the practice context")
    _minutes(answer.time_spent_s)
    conn = onboarding.eng.conn
    student, at = answer.student_id, answer.at
    start = week_start(at)
    with conn.transaction():
        store.lock_week_student(conn, student)
        previous = store.latest_week(conn, student, start)
        if not previous:
            raise ValueError("build the weekly plan before submitting a weekly answer")
        if store.event_logged(conn, answer.event_id):
            return previous
        if utc(at) < previous["planned_at"]:
            raise ValueError("answer precedes the current weekly plan")
        if not any(block["item_id"] == answer.question_id and block["source"] == "kg_questions"
                   for block in previous["plan"]["blocks"]):
            raise ValueError("question is not scheduled in the current weekly plan")
        profile = store.profile_at(conn, student, utc(at))
        if profile.semester != previous["plan"]["semester"]:
            raise ValueError("build a new weekly plan after changing semesters")
        onboarding.eng.on_event(answer)
        reason = "weekly_check_passed" if answer.correct else "weekly_check_missed"
        return _save(onboarding, student, at, reason, answer.event_id)
