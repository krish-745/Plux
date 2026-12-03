"""Independent plan validator.

Re-checks hard constraints on a finished plan from the raw tables. It does not import the planner,
graph or solver. Calendar checks share the date policy and evaluate the returned study days.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field, replace
from datetime import date

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.config import milestones_enabled
from app.domain import BlockedMilestone, PlanContent, PlanRequest, SkillMilestone, Violation
from app.models import (
    Calendar,
    Course,
    CoursePrereq,
    CourseSkill,
    Evidence,
    Milestone,
    Offering,
    Rule,
    SkillState,
    Student,
    Timeslot,
)
from app.study_calendar import WEEKDAYS, blocks_day, missed_deadline_reason

PASS_SCORE = 0.4  # same policy as student_state, restated here on purpose
AUTO_TAG_MIN = 0.5


@dataclass(frozen=True)
class Slot:
    days: frozenset[str]
    start: int
    end: int


@dataclass
class Facts:
    """Raw data for one student, read straight from the tables."""

    student: Student
    courses: dict[str, Course]
    skills: dict[str, set[str]]
    prereqs: dict[str, list[tuple[str, str]]]
    offerings: dict[tuple[str, int], str | None]
    slots: dict[str, Slot]
    passed: set[str]
    mastered: set[str]
    rules: list[tuple[str, str, dict, str]]  # (id, kind, params, description)
    milestones: list[Milestone] = field(default_factory=list)  # every goal's; filtered per request
    term_dates: dict[int, tuple[date, date]] = field(default_factory=dict)

    def tested_out(self, code: str) -> bool:
        s = self.skills.get(code, set())
        return bool(s) and s <= self.mastered and code not in self.passed

    def satisfied_before(self, code: str) -> bool:
        return code in self.passed or self.tested_out(code)


def load_facts(session: Session, student_id: str) -> Facts:
    student = session.get(Student, student_id)
    if student is None:
        raise KeyError(student_id)
    skills: dict[str, set[str]] = defaultdict(set)
    for cs in session.scalars(select(CourseSkill)):
        if cs.tag_source == "rejected" or (cs.tag_source == "auto" and cs.confidence < AUTO_TAG_MIN):
            continue
        skills[cs.course_code].add(cs.skill_id)
    prereqs: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for cp in session.scalars(select(CoursePrereq)):
        prereqs[cp.course_code].append((cp.prereq_code, cp.kind))
    passed = {
        e.course_code for e in session.scalars(
            select(Evidence).where(Evidence.student_id == student_id, Evidence.kind == "course_completed"))
        if e.course_code and e.score >= PASS_SCORE
    }
    mastered = set(session.scalars(select(SkillState.skill_id).where(
        SkillState.student_id == student_id, SkillState.status == "mastered")))
    rules = [(r.id, r.kind, dict(r.params), r.description) for r in session.scalars(
        select(Rule).where(or_(Rule.scope == "institute", Rule.student_id == student_id)).order_by(Rule.id))]
    return Facts(
        student=student,
        courses={c.code: c for c in session.scalars(select(Course))},
        skills=dict(skills),
        prereqs=dict(prereqs),
        offerings={(o.course_code, o.term): o.timeslot_id for o in session.scalars(select(Offering))},
        slots={t.id: Slot(frozenset(t.days.split(";")), t.start_hour, t.end_hour)
               for t in session.scalars(select(Timeslot))},
        passed=passed,
        mastered=mastered,
        rules=rules,
        milestones=list(session.scalars(select(Milestone).order_by(Milestone.id))),
        term_dates={row.term: (date.fromisoformat(row.start_date), date.fromisoformat(row.end_date))
                    for row in session.scalars(select(Calendar))} if milestones_enabled() else {},
    )


def validate_plan(session: Session, req: PlanRequest, plan: PlanContent) -> list[Violation]:
    return validate(load_facts(session, req.student_id), req, plan)


def validate(facts: Facts, req: PlanRequest, plan: PlanContent) -> list[Violation]:
    """Pure: every hard constraint, from facts already loaded. Same facts, request and plan, same list."""
    f = replace(facts, passed=facts.passed | set(req.assume_passed))
    rules = f.rules + [(f"request:{i}", r.kind.value, r.params(), r.kind.value) for i, r in enumerate(req.rules)]
    v: list[Violation] = []
    v += _check_header(f, req, plan)
    v += _check_items(f, req, plan)
    v += _check_prereqs(f, plan)
    v += _check_terms(f, plan)
    v += _check_rules(f, plan, rules)
    v += _check_core(f, req, plan)
    if milestones_enabled():
        windows = sorted((m for m in req.milestones if isinstance(m, BlockedMilestone)), key=lambda m: m.id)
        v += _check_calendar(f, plan, windows)
        v += _check_milestone_statuses(f, req, plan, windows)
    else:
        v += _check_milestones(f, req, plan)
    v += _check_keep(req, plan)
    return sorted(v, key=lambda x: (x.kind, x.term or 0, x.course_code or "", x.detail))


def _window(f: Facts, req: PlanRequest) -> range:
    start = req.start_term or f.student.current_term
    return range(start, min(8, start + req.horizon_terms - 1) + 1)


def _check_header(f: Facts, req: PlanRequest, plan: PlanContent) -> list[Violation]:
    v = []
    w = _window(f, req)
    if plan.student_id != req.student_id:
        v.append(Violation(kind="header", detail=f"plan is for {plan.student_id}, not {req.student_id}"))
    if sorted(plan.goal_ids) != sorted(set(req.goal_ids)):
        v.append(Violation(kind="header", detail="plan goals differ from the request"))
    if (plan.start_term, plan.end_term) != (w.start, w.stop - 1):
        window = f"{plan.start_term}-{plan.end_term} != {w.start}-{w.stop - 1}"
        v.append(Violation(kind="header", detail=f"plan window {window}"))
    return v


def _check_items(f: Facts, req: PlanRequest, plan: PlanContent) -> list[Violation]:
    v = []
    w = _window(f, req)
    seen: dict[str, int] = {}
    cgpa, programme = f.student.cgpa, f.student.programme
    for it in plan.items:
        code, t = it.course_code, it.term

        def add(kind: str, detail: str, code: str = code, t: int = t) -> None:
            v.append(Violation(kind=kind, detail=detail, term=t, course_code=code))

        c = f.courses.get(code)
        if c is None:
            add("unknown_course", f"{code} is not in the catalogue")
            continue
        if t not in w:
            add("outside_window", f"term {t} is outside {w.start}-{w.stop - 1}")
        if (code, t) not in f.offerings:
            add("not_offered", f"{code} is not offered in term {t}")
        elif it.timeslot != f.offerings[(code, t)]:
            add("data_mismatch", f"{code} timeslot {it.timeslot} != {f.offerings[(code, t)]}")
        if code in seen:
            add("duplicate", f"{code} planned in terms {seen[code]} and {t}")
        seen.setdefault(code, t)
        if code in f.passed:
            add("already_passed", f"{code} was already passed")
        elif f.tested_out(code):
            add("mastered_content", f"every skill {code} teaches is already mastered")
        if c.min_cgpa is not None and cgpa < c.min_cgpa:
            add("eligibility", f"{code} needs CGPA {c.min_cgpa}; student has {cgpa}")
        if c.min_year is not None and (t + 1) // 2 < c.min_year:
            add("eligibility", f"{code} is open from year {c.min_year}; term {t} is year {(t + 1) // 2}")
        if c.programme and c.programme != programme:
            add("eligibility", f"{code} is not open to {programme}")
        if (it.credits, it.weekly_hours, it.title, it.format) != (c.credits, c.weekly_hours, c.title, c.format):
            add("data_mismatch", f"{code} details differ from the catalogue")
    return v


def _check_prereqs(f: Facts, plan: PlanContent) -> list[Violation]:
    v = []
    term_of = {it.course_code: it.term for it in plan.items}
    for it in plan.items:
        for pre, kind in sorted(f.prereqs.get(it.course_code, [])):
            if f.satisfied_before(pre):
                continue
            pt = term_of.get(pre)
            ok = pt is not None and (pt < it.term if kind == "prereq" else pt <= it.term)
            if not ok:
                where = f"planned in term {pt}" if pt is not None else "not passed or planned"
                v.append(Violation(kind="prerequisite", term=it.term, course_code=it.course_code,
                                   detail=f"{it.course_code} needs {pre} ({kind}); {pre} is {where}"))
    return v


def _by_term(plan: PlanContent) -> dict[int, list]:
    out: dict[int, list] = defaultdict(list)
    for it in plan.items:
        out[it.term].append(it)
    return out


def _check_terms(f: Facts, plan: PlanContent) -> list[Violation]:
    v = []
    by_term = _by_term(plan)
    for t, items in sorted(by_term.items()):
        hours = sum(f.courses[i.course_code].weekly_hours for i in items if i.course_code in f.courses)
        if hours > f.student.weekly_hours_cap:
            v.append(Violation(kind="hours_cap", term=t,
                               detail=f"{hours} hours a week > profile cap {f.student.weekly_hours_cap}"))
        timed = sorted((i.course_code, f.offerings.get((i.course_code, t))) for i in items)
        timed = [(c, f.slots[s]) for c, s in timed if s in f.slots]
        for a in range(len(timed)):
            for b in range(a + 1, len(timed)):
                (ca, sa), (cb, sb) = timed[a], timed[b]
                if sa.days & sb.days and sa.start < sb.end and sb.start < sa.end:
                    v.append(Violation(kind="slot_clash", term=t, course_code=ca, detail=f"{ca} clashes with {cb}"))
    for s in plan.terms:
        items = by_term.get(s.term, [])
        if s.credits != sum(i.credits for i in items) or sorted(s.courses) != sorted(i.course_code for i in items):
            v.append(Violation(kind="data_mismatch", term=s.term, detail="term summary disagrees with its items"))
    return v


def _check_rules(f: Facts, plan: PlanContent, rules: list[tuple[str, str, dict, str]]) -> list[Violation]:
    v = []
    by_term = _by_term(plan)
    terms = range(plan.start_term, plan.end_term + 1)
    codes = {it.course_code for it in plan.items}

    def credits(items: list) -> int:
        return sum(f.courses[i.course_code].credits for i in items if i.course_code in f.courses)

    for rid, kind, prm, desc in rules:
        def bad(detail: str, t: int | None = None, code: str | None = None, rid: str = rid, desc: str = desc) -> None:
            v.append(Violation(kind=f"rule:{rid}", term=t, course_code=code, detail=f"{desc}: {detail}"))

        for t in terms:
            items = by_term.get(t, [])
            if kind == "max_credits_per_term" and credits(items) > prm["value"]:
                bad(f"{credits(items)} credits", t)
            if kind == "min_credits_per_term" and credits(items) < prm["value"]:
                bad(f"{credits(items)} credits", t)
            if kind == "max_courses_per_term" and len(items) > prm["value"]:
                bad(f"{len(items)} courses", t)
            hours = sum(f.courses[i.course_code].weekly_hours for i in items if i.course_code in f.courses)
            if kind == "max_weekly_hours" and hours > prm["value"]:
                bad(f"{hours} hours", t)
            for i in items:
                slot = f.slots.get(f.offerings.get((i.course_code, t)) or "")
                if slot is None:
                    continue
                if kind == "no_class_before" and slot.start < prm["hour"]:
                    bad(f"{i.course_code} starts at {slot.start}:00", t, i.course_code)
                if kind == "no_class_after" and slot.end > prm["hour"]:
                    bad(f"{i.course_code} ends at {slot.end}:00", t, i.course_code)
                if kind == "no_class_on_day" and prm["day"] in slot.days:
                    bad(f"{i.course_code} meets on {prm['day']}", t, i.course_code)
        if kind == "avoid_course" and prm["course_code"] in codes:
            bad("planned anyway", code=prm["course_code"])
        if kind == "require_course" and prm["course_code"] not in codes and not f.satisfied_before(prm["course_code"]):
            bad("missing", code=prm["course_code"])
        if kind == "max_online_credits":
            online = credits([i for i in plan.items if i.course_code in f.courses
                              and f.courses[i.course_code].format == "online"])
            if online > prm["value"]:
                bad(f"{online} online credits")
    return v


def _check_core(f: Facts, req: PlanRequest, plan: PlanContent) -> list[Violation]:
    w = _window(f, req)
    codes = {it.course_code for it in plan.items}
    v = []
    for code, c in sorted(f.courses.items()):
        if not c.is_core or (c.programme and c.programme != f.student.programme):
            continue
        if f.satisfied_before(code) or code in codes:
            continue
        if any((code, t) in f.offerings for t in w):
            v.append(Violation(kind="core_missing", course_code=code,
                               detail=f"core course {code} is offered but not planned"))
    return v


def _eligible(f: Facts, code: str, t: int) -> bool:
    c = f.courses[code]
    return ((code, t) in f.offerings and code not in f.passed
            and (c.min_cgpa is None or f.student.cgpa >= c.min_cgpa)
            and (c.min_year is None or (t + 1) // 2 >= c.min_year)
            and (not c.programme or c.programme == f.student.programme))


def _check_milestones(f: Facts, req: PlanRequest, plan: PlanContent) -> list[Violation]:
    w = _window(f, req)
    v = []
    for m in (m for m in f.milestones if m.goal_id in req.goal_ids):
        if m.skill_id in f.mastered:
            continue
        deadline = w.start + m.within_terms - 1
        teachers = [c for c, s in f.skills.items() if m.skill_id in s]
        reachable = any(_eligible(f, c, t) for c in teachers for t in w if t <= deadline)
        met = any(it.term <= deadline and m.skill_id in f.skills.get(it.course_code, set()) for it in plan.items)
        if reachable and not met:
            v.append(Violation(kind="milestone", detail=f"'{m.name}' ({m.skill_id}) not covered by term {deadline}"))
    return v


def _check_calendar(f: Facts, plan: PlanContent, windows: list[BlockedMilestone]) -> list[Violation]:
    v = []
    if plan.blocked_windows != windows:
        v.append(Violation(kind="calendar", detail="Reported blocked windows differ from the request."))
    for item in plan.items:
        day = item.study_day
        dates = f.term_dates.get(item.term)
        slot = f.slots.get(f.offerings.get((item.course_code, item.term)) or "")
        if (day is None or dates is None or not dates[0] <= day <= dates[1]
                or (slot is not None and WEEKDAYS[day.weekday()] not in slot.days)
                or any(blocks_day(window, day) for window in windows)):
            v.append(Violation(kind="calendar", term=item.term, course_code=item.course_code,
                               detail="Study day is missing or unavailable for the offering."))
    return v


def _check_milestone_statuses(f: Facts, req: PlanRequest, plan: PlanContent,
                              windows: list[BlockedMilestone]) -> list[Violation]:
    catalogue = [(m, "skill") for m in f.milestones if m.goal_id in req.goal_ids]
    requested = [(m, m.kind) for m in req.milestones if isinstance(m, SkillMilestone)]
    milestones = catalogue + requested
    statuses = {m.milestone_id: m for m in plan.milestones}
    expected = {m.id for m, _ in milestones}
    if statuses.keys() != expected or len(statuses) != len(plan.milestones) or len(expected) != len(milestones):
        return [Violation(kind="milestone", detail="Milestone statuses must match the requested and catalogue IDs.")]

    v = []
    w = _window(f, req)
    for m, kind in milestones:
        status = statuses[m.id]
        deadline = w.start + m.within_terms - 1
        met = {it.course_code for it in plan.items
               if it.term <= deadline and m.skill_id in f.skills.get(it.course_code, set())}
        if m.skill_id in f.mastered:
            valid = status.status == "already_mastered" and status.reason_code is None and status.met_by is None
        elif met:
            valid = status.status == "met" and status.reason_code is None and status.met_by in met
        else:
            # Recheck offering and calendar facts. The planner's feasibility
            # search proves any remaining conflict between admitted constraints.
            offerings = [(t, f.slots.get(sid or "")) for (c, t), sid in f.offerings.items()
                         if t in w and t in f.term_dates and m.skill_id in f.skills.get(c, set())
                         and _eligible(f, c, t)]
            timely = [(*f.term_dates[t], slot.days if slot else None) for t, slot in offerings if t <= deadline]
            reason = missed_deadline_reason(timely, bool(offerings), windows)
            valid = (status.status == "unreachable" and status.met_by is None
                     and status.reason_code == reason and bool(status.note.strip()))
        if (not valid or (status.name, status.kind, status.goal_id, status.skill_id, status.deadline_term)
                != (m.name, kind, m.goal_id, m.skill_id, deadline)):
            v.append(Violation(kind="milestone", detail=f"'{m.name}' has an invalid deadline or outcome."))
    return v


def _check_keep(req: PlanRequest, plan: PlanContent) -> list[Violation]:
    have = {(it.course_code, it.term) for it in plan.items}
    return [Violation(kind="keep", term=k.term, course_code=k.course_code, detail=f"kept item {k.course_code} missing")
            for k in req.keep if (k.course_code, k.term) not in have]
