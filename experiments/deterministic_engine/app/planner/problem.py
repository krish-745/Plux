"""Planner input: a snapshot of the data for one request, pruned to the candidates worth modelling.

Pruning removes, with a recorded reason: courses already passed, courses whose every skill is
already proven (tested out), courses closed to the student (programme, CGPA, year), courses with no
offering in the window, and courses irrelevant to the goal (unless needed as a prerequisite, a core
course, a required course, or as filler when a minimum-credit rule exists).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.config import milestones_enabled
from app.domain import BlockedMilestone, KeepItem, PlanRequest, SkillMilestone
from app.graph.store import GraphStore, mastered_skills
from app.llm.schemas import COURSE_KINDS, RuleKind, RuleSpec
from app.models import Calendar, Course, Milestone, Offering, Rule, Skill, Student, Timeslot
from app.student_state import passed_courses
from app.study_calendar import StudySlot, first_study_day

FOCUS_BONUS = 2


@dataclass(frozen=True)
class CourseInfo:
    code: str
    title: str
    credits: int
    hours: int
    format: str
    difficulty: int
    is_core: bool
    min_cgpa: float | None
    min_year: int | None
    programme: str | None
    skills: frozenset[str]


@dataclass(frozen=True)
class Slot:
    id: str
    days: frozenset[str]
    start: int
    end: int

    def overlaps(self, other: Slot) -> bool:
        return bool(self.days & other.days) and self.start < other.end and other.start < self.end


@dataclass(frozen=True)
class RuleInst:
    id: str
    spec: RuleSpec
    scope: str  # institute | student
    description: str
    source: str


@dataclass(frozen=True)
class MilestoneInst:
    id: str
    goal_id: str
    name: str
    skill_id: str
    within_terms: int
    kind: str = "skill"


@dataclass
class Problem:
    request: PlanRequest
    student_id: str
    programme: str
    cgpa: float
    hours_cap: int
    preferred_formats: list[str]
    terms: list[int]
    term_names: dict[int, str]
    courses: dict[str, CourseInfo]
    prereqs: dict[str, list[tuple[str, str]]]
    slots: dict[str, Slot]
    completed: set[str]
    tested_out: set[str]
    mastered: set[str]
    goal_skills: dict[str, dict[str, int]]
    gap_weights: dict[str, int]
    milestones: list[MilestoneInst]
    rules: list[RuleInst]
    keep: list[KeepItem]
    pairs: dict[tuple[str, int], str | None] = field(default_factory=dict)  # (code, term) -> slot id
    role: dict[str, str] = field(default_factory=dict)  # candidate code -> why it is a candidate
    pruned: dict[str, str] = field(default_factory=dict)  # code -> why it was pruned
    core_required: list[str] = field(default_factory=list)
    study_days: dict[tuple[str, int], date] | None = None
    blocked_windows: list[BlockedMilestone] = field(default_factory=list)
    term_dates: dict[int, tuple[date, date]] = field(default_factory=dict)

    @property
    def start(self) -> int:
        return self.terms[0]

    @property
    def end(self) -> int:
        return self.terms[-1]

    @property
    def risk_factor(self) -> int:
        return max(1, round(10 - self.cgpa))

    def satisfied(self, code: str) -> bool:
        return code in self.completed or code in self.tested_out

    def candidates(self) -> list[str]:
        return sorted(self.role)

    def gap(self, goal_id: str) -> set[str]:
        return set(self.goal_skills[goal_id]) - self.mastered


def year_of(term: int) -> int:
    return (term + 1) // 2


def _rule_id(spec: RuleSpec) -> str:
    return "req:" + spec.kind.value + ":" + ",".join(f"{k}={v}" for k, v in sorted(spec.params().items()))


def load_rules(session: Session, student_id: str, extra: list[RuleSpec]) -> list[RuleInst]:
    rows = session.scalars(
        select(Rule).where(or_(Rule.scope == "institute", Rule.student_id == student_id)).order_by(Rule.id)
    )
    rules = [RuleInst(r.id, RuleSpec.from_rule(r.kind, r.params), r.scope, r.description, r.source) for r in rows]
    seen = {r.spec for r in rules}
    for spec in sorted(set(extra), key=_rule_id):
        if spec not in seen:
            rules.append(RuleInst(_rule_id(spec), spec, "student", describe_rule(spec), "this request"))
    return rules


def describe_rule(spec: RuleSpec) -> str:
    p = spec.params()
    return {
        RuleKind.max_credits_per_term: "At most {value} credits a term",
        RuleKind.min_credits_per_term: "At least {value} credits a term",
        RuleKind.max_courses_per_term: "At most {value} courses a term",
        RuleKind.max_weekly_hours: "At most {value} hours a week",
        RuleKind.no_class_before: "No class starting before {hour}:00",
        RuleKind.no_class_after: "No class ending after {hour}:00",
        RuleKind.no_class_on_day: "No class on {day}",
        RuleKind.avoid_course: "Do not take {course_code}",
        RuleKind.require_course: "Must take {course_code}",
        RuleKind.max_online_credits: "At most {value} online credits",
    }[spec.kind].format(**p).replace(" 1 courses", " 1 course").replace(" 1 credits", " 1 credit").replace(
        " 1 hours", " 1 hour")


def build_problem(session: Session, graph: GraphStore, req: PlanRequest) -> Problem:
    student = session.get(Student, req.student_id)
    if student is None:
        raise KeyError(f"unknown student {req.student_id}")
    unknown_goals = [g for g in req.goal_ids if g not in graph.goal_ids()]
    if unknown_goals:
        raise KeyError(f"unknown goals {unknown_goals}")
    all_codes = set(graph.course_codes())
    for spec in req.rules:
        if spec.kind in COURSE_KINDS and spec.course_code not in all_codes:
            raise KeyError(f"unknown course {spec.course_code}")
    for k in req.keep:
        if k.course_code not in all_codes:
            raise KeyError(f"unknown course {k.course_code}")

    calendar = {c.term: c for c in session.scalars(select(Calendar).order_by(Calendar.term))}
    start = req.start_term or student.current_term
    terms = [t for t in range(start, start + req.horizon_terms) if t in calendar]
    if not terms:
        raise ValueError(f"no calendar terms from {start}")

    mastered = mastered_skills(session, student.id)
    courses = {
        c.code: CourseInfo(c.code, c.title, c.credits, c.weekly_hours, c.format, c.difficulty, c.is_core,
                           c.min_cgpa, c.min_year, c.programme, frozenset(graph.skills_for_course(c.code)))
        for c in session.scalars(select(Course).order_by(Course.code))
    }
    unknown_assumed = [c for c in req.assume_passed if c not in all_codes]
    if unknown_assumed:
        raise KeyError(f"unknown courses {unknown_assumed}")
    completed = set(passed_courses(session, student.id)) | set(req.assume_passed)
    tested_out = {c for c, info in courses.items() if c not in completed and info.skills and info.skills <= mastered}
    goal_skills = {g: graph.skills_for_goal(g) for g in sorted(req.goal_ids)}
    gap_weights: dict[str, int] = {}
    for weights in goal_skills.values():
        for s, w in weights.items():
            if s not in mastered:
                gap_weights[s] = max(gap_weights.get(s, 0), w)
    for s in req.focus_skill_ids:
        if s in gap_weights:
            gap_weights[s] += FOCUS_BONUS

    milestones = [
        MilestoneInst(m.id, m.goal_id, m.name, m.skill_id, m.within_terms)
        for m in session.scalars(select(Milestone).where(Milestone.goal_id.in_(req.goal_ids)).order_by(Milestone.id))
    ]
    enabled = milestones_enabled()
    windows = []
    if enabled:
        milestones = _extend_milestones(session, req, milestones)
        windows = sorted((m for m in req.milestones if isinstance(m, BlockedMilestone)), key=lambda m: m.id)
    p = Problem(
        request=req,
        student_id=student.id,
        programme=student.programme,
        cgpa=student.cgpa,
        hours_cap=student.weekly_hours_cap,
        preferred_formats=sorted(req.preferred_formats if req.preferred_formats is not None
                                 else student.preferred_formats or []),
        terms=terms,
        term_names={t: calendar[t].name for t in terms},
        courses=courses,
        prereqs={c: graph.direct_prereqs(c) for c in courses},
        slots={s.id: Slot(s.id, frozenset(s.days.split(";")), s.start_hour, s.end_hour)
               for s in session.scalars(select(Timeslot).order_by(Timeslot.id))},
        completed=completed,
        tested_out=tested_out,
        mastered=mastered,
        goal_skills=goal_skills,
        gap_weights=gap_weights,
        milestones=milestones,
        rules=load_rules(session, student.id, req.rules),
        keep=sorted(set(req.keep), key=lambda k: (k.term, k.course_code)),
        study_days={} if enabled else None,
        blocked_windows=windows,
        term_dates={t: (date.fromisoformat(calendar[t].start_date), date.fromisoformat(calendar[t].end_date))
                    for t in terms} if enabled else {},
    )
    offerings = session.scalars(
        select(Offering).where(Offering.term.in_(terms)).order_by(Offering.course_code, Offering.term)
    )
    offered: dict[str, list[tuple[int, str | None]]] = {}
    for o in offerings:
        offered.setdefault(o.course_code, []).append((o.term, o.timeslot_id))
    _prune(p, offered)
    if p.study_days is not None:
        for pair in p.pairs:
            start_date, end_date, days = offering_study_slot(p, pair)
            if (day := first_study_day(start_date, end_date, days, windows)) is not None:
                p.study_days[pair] = day
    return p


def _extend_milestones(session: Session, req: PlanRequest, milestones: list[MilestoneInst]) -> list[MilestoneInst]:
    if {m.id for m in milestones} & {m.id for m in req.milestones}:
        raise ValueError("request milestone ID duplicates a catalogue milestone")
    for m in req.milestones:
        if isinstance(m, SkillMilestone):
            if session.get(Skill, m.skill_id) is None:
                raise KeyError(f"unknown milestone skill {m.skill_id}")
            milestones.append(MilestoneInst(m.id, m.goal_id, m.name, m.skill_id, m.within_terms, m.kind))
    return sorted(milestones, key=lambda m: m.id)


def offering_study_slot(p: Problem, pair: tuple[str, int]) -> StudySlot:
    slot = p.pairs[pair]
    start, end = p.term_dates[pair[1]]
    return start, end, p.slots[slot].days if slot else None


def _prune(p: Problem, offered: dict[str, list[tuple[int, str | None]]]) -> None:
    eligible: dict[str, list[tuple[int, str | None]]] = {}
    for code, c in p.courses.items():
        pairs = offered.get(code, [])
        if code in p.completed:
            p.pruned[code] = "already passed"
        elif code in p.tested_out:
            p.pruned[code] = "every skill it teaches is already proven"
        elif c.programme and c.programme != p.programme:
            p.pruned[code] = f"not open to the {p.programme} programme"
        elif c.min_cgpa is not None and p.cgpa < c.min_cgpa:
            p.pruned[code] = f"needs CGPA {c.min_cgpa} (current {p.cgpa})"
        elif not pairs:
            p.pruned[code] = f"not offered in terms {p.start}-{p.end}"
        elif not (pairs := [(t, s) for t, s in pairs if c.min_year is None or year_of(t) >= c.min_year]):
            p.pruned[code] = f"open from year {c.min_year}, not reached in terms {p.start}-{p.end}"
        else:
            eligible[code] = pairs

    gap = set(p.gap_weights)
    milestone_skills = {m.skill_id for m in p.milestones} - p.mastered if p.study_days is not None else set()
    required = {r.spec.course_code for r in p.rules if r.spec.kind == RuleKind.require_course}
    kept = {k.course_code for k in p.keep}
    p.core_required = sorted(
        code for code, c in p.courses.items()
        if c.is_core and (c.programme in (None, p.programme)) and not p.satisfied(code) and code in offered
    )
    role: dict[str, str] = {}
    for code in sorted(eligible):
        if code in required or code in kept:
            role[code] = "required"
        elif code in p.core_required:
            role[code] = "core"
        elif p.courses[code].skills & gap:
            role[code] = "goal"
        elif p.courses[code].skills & milestone_skills:
            role[code] = "milestone"
    frontier = sorted(role)
    while frontier:
        code = frontier.pop()
        for pre, _ in p.prereqs.get(code, []):
            if pre in eligible and pre not in role and not p.satisfied(pre):
                role[pre] = "prerequisite"
                frontier.append(pre)
    needs_filler = any(r.spec.kind == RuleKind.min_credits_per_term for r in p.rules)
    for code in sorted(eligible):
        if code not in role:
            if needs_filler:
                role[code] = "filler"
            else:
                p.pruned[code] = "teaches nothing the goal still needs"
    p.role = dict(sorted(role.items()))
    p.pairs = {(code, t): s for code in p.role for t, s in eligible[code]}
