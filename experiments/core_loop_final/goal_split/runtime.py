"""Opt-in weekly study policy backed by the existing CoreLoop."""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime, timedelta
from statistics import fmean

from pydantic import Field

from experiments.core_loop_final.engine import CoreLoop
from experiments.core_loop_final.planning_policy import (
    CourseSignal,
    PlanningPolicyOptions,
    SynergySignal,
)
from experiments.core_loop_final.planner.calendar_plan import LEAD_DAYS, local

from .allocation import candidate_day_shares, course_priority_scores, synergy_priority_scores
from .rhythm import (
    focus_duration_for,
    practising_recall_candidates,
    review_budget_for_day,
    subject_batch_limits,
)

EXAM_PHASES = {"EXAM_WINDOW", "PRE_EXAM_WEEK", "SUMMER_EXAM_PREP", "PROJECT_ASSESSMENT"}
_EXAM_LEAD = timedelta(days=LEAD_DAYS)


class SplitOptions(PlanningPolicyOptions):
    enable_synergy_pass0: bool = False
    synergy_share_cap: float = Field(default=0.15, ge=0.0, le=0.25)


class AcademicsGoalLoop(CoreLoop):
    """Select the candidate weekly policy while sharing learning state and receipts."""

    class LearningAdapter(CoreLoop.LearningAdapter):
        @property
        def weekly_policy(self):
            return WeeklyPolicy()

    def plan_week(self, onboarding, learner_id: str, at: datetime, *, event=None, **options) -> dict:
        # A graded answer already supplies durable time and evidence in CoreLoop.
        # Avoid also recording the automatic answer receipt as a manual session.
        if event and event.get("type") == "session_completed" and event.get("answer_event_id"):
            event = {**event, "type": "answer_recorded"}
        return super().plan_week(onboarding, learner_id, local(at).astimezone(UTC), event=event, **options)


class FocusSchedule:
    def __init__(self, decision):
        self.decision = decision
        self.minutes = decision["minutes"]
        self.subjects = defaultdict(set)
        self.availability = {}

    @staticmethod
    def subject(block):
        return block.get("course_id") or "goal"

    def preferred_dates(self, block, allowed):
        subject = self.subject(block)
        matching = {day for day in allowed if subject in self.subjects[day]}
        open_days = {
            day for day in allowed
            if len(self.subjects[day]) < subject_batch_limits(self.availability.get(day, 0))["max_subjects"]
        }
        return matching or open_days or allowed

    def record(self, block, day):
        self.subjects[day].add(self.subject(block))

    def diagnostics(self):
        return {
            **self.decision,
            "subjects_by_day": {day.isoformat(): len(subjects) for day, subjects in sorted(self.subjects.items())},
            "days_above_focus_capacity": [day.isoformat() for day, minutes in sorted(self.availability.items())
                                          if subject_batch_limits(minutes)["overlong_day_warning"]],
        }


