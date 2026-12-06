"""Build a budgeted study week from the verified term and Prototype 2's skill state."""

from __future__ import annotations

from collections import defaultdict, deque
from datetime import date, datetime, time, timedelta
from math import isfinite
from statistics import fmean
from types import SimpleNamespace
from typing import Literal

from pydantic import AliasChoices, BaseModel, Field, model_validator

from experiments.core_loop_final.planner import calendar_plan, split_allocator, store
from experiments.core_loop_final.planner.engine import utc
from experiments.core_loop_final.planner.evidence import AnswerEvent
from experiments.core_loop_final.planner.mastery import DUE, PROVEN
from experiments.core_loop_final.planner.semester import SemesterConstraints, minor_eligibility

QUESTION_MINUTES = 5
NOTE_MINUTES = 10
MAX_PRACTICE_QUESTIONS_PER_TOPIC = 5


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


def _dated_work_assessments(options: WeekOptions, week, as_of: date, availability=None):
    """Turn only dated exam commitments into neutral, explicit urgency inputs."""
    from experiments.core_loop_final.planning_policy import AssessmentSignal

    phases = {day.on: day.phase for day in week}
    result = []
    for item in sorted(options.items, key=lambda value: value.id):
        if item.kind != "exam" or item.due_on is None:
            continue
        days = min((day.on for day in week if day.on >= item.due_on), default=item.due_on)
        available = None
        if availability is not None:
            available = sum(minutes for day, minutes in availability.items() if as_of <= day <= item.due_on)
        result.append(AssessmentSignal(
            id=item.id, course_id=item.course_id, days_to_exam=max(0, (item.due_on - as_of).days),
            phase=phases.get(days), uncovered_minutes=item.minutes, available_minutes=available,
            mandatory=True, due_on=item.due_on, deadline_quality="verified",
        ))
    return result


def _reduced_course_priorities(planning_options, assessments, skills_by_course, views, backlog_courses, today):
    from experiments.core_loop_final.planning_policy import CourseSignal, PlanningPolicyOptions, course_priorities

    policy = PlanningPolicyOptions.model_validate(planning_options or {})
    supplied = {course.id: course for course in policy.courses}
    by_course = defaultdict(dict)
    for assessment in (*assessments, *policy.assessments):
        by_course[assessment.course_id][assessment.id] = assessment
    courses = []
    for course_id, skills in skills_by_course.items():
        course = supplied.get(course_id, CourseSignal(id=course_id))
        observed = [views[skill].mastery for skill in skills if views[skill].independent_evidence]
        course_assessments = {assessment.id: assessment for assessment in course.assessments}
        course_assessments.update(by_course[course_id])
        updates = {
            "assessments": list(course_assessments.values()),
            "backlog_or_repeat": course.backlog_or_repeat or course_id in backlog_courses,
        }
        if observed and course.mastery is None:
            updates.update(mastery=fmean(observed), mastery_confidence=len(observed) / len(skills))
        courses.append(course.model_copy(update=updates))
    return course_priorities(courses, as_of=today)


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


