"""Build a budgeted study week from the verified term and Prototype 2's skill state."""

from __future__ import annotations

from collections import defaultdict, deque
from datetime import date, datetime, time, timedelta
from math import isfinite
from typing import Literal

from pydantic import AliasChoices, BaseModel, Field, model_validator

from experiments.prototype_2 import calendar_plan, split_allocator, store
from experiments.prototype_2.engine import utc
from experiments.prototype_2.evidence import AnswerEvent
from experiments.prototype_2.mastery import DUE, PROVEN
from experiments.prototype_2.semester import SemesterConstraints, minor_eligibility

QUESTION_MINUTES = 5
NOTE_MINUTES = 10


class WorkItem(BaseModel):
    """A real commitment supplied by the caller or in the student's weekly_plan constraints."""

    id: str = Field(min_length=1)
    kind: Literal["mandatory", "exam", "optional"]
    minutes: int = Field(gt=0, strict=True)
    course_id: str | None = None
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
            "due_on": self.due_on.isoformat() if self.due_on else None, "course_id": self.course_id,
        }


class WeekOptions(BaseModel):
    items: list[WorkItem] = Field(default_factory=list)
    rejected_items: set[str] = Field(default_factory=set)
    available_minutes_by_date: dict[date, int] | None = None
    other_study_minutes_by_date: dict[date, int] = Field(default_factory=dict)
    completed_minutes: dict[str, int] = Field(default_factory=dict)

    @model_validator(mode="after")
    def unique_items(self):
        if len({item.id for item in self.items}) != len(self.items):
            raise ValueError("weekly commitment IDs must be unique")
        minutes = (*self.completed_minutes.values(), *self.other_study_minutes_by_date.values(),
                   *(self.available_minutes_by_date or {}).values())
        if any(value < 0 for value in minutes):
            raise ValueError("availability and completed minutes must be nonnegative")
        return self


def week_start(at: datetime) -> date:
    at = calendar_plan.local(at)
    return at.date() - timedelta(days=at.weekday())


def _minutes(value: float | None, scale: int = 1) -> int:
    if value is None:
        return 0
    if not isfinite(value) or value < 0:
        raise ValueError("study hours and session minutes must be finite and nonnegative")
    return int(value * scale)


def _workload(options: WeekOptions, today: date, end: date):
    required, upcoming, optional, overdue = [], [], [], []
    for item in options.items:
        remaining = max(0, item.minutes - options.completed_minutes.get(item.id, 0))
        if not remaining:
            continue
        if item.due_on and item.due_on < today:
            overdue.append({"id": item.id, "minutes": remaining, "due_on": item.due_on.isoformat()})
            continue
        if item.due_on and item.due_on > end:
            if item.kind == "exam" and item.due_on - timedelta(days=calendar_plan.LEAD_DAYS) <= end:
                upcoming.append((item, remaining))
            continue
        group = optional if item.kind == "optional" else required
        group.append((item, remaining))
    required.sort(key=lambda entry: (entry[0].due_on or date.max, entry[0].id))
    upcoming.sort(key=lambda entry: (entry[0].due_on, entry[0].id))
    return required, upcoming, optional, overdue


def _fit_work(items, time_left, session, *, optional=False, rejected=()):
    blocks, deferred = [], []
    for item, requested in items:
        allowed = None
        if item.kind == "exam":
            begins = item.due_on - timedelta(days=calendar_plan.LEAD_DAYS)
            allowed = {day.on for day in time_left.days if day.on >= begins}
        if optional and (item.id in rejected or not session or time_left.available(due=item.due_on) < requested):
            deferred.append({"id": item.id, "minutes": requested})
            continue
        remaining = requested
        part = 1
        while remaining and session:
            block_size = min(session, remaining, time_left.largest_session(due=item.due_on, allowed=allowed))
            minutes, on = time_left.take(block_size, due=item.due_on, allowed=allowed)
            if not minutes:
                break
            block = item.block(minutes, part)
            if allowed:
                block["available_from"] = begins.isoformat()
            if on:
                block["study_date"] = on.isoformat()
            blocks.append(block)
            remaining -= minutes
            part += 1
    return blocks, deferred