class WeeklyPolicy:
    @staticmethod
    def completed_work(options, history, start, at):
        """Credit commitment progress only from explicit, timestamped work receipts."""
        reported = defaultdict(int)
        counted = set()
        for row in history or ():
            event_id = row.get("event_id")
            commitment_id = row.get("commitment_id")
            timestamp = row.get("at")
            minutes = row.get("credited_work_minutes", 0)
            if not (event_id and commitment_id and timestamp and type(minutes) is int and minutes > 0):
                continue
            if row.get("type") not in ("session_completed", "session_early_stop") or event_id in counted:
                continue
            occurred = local(datetime.fromisoformat(timestamp) if isinstance(timestamp, str) else timestamp)
            if start <= occurred.date() and occurred <= at:
                counted.add(event_id)
                reported[commitment_id] += minutes
        if not reported:
            return options
        completed = dict(options.completed_minutes)
        for commitment in options.items:
            completed[commitment.id] = min(
                commitment.minutes, max(completed.get(commitment.id, 0), reported[commitment.id]),
            )
        return options.model_copy(update={"completed_minutes": completed})

    @staticmethod
    def focus(planning_options, history, declared_session):
        options = SplitOptions.model_validate(planning_options or {}, from_attributes=True)
        preference = options.focus_duration_minutes
        if preference is None and planning_options is not None and not options.enable_adaptive_focus:
            return None
        decision = focus_duration_for(history, default_minutes=int(declared_session or 45), preference=preference)
        if declared_session is not None:
            decision["minutes"] = min(decision["minutes"], int(declared_session))
        return FocusSchedule(decision)

    @staticmethod
    def options(planning_options, dated_work, skills_by_course, views, goal_weights, as_of, work):
        options = SplitOptions.model_validate(planning_options or {}, from_attributes=True)
        if planning_options is None:
            options = options.model_copy(update={
                "enable_credit_goal_horizon_scaling": True,
                "enable_personalized_exam_urgency": True,
                "enable_synergy_scoring": True,
                "enable_synergy_pass0": True,
                "enable_adaptive_focus": True,
                "enable_phase_review_allocation": True,
                "enable_practising_recall": True,
            })
        derived = {row.id: row for row in dated_work if row.due_on >= as_of}
        for signal in options.assessments:
            commitment = derived.get(signal.id)
            if commitment is not None:
                updates = {
                    field: getattr(commitment, field) for field in (
                        "due_on", "days_to_exam", "deadline_quality", "phase", "uncovered_minutes", "available_minutes",
                    )
                    if field not in signal.model_fields_set or getattr(signal, field) in (None, "missing")
                }
                signal = signal.model_copy(update=updates)
            if signal.due_on is None or signal.due_on >= as_of:
                derived[signal.id] = signal
        assessments = sorted(derived.values(), key=lambda signal: signal.id)

        supplied_courses = {course.id: course for course in options.courses}
        courses = []
        synergy = {signal.id: signal for signal in options.synergy}
        workloads = defaultdict(int)
        for item in work.items:
            if item.course_id and item.kind != "optional" and (item.due_on is None or item.due_on >= as_of):
                workloads[item.course_id] += max(0, item.minutes - work.completed_minutes.get(item.id, 0))
        career_deadline = options.goal.deadline if options.goal and options.goal.data_quality == "verified" else None
        for course_id, skills in sorted(skills_by_course.items()):
            observed = [views[skill] for skill in skills if skill in views and views[skill].independent_evidence]
            confidence = min(1.0, len(observed) / len(skills)) if skills else 0.0
            course = supplied_courses.get(course_id, CourseSignal(id=course_id))
            course_assessments = {signal.id: signal for signal in course.assessments}
            course_assessments.update((signal.id, signal) for signal in assessments if signal.course_id == course_id)
            updates = {"assessments": list(course_assessments.values())}
            if course.workload_minutes is None and course_id in workloads:
                updates["workload_minutes"] = workloads[course_id]
            if observed and course.mastery is None:
                updates.update(mastery=fmean(view.mastery for view in observed), mastery_confidence=confidence)
            courses.append(course.model_copy(update=updates))
            if options.enable_synergy_scoring:
                for skill in sorted(set(skills) & goal_weights.keys()):
                    view = views.get(skill)
                    if skill not in synergy and goal_weights[skill] > 0:
                        evidence = view.independent_evidence if view is not None else 0
                        due_days = [(signal.due_on - as_of).days for signal in course_assessments.values()
                                    if signal.deadline_quality == "verified" and signal.due_on is not None
                                    and signal.due_on >= as_of]
                        synergy[skill] = SynergySignal(
                            id=skill, overlap_strength=min(1.0, goal_weights[skill]), mapping_confidence=1.0,
                            mastery=view.mastery if evidence else None,
                            mastery_confidence=evidence / (evidence + 4) if evidence else None,
                            academic_days_to_deadline=min(due_days, default=None),
                            career_days_to_deadline=(career_deadline - as_of).days
                            if career_deadline is not None and career_deadline >= as_of else None,
                        )
        return options.model_copy(update={"assessments": assessments, "courses": courses, "synergy": list(synergy.values())})

    day_shares = staticmethod(candidate_day_shares)

    @staticmethod
    def priorities(options, as_of):
        scores = course_priority_scores(options.courses, as_of=as_of)
        scores = dict(sorted(scores.items(), key=lambda pair: (-pair[1], pair[0])))
        return scores, synergy_priority_scores(options.synergy) if options.enable_synergy_scoring else {}

    @staticmethod
    def synergy_pass(options, candidates, scores, academic_budget, lock):
        if not options.enable_synergy_pass0 or lock:
            return [], 0
        eligible = [block for block in candidates if block["serves_goal"] and block["reason"] == "current_course"
                    and scores.get(block["skill_id"], scores.get(block["item_id"], 0.0)) > 0]
        eligible.sort(key=lambda block: (-scores.get(block["skill_id"], scores.get(block["item_id"], 0.0)),
                                         block["skill_id"], block["item_id"]))
        return eligible, int(academic_budget * options.synergy_share_cap)

    @staticmethod
    def optional_recall(fit, options, candidates, views, due_reviews, time_left, session,
                        review_dates, goal_relevant, course_deadlines, at):
        if not (options.enable_practising_recall or options.enable_phase_review_allocation):
            return [], None
        due_ids = {block["skill_id"] for block in candidates if block["kind"] == "review"}
        practicing = practising_recall_candidates(
            views, at=at, due_skill_ids=due_ids, min_gap_days=options.practising_recall_min_gap_days,
        ) if options.enable_practising_recall else []
        eligible = {
            block["skill_id"]: block for block in candidates
            if block.get("mode") == "PRACTICE" and block["kind"] == "practice"
        }
        due_minutes = sum(block["minutes"] for block in due_reviews)
        candidates_by_day = defaultdict(list)
        for skill in practicing:
            block = eligible.get(skill)
            if block is None:
                continue
            for day in time_left.days:
                if day.on in review_dates(skill):
                    candidates_by_day[day.on].append(block)
        scheduled, allocations, used, pauses = [], {}, set(), set()
        for index, day in enumerate(time_left.days):
            # Without dates on the student's availability, only the weekly pool is known.
            if time_left.daily is None and index > 0:
                break
            allowed = {day.on} if time_left.daily is not None else {d.on for d in time_left.days}
            due = sum(block["minutes"] for block in due_reviews if block.get("study_date") == day.on.isoformat())
            if time_left.daily is None:
                due = due_minutes
            available = time_left.available(allowed=allowed)
            horizon = (day,) if time_left.daily is not None else time_left.days
            exam_days = [value for value in horizon if value.phase in EXAM_PHASES]
            exam = bool(exam_days)
            exam_courses = {
                entry["course_id"] for value in exam_days
                for entry in value.exam_prep + value.assessments if entry.get("course_id")
            }
            exam_courses.update(course for course, deadline in course_deadlines.items()
                                if any(value.on <= deadline <= value.on + _EXAM_LEAD for value in exam_days))
            active_courses = {course for value in horizon for course in value.courses}
            relevant_courses = exam_courses if exam else active_courses
            unfinished = sum(block["minutes"] for block in candidates
                             if block["kind"] in {"lesson", "check", "repair", "confirm"}
                             and (set(block["course_ids"]) & relevant_courses or
                                  not relevant_courses and block["serves_goal"]))
            budget = review_budget_for_day(
                phase=exam_days[0].phase if exam else day.phase,
                available_minutes=available + due, due_review_minutes=due,
                unfinished_new_minutes=unfinished, exam_relevance=float(bool(exam_courses)),
                enable_phase_caps=options.enable_phase_review_allocation,
            )
            rows = candidates_by_day[day.on]
            if time_left.daily is None:
                rows = [block for skill in practicing if (block := eligible.get(skill)) is not None
                        and review_dates(skill)]
            pending = []
            for block in rows:
                skill = block["skill_id"]
                if skill in used or (all(value.vacation for value in horizon) and skill not in goal_relevant):
                    continue
                if exam and not exam_courses.intersection(block["course_ids"]):
                    pauses.add(skill)
                    continue
                pending.append({**block, "kind": "practising_recall", "reason": "independent_recall_gap",
                                "mastery_certification": False})
            cap = min(available, budget["optional_review_minutes"] // 2)
            picked, _ = fit(pending, time_left, session, cap, lambda _: allowed)
            scheduled.extend(picked)
            used.update(block["skill_id"] for block in picked)
            allocations[day.on.isoformat() if time_left.daily is not None else "week"] = {
                **budget, "practising_recall_cap_minutes": cap,
                "practising_recall_minutes": sum(block["minutes"] for block in picked),
            }
        return scheduled, {"allocation": allocations, "paused_optional_recall_skills": sorted(pauses - used)}

    @staticmethod
    def finish(plan, views, review_items, overdue, upcoming_shortfall, review_shortfall):
        """Report deadline and review shortfalls alongside the scheduled allocation."""
        total = plan["required_shortfall_minutes"] + max(0, upcoming_shortfall) + max(0, review_shortfall)
        plan["required_shortfall_minutes"] = total
        feasibility = plan["split"]["feasibility"]
        feasibility["total_required_shortfall_minutes"] = total
        if total:
            feasibility["status"] = "OVERLOADED"
        feasibility["overdue_work_minutes"] = sum(row["minutes"] for row in overdue)
        reviewable = {block["skill_id"] for block in review_items}
        feasibility["due_review_skills_without_schedulable_work"] = sorted(
            skill for skill, view in views.items() if view.status == "due" and skill not in reviewable
        )