def _study_blocks(onboarding, student, at, courses, goal_weights, session, rejected, views, reviewable,
                  learning=None):
    engine = onboarding.eng
    kg = engine.kg
    proven = {skill for skill, view in views.items() if view.status in (PROVEN, DUE)}
    weights, course_for = _targets(kg, courses, goal_weights, proven)
    due = {skill for skill, view in views.items() if view.status == DUE and reviewable(skill)}
    missing = sorted(weights.keys() - views.keys())
    if learning is None:
        views.update((view.skill_id, view) for view in engine.read_many(student, missing, at))
    elif missing:
        # All relevant dependencies should have been requested in the initial adapter snapshot.
        raise ValueError(f"learning adapter omitted relevant skills: {', '.join(missing)}")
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
    if learning is None:
        seen = store.asked_questions(engine.conn, student)
    else:
        seen = set().union(*(set(getattr(view, "seen_items", ())) for view in views.values()))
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
            mode = "PRACTICE"
            if learning is None:
                item, _ = onboarding.diag._best_question(student, view.theta, question)
            else:
                selection = learning.pick(
                    student, [skill], at, excluded_item_ids=chosen_ids,
                    eligible_item_ids=[item_id for item_id, _ in question],
                )
                if not selection or selection.get("item_id") not in {item_id for item_id, _ in question}:
                    no_material.append(skill)
                    continue
                item = selection["item_id"]
                mode = str(selection.get("mode", "practice")).upper()
            source, minutes = "kg_questions", QUESTION_MINUTES
            if mode == "REVIEW_CONFIRM":
                kind = "review"
            elif review or mode == "REVIEW":
                kind = "review"
                mode = "REVIEW"
            elif mode == "CONFIRM":
                kind = "confirm"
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
        if learning is not None and source == "kg_questions":
            block["mode"] = mode
            block["mastery_certification"] = mode == "CONFIRM"
            block["selection_reason"] = selection.get("reason")
        if kind == "repair" and note and session >= QUESTION_MINUTES + NOTE_MINUTES:
            chosen_ids.add(note)
            block["supporting_note_id"] = note
            block["minutes"] += NOTE_MINUTES
        blocks.append(block)
    return blocks, held, no_material


def _learning_views(learning, student, skills, at):
    """Adapt read-only CoreLoop snapshots to the scheduler's small view surface."""
    raw = learning.snapshot(student, sorted(skills), at)
    rows = dict(raw or {})
    due = learning.due_reviews(student, at)
    if isinstance(due, dict):
        due_rows = due
    else:
        due_rows = {row.get("skill_id"): row for row in due or () if row.get("skill_id")}
    for skill, value in due_rows.items():
        if not skill:
            continue
        previous = rows.get(skill, {})
        previous = previous if isinstance(previous, dict) else vars(previous)
        current = value if isinstance(value, dict) else vars(value)
        rows[skill] = {**previous, **current}
    out = {}
    for skill, value in rows.items():
        if skill not in skills:
            continue
        data = value if isinstance(value, dict) else vars(value)
        status = DUE if skill in due_rows else data.get("status", "new")
        updated = data.get("last_independent_at") or data.get("last_attempt_at")
        if isinstance(updated, str):
            updated = datetime.fromisoformat(updated)
        due_at = data.get("review_due_at")
        if isinstance(due_at, str):
            due_at = datetime.fromisoformat(due_at)
        state = SimpleNamespace(updated_at=updated, last_was_miss=False, missed_items=())
        out[skill] = SimpleNamespace(
            skill_id=skill, status=status, theta=data.get("theta", 0.0), var=data.get("var", 1.0),
            mastery=data.get("mastery_score", 0.0), cautious=0.0,
            recall=data.get("recall_now", 1.0), due_at=due_at,
            n_answers=data.get("independent_evidence", 0),
            independent_evidence=data.get("independent_evidence", 0),
            last_independent_at=data.get("last_independent_at"),
            passed_items=(), prior_source="core_loop",
            state=state, missed_items=(), seen_items=tuple(data.get("seen_items", ())),
        )
    return out


def _history_minutes(history, start: date, today: date, at: datetime):
    week_total = today_total = 0
    for event in history or ():
        raw_at = event.get("at") or event.get("timestamp") or event.get("study_date")
        if raw_at is None:
            continue
        if isinstance(raw_at, date) and not isinstance(raw_at, datetime):
            event_day = raw_at
        elif isinstance(raw_at, str) and len(raw_at) == 10:
            event_day = date.fromisoformat(raw_at)
        else:
            event_at = raw_at if isinstance(raw_at, datetime) else datetime.fromisoformat(str(raw_at))
            if event_at.tzinfo is None:
                continue
            event_day = calendar_plan.local(event_at).date()
            if utc(event_at) > utc(at):
                continue
        minutes = event.get("spent_minutes")
        if minutes is None:
            continue
        if not isinstance(minutes, int) or minutes < 0:
            raise ValueError("session history spent_minutes must be a nonnegative integer")
        if start <= event_day <= today:
            week_total += minutes
        if event_day == today:
            today_total += minutes
    return week_total, today_total