def _prerequisites(kg, skills):
    pending = deque(sorted(skills))
    found = set(skills)
    while pending:
        for parent in kg.prereqs(pending.popleft()):
            if parent not in found:
                found.add(parent)
                pending.append(parent)
    return found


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
            course_for.setdefault(skill, set()).add(course)
        weights[skill] = max(weights.get(skill, 0.0), weight)
        if skill not in proven:
            pending.extend((parent, course, weight) for parent in kg.prereqs(skill))
    return weights, course_for


def _study_blocks(onboarding, student, at, courses, goal_weights, session, rejected, views, reviewable):
    engine = onboarding.eng
    kg = engine.kg
    proven = {skill for skill, view in views.items() if view.status in (PROVEN, DUE)}
    weights, course_for = _targets(kg, courses, goal_weights, proven)
    due = {skill for skill, view in views.items() if view.status == DUE and reviewable(skill)}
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
        course_ids = sorted(course_for.get(skill, ()))
        course = course_ids[0] if course_ids else None
        serves_goal = weights.get(skill, 0) > 0
        block = {
            "item_id": item, "skill_id": skill, "kind": kind, "minutes": minutes,
            "source": source, "course_id": course, "course_ids": course_ids,
            "serves_goal": serves_goal, "serves_academics": bool(course_ids),
            "reason": "review_due" if review else "weak_skill" if weak else "prerequisite"
            if skill in foundations else "current_course" if course else "goal_gap",
            "expected_evidence": "graded_answer" if source == "kg_questions" else None,
        }
        if kind == "repair" and note and session >= QUESTION_MINUTES + NOTE_MINUTES:
            chosen_ids.add(note)
            block["supporting_note_id"] = note
            block["minutes"] += NOTE_MINUTES
        blocks.append(block)
    return blocks, held, no_material


def _fit_study(blocks, time_left, session, cap, dates_for):
    selected, deferred = [], []
    for block in blocks:
        allowed = dates_for(block)
        limit = min(session, cap)
        minutes = block["minutes"]
        taken, on = time_left.take(minutes, allowed=allowed) if minutes <= limit else (0, None)
        if not taken and "supporting_note_id" in block and limit >= QUESTION_MINUTES:
            taken, on = time_left.take(QUESTION_MINUTES, allowed=allowed)
            if taken:
                block = {key: value for key, value in block.items() if key != "supporting_note_id"}
        if not taken:
            deferred.append(block)
            continue
        cap -= taken
        chosen = {**block, "minutes": taken}
        if on:
            chosen["study_date"] = on.isoformat()
        selected.append(chosen)
    return selected, deferred


def _course_queues(candidates):
    courses, goal = defaultdict(deque), []
    for block in candidates:
        if block["serves_academics"]:
            courses[block["course_id"]].append(block)
        else:
            goal.append(block)
    academic = []
    for queue in courses.values():
        # A block serving both goals breaks ties within its course and reason tier.
        ordered = sorted(queue, key=lambda block: (block["reason"] not in ("prerequisite", "weak_skill"),
                                                  not block["serves_goal"]))
        queue.clear()
        queue.extend(ordered)
    while any(courses.values()):
        academic.extend(queue.popleft() for queue in courses.values() if queue)
    return academic, goal