def _fit_study(blocks, time_left, session, cap, dates_for, *, focus=None):
    selected, deferred = [], []
    for block in blocks:
        allowed = dates_for(block)
        limit = min(session, cap)
        minutes = block["minutes"]
        preferred = focus.preferred_dates(block, allowed) if focus is not None and time_left.daily is not None else allowed
        taken, on = time_left.take(minutes, allowed=preferred) if minutes <= limit else (0, None)
        if not taken and preferred != allowed and minutes <= limit:
            taken, on = time_left.take(minutes, allowed=allowed)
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
            if focus is not None:
                focus.record(chosen, on)
        selected.append(chosen)
    return selected, deferred


def _add_practice_rounds(onboarding, learning, student, at, views, candidates, academic, goal,
                         time_left, session, academic_cap, academic_dates, all_days):
    """Use spare capacity across ready topics before giving any topic another question."""
    topics = [block for block in academic + goal
              if block["kind"] == "practice" and block.get("mode") == "PRACTICE"]
    if not topics or min(time_left.available(), session) < QUESTION_MINUTES:
        return
    academic_skills = {block["skill_id"] for block in academic}
    questions, _ = onboarding.eng.kg.study_material(tuple(sorted({block["skill_id"] for block in topics})))
    used = {block["item_id"] for block in candidates}
    for _ in range(MAX_PRACTICE_QUESTIONS_PER_TOPIC - 1):
        next_round = []
        for block in topics:
            skill = block["skill_id"]
            academic_topic = skill in academic_skills
            dates = academic_dates(block) if academic_topic else all_days
            if academic_topic and academic_cap < QUESTION_MINUTES:
                continue
            if time_left.largest_session(allowed=dates) < QUESTION_MINUTES:
                continue
            seen = set(views[skill].seen_items)
            eligible = {item_id for item_id, _ in questions.get(skill, ())} - used - seen
            if not eligible:
                continue
            choice = learning.pick(student, [skill], at, excluded_item_ids=used, eligible_item_ids=sorted(eligible))
            if not choice or choice.get("mode") != "practice" or choice.get("item_id") not in eligible:
                continue
            minutes, on = time_left.take(QUESTION_MINUTES, allowed=dates)
            item_id = choice["item_id"]
            used.add(item_id)
            extra = {**block, "item_id": item_id, "selection_reason": choice.get("reason")}
            if on:
                extra["study_date"] = on.isoformat()
            if academic_topic:
                academic.append(extra)
                academic_cap -= minutes
            else:
                goal.append(extra)
            next_round.append(block)
        if not next_round:
            break
        topics = next_round


def _course_queues(candidates, course_order=None, synergy_scores=None, course_weights=None,
                   focus_batch_minutes: int | None = None, *, by_minutes: bool = False,
                   prioritize_ready: bool = False, mastery_gap=None):
    synergy_scores = synergy_scores or {}
    course_weights = course_weights or {}
    mastery_gap = mastery_gap or {}
    courses, goal = defaultdict(deque), []
    for block in candidates:
        if block["serves_academics"]:
            courses[block["course_id"]].append(block)
        else:
            goal.append(block)
    academic = []
    for queue in courses.values():
        # A block serving both goals breaks ties within its course and reason tier.
        ordered = sorted(queue, key=lambda block: (
            prioritize_ready and block["reason"] == "prerequisite",
            block["reason"] not in ("prerequisite", "weak_skill"),
            -mastery_gap.get(block["skill_id"], 0.0),
            -synergy_scores.get(block["skill_id"], synergy_scores.get(block["item_id"], 0.0)),
            not block["serves_goal"], block["skill_id"], block["item_id"],
        ))
        queue.clear()
        queue.extend(ordered)
    order = list(dict.fromkeys(course for course in (course_order or sorted(courses)) if course in courses))
    order.extend(course for course in sorted(courses) if course not in order)
    served = defaultdict(int)
    # Give every course its first viable item before using weighted turns.
    for course in order:
        if courses[course]:
            block = courses[course].popleft()
            academic.append(block)
            served[course] += block["minutes"] if by_minutes else 1
    while any(courses.values()):
        active = [course for course in order if courses[course]]
        course = min(active, key=lambda current: (
            served[current] / max(0.25, course_weights.get(current, 1.0)), current,
        ))
        turn_minutes = 0
        while courses[course]:
            block = courses[course][0]
            if focus_batch_minutes and turn_minutes and turn_minutes + block["minutes"] > focus_batch_minutes:
                break
            academic.append(courses[course].popleft())
            served[course] += block["minutes"] if by_minutes else 1
            if not focus_batch_minutes:
                break
            turn_minutes += block["minutes"]
    return academic, goal


def _annotate_focus_batches(blocks, duration):
    """Group adjacent same-course deep work without changing minutes or dates."""
    previous = None
    batch = 0
    batch_minutes = 0
    for block in blocks:
        course = block.get("course_id") or ("goal" if block.get("serves_goal") else None)
        on = block.get("study_date")
        is_deep = block.get("kind") not in ("review", "confirm", "review_confirm", "practising_recall")
        if not is_deep or not course or not on:
            previous, batch_minutes = None, 0
            continue
        key = (on, course, block.get("allocation"))
        if key != previous or batch_minutes + block["minutes"] > duration:
            batch += 1
            batch_minutes = 0
        block["focus_batch_id"] = f"focus-{batch}"
        batch_minutes += block["minutes"]
        block["focus_batch_minutes"] = batch_minutes
        previous = key


def _build(onboarding, student: str, at: datetime, term_plan: dict | None = None,
           *, legacy_courses: list[str] | None = None, learning=None,
           week_options: WeekOptions | dict | None = None, spent_minutes: int | None = None,
           today_spent_minutes: int | None = None, session_history=None, preset_override=None,
           planning_options=None, weekly_hours: float | None = None,
           weekly_budget_minutes: int | None = None, previous_budget_minutes: int = 0) -> dict:
    """Build a deterministic week.

    The optional inputs are the read-only CoreLoop bridge seam. Supplying explicit
    spent totals prevents this path from consulting Prototype 2's answer log;
    ``learning`` is reserved for an adapter that supplies current learner views
    and due reviews. The default path retains the Prototype 2 behavior.
    """
    engine = onboarding.eng
    at = calendar_plan.local(at)
    start = week_start(at)
    facts = store.facts_at(engine.conn, student, utc(at))
    profile = facts.profile
    enhanced_path = any(value is not None for value in (
        learning, week_options, spent_minutes, today_spent_minutes, session_history,
        preset_override, planning_options, weekly_hours, weekly_budget_minutes,
    ))
    options = WeekOptions.model_validate(
        week_options if week_options is not None else profile.constraints.get("weekly_plan", {})
    )
    policy = getattr(learning, "weekly_policy", None)
    if policy is not None:
        options = policy.completed_work(options, session_history, start, at)
    term_options = SemesterConstraints.model_validate(profile.constraints.get("semester_plan", {}))
    calendar = calendar_plan.CalendarOptions.model_validate(profile.constraints.get("academic_calendar", {}))
    if weekly_budget_minutes is not None:
        if type(weekly_budget_minutes) is not int or weekly_budget_minutes < 0:
            raise ValueError("weekly budget minutes must be a nonnegative integer")
        budget = weekly_budget_minutes
    else:
        budget = _minutes(profile.hours_per_week if weekly_hours is None else weekly_hours, 60)
    reduced_budget = learning is not None and budget < previous_budget_minutes
    session = _minutes(profile.session_minutes) if profile.session_minutes is not None else 25
    focus = policy.focus(planning_options, session_history, profile.session_minutes) if policy is not None else None
    if focus is not None:
        session = focus.minutes
    since = datetime.combine(start, time.min, calendar_plan.TIMEZONE)
    history_week_spent, history_today_spent = _history_minutes(session_history, start, at.date(), at)
    spent = spent_minutes if spent_minutes is not None else (
        (history_week_spent if learning is not None else store.week_answer_minutes(engine.conn, student, since, at)) + sum(
            minutes for day, minutes in options.other_study_minutes_by_date.items()
            if start <= day <= at.date()
        )
    )
    if spent < 0:
        raise ValueError("spent minutes must be nonnegative")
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
    exam_commitments = {
        item.id: calendar_plan.Commitment(id=item.id, kind="exam", on=item.due_on, course_id=item.course_id)
        for item in options.items if item.kind == "exam"
    }
    course_deadlines = {}
    for item in options.items:
        if item.kind == "exam" and item.course_id and item.due_on:
            course_deadlines[item.course_id] = min(
                course_deadlines.get(item.course_id, item.due_on), item.due_on,
            )
    if planning_options is not None:
        from experiments.core_loop_final.planning_policy import PlanningPolicyOptions
        policy_for_calendar = PlanningPolicyOptions.model_validate(planning_options)
        for signal in policy_for_calendar.assessments:
            if signal.due_on is not None and signal.deadline_quality == "verified":
                exam_commitments.setdefault(signal.id, calendar_plan.Commitment(
                    id=signal.id, kind="exam", on=signal.due_on, course_id=signal.course_id,
                ))
                if signal.course_id:
                    course_deadlines[signal.course_id] = min(
                        course_deadlines.get(signal.course_id, signal.due_on), signal.due_on,
                    )
    work_exams = tuple(exam_commitments[key] for key in sorted(exam_commitments))
    week = calendar_plan.resolve_week(start, snapshot, calendar, work_exams=work_exams,
                                      fallback_courses=tuple(term_plan["courses"]))
    days = [day for day in week if day.on >= at.date()]
    availability = options.available_minutes_by_date
    if availability is not None:
        availability = dict(availability)
        today_start = datetime.combine(at.date(), time.min, calendar_plan.TIMEZONE)
        today_spent = today_spent_minutes if today_spent_minutes is not None else (
            (history_today_spent if learning is not None else
             store.week_answer_minutes(engine.conn, student, today_start, at, offered_since=since))
            + options.other_study_minutes_by_date.get(at.date(), 0)
        )
        if today_spent < 0:
            raise ValueError("today's spent minutes must be nonnegative")
        availability[at.date()] = max(0, availability.get(at.date(), 0) - today_spent)
    time_left = split_allocator.StudyTime(max(0, budget - spent), days, availability)
    if focus is not None:
        focus.availability = time_left.daily.copy() if time_left.daily is not None else {}
    remaining_capacity = time_left.available()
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

    mapped = {skill for skills in skills_by_course.values() for skill in skills}
    if learning is None:
        views = {view.skill_id: view for view in engine.read_all(student, utc(at))}
    else:
        learning_skills = _prerequisites(kg, mapped | set(goal_weights))
        views = _learning_views(learning, student, learning_skills, utc(at))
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
    preset = preset_override or term_options.split_preset
    share_args = dict(
        cpi=term_options.cpi, spi=term_options.spi_last, floor=term_options.goal_cpi_target,
        mode=mode, evidence=observed, preset=preset, sprint_windows=term_options.goal_sprint_windows,
        active_backlogs=term_plan["policy"].get("active_backlogs", 0),
        minor_academic_focus=minor_focus,
    )
    if policy is not None:
        policy_options = policy.options(
            planning_options, _dated_work_assessments(options, week, at.date(), availability),
            skills_by_course, views, goal_weights, at.date(), options,
        )
        shares, split = policy.day_shares(days, **share_args, options=policy_options, semester=profile.semester)
    elif planning_options is None:
        shares, split = split_allocator.day_shares(days, **share_args)
    else:
        # Imported lazily so existing Prototype 2 callers keep their exact baseline.
        from experiments.core_loop_final.planning_policy import (
            PlanningPolicyOptions, policy_day_shares,
        )
        policy_options = PlanningPolicyOptions.model_validate(planning_options)
        if policy_options.enable_personalized_exam_urgency:
            derived_by_id = {signal.id: signal for signal in
                             _dated_work_assessments(options, week, at.date(), availability)}
            merged = []
            for signal in policy_options.assessments:
                derived = derived_by_id.pop(signal.id, None)
                if derived is not None:
                    updates = {}
                    for name in ("due_on", "deadline_quality", "days_to_exam", "phase",
                                 "uncovered_minutes", "available_minutes"):
                        if getattr(signal, name, None) is None:
                            updates[name] = getattr(derived, name)
                    signal = signal.model_copy(update=updates)
                merged.append(signal)
            merged.extend(derived_by_id.values())
            policy_options = policy_options.model_copy(
                update={"assessments": merged},
            )
        shares, split = policy_day_shares(
            days, **share_args, options=policy_options, variant="adaptive", semester=profile.semester,
        )
    required, upcoming, optional, overdue = _workload(options, at.date(), week[-1].on)
    required_blocks, _ = _fit_work(required, time_left, session)
    early_exam_prep, _ = _fit_work(upcoming, time_left, session)
    required_minutes = sum(minutes for _, minutes in required)
    scheduled_required = sum(block["minutes"] for block in required_blocks)
    candidates, held, no_material = _study_blocks(
        onboarding, student, utc(at), distinct_courses, goal_weights, session, options.rejected_items, views,
        review_dates, learning,
    )
    review_items = [block for block in candidates if block["kind"] == "review"]
    review_cap = time_left.available() if learning is not None else min(
        time_left.available(), max(QUESTION_MINUTES, int(time_left.available() * split_allocator.REVIEW_SHARE)),
    )
    reviews, delayed_reviews = _fit_study(
        review_items, time_left, session, review_cap,
        lambda block: review_dates(block["skill_id"]),
    )
    if learning is not None:
        for block in reviews:
            block["mastery_certification"] = False
    recall = []
    revision = None
    if policy is not None:
        recall, revision = policy.optional_recall(
            _fit_study, policy_options, candidates, views, reviews, time_left, session,
            review_dates, goal_relevant, course_deadlines, utc(at),
        )
        recalled_ids = {block["item_id"] for block in recall}
        candidates = [block for block in candidates if block["item_id"] not in recalled_ids]
    if not reduced_budget:
        optional_blocks, deferred_optional = _fit_work(
            optional, time_left, session, optional=True, rejected=options.rejected_items,
        )
    discretionary = time_left.available()
    academic_budget = time_left.academic_budget(shares)
    if minor_focus:
        course_days = {day.on for day in days if day.courses}
        focus_budget = round(discretionary * split_allocator.MINOR_FOCUS_SHARE)
        academic_budget = max(academic_budget, min(focus_budget, time_left.available(allowed=course_days)))
    course_order = None
    course_weights = None
    if policy is not None:
        course_weights, synergy_scores = policy.priorities(policy_options, at.date())
        course_order = list(course_weights)
    elif planning_options is not None:
        from experiments.core_loop_final.planning_policy import (
            PlanningPolicyOptions, course_priorities, select_course_order,
        )
        policy_options = PlanningPolicyOptions.model_validate(planning_options)
        if policy_options.courses:
            course_order = select_course_order(policy_options.courses, as_of=at.date())
            course_weights = course_priorities(policy_options.courses, as_of=at.date())
    if policy is None:
        synergy_scores = {}
    if policy is None and planning_options is not None:
        from experiments.core_loop_final.planning_policy import PlanningPolicyOptions, synergy_score
        policy_options = PlanningPolicyOptions.model_validate(planning_options)
        if policy_options.enable_synergy_scoring:
            synergy_scores = {signal.id: synergy_score(signal) for signal in policy_options.synergy}
    mastery_gap = {}
    if reduced_budget:
        backlog_courses = (term_options.failed_courses.keys() | set(snapshot.summer_repeats)
                           | set(getattr(profile, "not_passed", ()))) - term_options.passed_courses
        course_weights = _reduced_course_priorities(
            planning_options, _dated_work_assessments(options, week, at.date(), availability),
            skills_by_course, views, backlog_courses, at.date(),
        )
        course_order = sorted(course_weights, key=lambda course: (-course_weights[course], course))
        mastery_gap = {skill: (0.5 - view.mastery) * view.independent_evidence / (view.independent_evidence + 4)
                       for skill, view in views.items()}
    academic, goal = _course_queues(
        [block for block in candidates if block["kind"] != "review"], course_order, synergy_scores,
        course_weights, focus_batch_minutes=focus.minutes if focus is not None else None,
        by_minutes=policy is not None, prioritize_ready=reduced_budget, mastery_gap=mastery_gap,
    )
    if reduced_budget:
        academic.sort(key=lambda block: block["reason"] == "prerequisite")
        goal.sort(key=lambda block: (block["reason"] == "prerequisite", -goal_weights.get(block["skill_id"], 0),
                                     -mastery_gap.get(block["skill_id"], 0.0)))

    def academic_dates(block):
        eligible = set()
        for course in block["course_ids"]:
            deadline = course_deadlines.get(course)
            eligible.update(day.on for day in days if course in day.courses and
                            (deadline is None or day.on <= deadline))
        return eligible

    synergy_blocks = []
    if policy is not None:
        synergy_candidates, synergy_cap = policy.synergy_pass(
            policy_options, academic, synergy_scores, academic_budget, split.get("goal_sprint_lock"),
        )
        synergy_blocks, _ = _fit_study(synergy_candidates, time_left, session, synergy_cap, academic_dates, focus=focus)
        selected = {block["item_id"] for block in synergy_blocks}
        academic = [block for block in academic if block["item_id"] not in selected]
    synergy_minutes = sum(block["minutes"] for block in synergy_blocks)
    academic_blocks, more_academic = _fit_study(
        academic, time_left, session, academic_budget - synergy_minutes, academic_dates, focus=focus,
    )
    academic_blocks = synergy_blocks + academic_blocks
    goal_blocks, delayed_goal = _fit_study(goal, time_left, session, time_left.available(), lambda _: all_days, focus=focus)
    shared_goal_blocks, _ = _fit_study(
        [block for block in more_academic if block["serves_goal"]],
        time_left, session, time_left.available(), lambda _: all_days, focus=focus,
    )
    goal_blocks.extend(shared_goal_blocks)
    shared_ids = {block["item_id"] for block in shared_goal_blocks}
    more_academic = [block for block in more_academic if block["item_id"] not in shared_ids]
    fallback_cap = time_left.available()
    if availability is None:
        estimated_term_minutes = round(discretionary * sum(bool(day.courses) for day in days) / len(days))
        fallback_cap = min(fallback_cap, estimated_term_minutes - sum(block["minutes"] for block in academic_blocks))
    extra_academic, delayed_academic = _fit_study(
        more_academic, time_left, session, fallback_cap, academic_dates, focus=focus,
    )
    academic_blocks.extend(extra_academic)
    if learning is not None and policy is None:
        _add_practice_rounds(
            onboarding, learning, student, utc(at), views, candidates, academic_blocks, goal_blocks,
            time_left, session, fallback_cap - sum(block["minutes"] for block in extra_academic),
            academic_dates, all_days,
        )
    if reduced_budget:
        optional_blocks, deferred_optional = _fit_work(
            optional, time_left, session, optional=True, rejected=options.rejected_items,
        )
        discretionary -= sum(block["minutes"] for block in optional_blocks)
        academic_budget = min(academic_budget, discretionary)
    for block in academic_blocks:
        deadlines = [course_deadlines[course] for course in block.get("course_ids", ())
                     if course in course_deadlines]
        if deadlines:
            block["deadline_on"] = min(deadlines).isoformat()
    for block in academic_blocks:
        block["allocation"] = "academic"
    for block in goal_blocks:
        block["allocation"] = "goal"
    blocks = required_blocks + early_exam_prep + reviews + recall + optional_blocks + academic_blocks + goal_blocks
    if focus is not None:
        _annotate_focus_batches(blocks, focus.minutes)
        split["focus"] = focus.diagnostics()
    if revision is not None:
        split["revision"] = revision
    if policy is not None:
        for block in academic_blocks + goal_blocks:
            block["is_synergy"] = block["serves_goal"] and block["serves_academics"]
        split["synergy_pass_minutes"] = synergy_minutes
    if policy is not None or reduced_budget:
        split["course_priority_weights"] = course_weights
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
        review_minutes=sum(block["minutes"] for block in reviews + recall),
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
    # Feasibility is based only on explicit work estimates. Study candidates
    # that have not been estimated by the source are intentionally excluded.
    due_review_need = sum(block["minutes"] for block in review_items)
    required_need = required_minutes + sum(minutes for _, minutes in upcoming) + due_review_need
    required_shortfall = max(0, required_minutes - scheduled_required)
    upcoming_shortfall = sum(minutes for _, minutes in upcoming) - sum(
        block["minutes"] for block in early_exam_prep
    )
    review_shortfall = due_review_need - sum(block["minutes"] for block in reviews)
    cushion = remaining_capacity - required_need
    if enhanced_path:
        split["review_budget_minutes"] = review_cap
        split["hard_due_review_minutes"] = sum(block["minutes"] for block in reviews) if learning is not None else 0
        split["feasibility"] = {
            "estimated_minimum_weekly_need": required_need,
            "remaining_capacity_minutes": remaining_capacity,
            "cushion_minutes": cushion,
            "status": "OVERLOADED" if cushion < 0 else "TIGHT" if cushion < 60 else "COMFORTABLE",
            "required_shortfall_minutes": required_shortfall,
            "upcoming_exam_prep_shortfall_minutes": max(0, upcoming_shortfall),
            "hard_due_review_shortfall_minutes": max(0, review_shortfall),
            "confidence": "known_commitments_only",
        }
    scheduled_by_id = defaultdict(int)
    for block in required_blocks + early_exam_prep:
        scheduled_by_id[block["item_id"]] += block["minutes"]
    mandatory_deferred = []
    if enhanced_path:
        for item, requested in required + upcoming:
            deferred_minutes = max(0, requested - scheduled_by_id[item.id])
            if deferred_minutes:
                mandatory_deferred.append({
                "id": item.id, "minutes": deferred_minutes,
                "due_on": item.due_on.isoformat() if item.due_on else None,
                "reason": "mandatory_work_did_not_fit",
                "new_earliest_feasible_slot": None,
                "reconsider_on_next_replan": True,
            })
    deferred_blocks = []
    if enhanced_path:
        for block, reason in (
            *((block, "due_review_did_not_fit") for block in delayed_reviews),
            *((block, "academic_work_did_not_fit") for block in delayed_academic),
            *((block, "goal_work_did_not_fit") for block in delayed_goal),
        ):
            deferred_blocks.append({
                **block, "reason_deferred": reason,
                "original_due_on": block.get("due_on", block.get("deadline_on")),
                "new_earliest_feasible_slot": None,
                "reconsider_on_next_replan": True,
            })
    enriched_optional = [
        {**block,
         "due_on": next((item.due_on.isoformat() for item, _ in optional
                         if item.id == block["id"] and item.due_on), None),
         "reason": "rejected_by_student" if block.get("id") in options.rejected_items else "capacity_or_session_limit",
         "new_earliest_feasible_slot": None, "reconsider_on_next_replan": True}
        for block in deferred_optional
    ] if enhanced_path else deferred_optional
    result = {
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
        "deferred": mandatory_deferred + deferred_blocks if enhanced_path else delayed_reviews + delayed_academic + delayed_goal,
        "deferred_optional": enriched_optional,
        "vacation_paused_reviews": sorted(
            skill for skill, view in views.items() if view.status == DUE and not review_dates(skill)
        ),
        "overdue_work": overdue, "required_minutes": required_minutes,
        "required_minutes_scheduled": scheduled_required,
        "required_shortfall_minutes": required_minutes - scheduled_required,
    }
    if policy is not None:
        policy.finish(result, views, review_items, overdue, upcoming_shortfall, review_shortfall)
    return result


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