def _build(onboarding, student: str, at: datetime, term_plan: dict | None = None,
           *, legacy_courses: list[str] | None = None) -> dict:
    engine = onboarding.eng
    at = calendar_plan.local(at)
    start = week_start(at)
    facts = store.facts_at(engine.conn, student, utc(at))
    profile = facts.profile
    options = WeekOptions.model_validate(profile.constraints.get("weekly_plan", {}))
    term_options = SemesterConstraints.model_validate(profile.constraints.get("semester_plan", {}))
    calendar = calendar_plan.CalendarOptions.model_validate(profile.constraints.get("academic_calendar", {}))
    budget = _minutes(profile.hours_per_week, 60)
    session = _minutes(profile.session_minutes) if profile.session_minutes is not None else 25
    since = datetime.combine(start, time.min, calendar_plan.TIMEZONE)
    spent = store.week_answer_minutes(engine.conn, student, since, at) + sum(
        minutes for day, minutes in options.other_study_minutes_by_date.items() if start <= day <= at.date()
    )
    if term_plan is None:
        plan = onboarding.semester_plan(student, at)
        courses = term_options.registered_courses.get(profile.semester, plan["semesters"].get(profile.semester, []))
        snapshot = plan.get("calendar_snapshot")
        if snapshot is None:
            snapshot = calendar_plan.term_snapshot(
                at.date(), profile.semester, calendar, plan["semesters"], term_options.registered_courses, {},
            ).to_json()
        if legacy_courses is not None:
            courses = legacy_courses
            for key in ("spring", "autumn"):
                if snapshot[f"{key}_semester"] == profile.semester:
                    snapshot[f"{key}_courses"] = courses
        term_plan = {
            "courses": courses, "calendar_snapshot": snapshot,
            "policy": plan.get("advising_policy", {"mode": "STANDARD_BALANCED"}),
            "admitted_minor_id": plan.get("admitted_minor_id"),
        }
    snapshot = calendar_plan.TermSnapshot.from_json(term_plan["calendar_snapshot"])
    work_exams = tuple(calendar_plan.Commitment(id=item.id, kind="exam", on=item.due_on, course_id=item.course_id)
                       for item in options.items if item.kind == "exam")
    week = calendar_plan.resolve_week(start, snapshot, calendar, work_exams=work_exams,
                                      fallback_courses=tuple(term_plan["courses"]))
    days = [day for day in week if day.on >= at.date()]
    availability = options.available_minutes_by_date
    if availability is not None:
        availability = dict(availability)
        today_start = datetime.combine(at.date(), time.min, calendar_plan.TIMEZONE)
        today_spent = (
            store.week_answer_minutes(engine.conn, student, today_start, at, offered_since=since)
            + options.other_study_minutes_by_date.get(at.date(), 0)
        )
        availability[at.date()] = max(0, availability.get(at.date(), 0) - today_spent)
    time_left = split_allocator.StudyTime(max(0, budget - spent), days, availability)
    distinct_courses = list(dict.fromkeys(c for day in days for c in day.courses))
    kg = engine.kg
    skills_by_course = {course: kg.course_skills(course) for course in distinct_courses}
    goal_weights = kg.goal_needs(facts.goals[0].goal_id) if facts.goals else {}
    goal_relevant = _prerequisites(kg, goal_weights)
    spring_break = {day.on for day in days if day.vacation and day.term != calendar_plan.AUTUMN}
    next_courses = set(snapshot.autumn_courses if spring_break else ()) | set(
        snapshot.next_spring_courses if any(day.vacation and day.term == calendar_plan.AUTUMN for day in days) else ()
    )
    next_skills = {skill for course in next_courses for skill in kg.course_skills(course)}
    vacation_reviews = goal_relevant | (_prerequisites(kg, next_skills) - next_skills)
    regular_days = {day.on for day in days if not day.vacation}
    all_days = {day.on for day in days}
    recovery_days = defaultdict(set)
    for day in days:
        if day.vacation and day.term == calendar_plan.SUMMER:
            for course in day.courses:
                for skill in skills_by_course[course]:
                    recovery_days[skill].add(day.on)

    def review_dates(skill):
        return all_days if skill in vacation_reviews else regular_days | recovery_days.get(skill, set())

    views = {view.skill_id: view for view in engine.read_all(student, utc(at))}
    mapped = {skill for skills in skills_by_course.values() for skill in skills}
    instruction_dates = {}
    for term, course_set in (
        (calendar_plan.SPRING, snapshot.spring_courses), (calendar_plan.SUMMER, snapshot.summer_repeats),
        (calendar_plan.AUTUMN, snapshot.autumn_courses),
    ):
        if term == calendar_plan.AUTUMN:
            track = calendar_plan.TERMS[term]["batches"].get(calendar.cohort)
            first = track["first_day_of_instruction"] if track else None
        else:
            first = calendar_plan.TERMS[term]["windows"]["first_day_of_instruction"]
        if first:
            instruction_dates.update({skill: date.fromisoformat(first) for course in course_set
                                      for skill in kg.course_skills(course)})
    observed = split_allocator.evidence_signal(
        [views[skill] for skill in sorted(mapped & views.keys())],
        instruction_dates, at.date(), total_mapped=len(mapped),
    )
    mode = term_plan["policy"]["mode"]
    minor = minor_eligibility(term_options, profile.semester,
                              term_options.admitted_minor_id or term_plan.get("admitted_minor_id"))
    minor_focus = minor["academic_focus_active"]
    shares, split = split_allocator.day_shares(
        days, cpi=term_options.cpi, spi=term_options.spi_last, floor=term_options.goal_cpi_target,
        mode=mode, evidence=observed, preset=term_options.split_preset, sprint_windows=term_options.goal_sprint_windows,
        active_backlogs=term_plan["policy"].get("active_backlogs", 0),
        minor_academic_focus=minor_focus,
    )
    required, upcoming, optional, overdue = _workload(options, at.date(), week[-1].on)
    required_blocks, _ = _fit_work(required, time_left, session)
    early_exam_prep, _ = _fit_work(upcoming, time_left, session)
    required_minutes = sum(minutes for _, minutes in required)
    scheduled_required = sum(block["minutes"] for block in required_blocks)
    candidates, held, no_material = _study_blocks(
        onboarding, student, utc(at), distinct_courses, goal_weights, session, options.rejected_items, views,
        review_dates,
    )
    review_items = [block for block in candidates if block["kind"] == "review"]
    review_cap = min(
        time_left.available(), max(QUESTION_MINUTES, int(time_left.available() * split_allocator.REVIEW_SHARE)),
    )
    reviews, delayed_reviews = _fit_study(
        review_items, time_left, session, review_cap,
        lambda block: review_dates(block["skill_id"]),
    )
    optional_blocks, deferred_optional = _fit_work(
        optional, time_left, session, optional=True, rejected=options.rejected_items,
    )
    discretionary = time_left.available()
    academic_budget = time_left.academic_budget(shares)
    if minor_focus:
        course_days = {day.on for day in days if day.courses}
        focus_budget = round(discretionary * split_allocator.MINOR_FOCUS_SHARE)
        academic_budget = max(academic_budget, min(focus_budget, time_left.available(allowed=course_days)))
    academic, goal = _course_queues([block for block in candidates if block["kind"] != "review"])

    def academic_dates(block):
        return {day.on for day in days if set(day.courses).intersection(block["course_ids"])}

    academic_blocks, more_academic = _fit_study(academic, time_left, session, academic_budget, academic_dates)
    goal_blocks, delayed_goal = _fit_study(goal, time_left, session, time_left.available(), lambda _: all_days)
    shared_goal_blocks, _ = _fit_study(
        [block for block in more_academic if block["serves_goal"]],
        time_left, session, time_left.available(), lambda _: all_days,
    )
    goal_blocks.extend(shared_goal_blocks)
    shared_ids = {block["item_id"] for block in shared_goal_blocks}
    more_academic = [block for block in more_academic if block["item_id"] not in shared_ids]
    fallback_cap = time_left.available()
    if availability is None:
        estimated_term_minutes = round(discretionary * sum(bool(day.courses) for day in days) / len(days))
        fallback_cap = min(fallback_cap, estimated_term_minutes - sum(block["minutes"] for block in academic_blocks))
    extra_academic, delayed_academic = _fit_study(more_academic, time_left, session, fallback_cap, academic_dates)
    academic_blocks.extend(extra_academic)
    for block in academic_blocks:
        block["allocation"] = "academic"
    for block in goal_blocks:
        block["allocation"] = "goal"
    blocks = required_blocks + early_exam_prep + reviews + optional_blocks + academic_blocks + goal_blocks
    minutes = sum(block["minutes"] for block in blocks)
    if minutes > max(0, budget - spent) or any(block["minutes"] > session for block in blocks):
        raise RuntimeError("weekly plan exceeds the study budget or session limit")
    if any(block["skill_id"] in held for block in academic_blocks + goal_blocks):
        raise RuntimeError("weekly plan includes work with an unmet prerequisite")
    split.update(
        discretionary_minutes=discretionary, target_academic_minutes=academic_budget,
        target_goal_minutes=discretionary - academic_budget,
        academic_minutes=sum(block["minutes"] for block in academic_blocks),
        goal_minutes=sum(block["minutes"] for block in goal_blocks),
        overlap_minutes=sum(block["minutes"] for block in academic_blocks if block["serves_goal"]),
        review_minutes=sum(block["minutes"] for block in reviews),
        early_exam_prep_minutes=sum(block["minutes"] for block in early_exam_prep),
        unallocated_minutes=time_left.available(),
        academic_share_by_day={day.isoformat(): share for day, share in shares.items()},
    )
    split["explanation"] = (
        f"After required work and reviews, the plan uses {split['academic_minutes']} minutes for courses "
        f"and {split['goal_minutes']} minutes for goal practice. "
        f"{split['overlap_minutes']} course minutes also support the goal."
    )
    if minor_focus:
        split["explanation"] += " You chose to put more study time toward your courses to work toward minor eligibility."
    return {
        "week_start": start.isoformat(), "semester": profile.semester, "course_ids": term_plan["courses"],
        "active_course_ids": distinct_courses, "term_plan": term_plan, "calendar_week": [day.to_json() for day in week],
        "minor_eligibility": minor,
        "calendar_context": {"timezone": calendar_plan.TIMEZONE.key, "cohort": calendar.cohort,
                             "next_courses_known": bool(next_courses) if any(day.vacation for day in days) else None},
        "split": split, "budget_minutes": budget, "spent_minutes": spent, "minutes": minutes, "blocks": blocks,
        "next_action": next((block for block in blocks
                            if block.get("study_date", at.date().isoformat()) == at.date().isoformat()
                            and block.get("available_from", "") <= at.date().isoformat()), None),
        "held": held, "no_material": no_material,
        "unmapped_courses": [course for course in distinct_courses if not skills_by_course[course]],
        "deferred": delayed_reviews + delayed_academic + delayed_goal, "deferred_optional": deferred_optional,
        "vacation_paused_reviews": sorted(
            skill for skill, view in views.items() if view.status == DUE and not review_dates(skill)
        ),
        "overdue_work": overdue, "required_minutes": required_minutes,
        "required_minutes_scheduled": scheduled_required,
        "required_shortfall_minutes": required_minutes - scheduled_required,
    }


def _save(onboarding, student, at, reason, event_id=None):
    conn = onboarding.eng.conn
    start = week_start(at)
    previous = store.latest_week(conn, student, start)
    if previous and utc(at) < previous["planned_at"]:
        raise ValueError("cannot replace a newer weekly plan")
    snapshot = previous["plan"].get("term_plan") if event_id and previous else None
    legacy_courses = previous["plan"]["course_ids"] if event_id and previous and snapshot is None else None
    plan = _build(onboarding, student, at, snapshot, legacy_courses=legacy_courses)
    if previous and previous["plan"] == plan:
        return previous
    old = previous["plan"]["blocks"] if previous else []
    if previous and previous["plan"]["budget_minutes"] != plan["budget_minutes"] and event_id is None:
        reason = "study_time_changed"
    change = {
        "reason": reason, "event_id": event_id,
        "academic_minutes": plan["split"]["academic_minutes"],
        "goal_minutes": plan["split"]["goal_minutes"],
        "dates_with_exam_priority": [day["on"] for day in plan["calendar_week"]
                                     if day["phase"] in ("EXAM_WINDOW", "PRE_EXAM_WEEK")],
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
                   and block.get("study_date", calendar_plan.local(at).date().isoformat())
                   <= calendar_plan.local(at).date().isoformat()
                   for block in previous["plan"]["blocks"]):
            raise ValueError("question is not scheduled in the current weekly plan")
        profile = store.profile_at(conn, student, utc(at))
        if profile.semester != previous["plan"]["semester"]:
            raise ValueError("build a new weekly plan after changing semesters")
        onboarding.eng.on_event(answer)
        reason = "weekly_check_passed" if answer.correct else "weekly_check_missed"
        return _save(onboarding, student, at, reason, answer.event_id)
