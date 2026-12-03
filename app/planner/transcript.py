"""The study layer: how the transcript changes the time, not the course list (T043).

The solver chooses the courses. This layer takes the chosen plan and the student's grades and says, for each
term, how many weekly minutes each course gets and which refresh or check steps come before it. It reads
grades and writes nothing: a grade is a hint, never proof (PRN-01), so no card state moves here.
Everything is integer minutes with fixed tie-breaks, so the same snapshot gives the same layer twice.
The rules and their numbers are in TRANSCRIPT_RULES.md and transcript_config.py.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain import Infeasibility, PlanContent, PlanRequest, canonical_json
from app.graph.store import GraphStore
from app.models import Evidence
from app.planner.conflicts import explain
from app.planner.problem import Problem, build_problem, with_floor
from app.planner.solve import solve
from app.planner.transcript_config import CONFIG
from app.service import EvidenceIn, ReplanRequest, StoredPlan, load_plan, replan


class Block(BaseModel):
    course: str
    minutes: int  # weekly study minutes
    base_minutes: int  # the catalogue's weekly hours, in minutes
    pct: int  # change from the catalogue figure, from the signals below
    reasons: list[str] = Field(default_factory=list)


class Step(BaseModel):
    kind: str  # refresh | check
    source: str  # the prerequisite whose grade caused it
    before: str  # the course it comes before
    minutes: int
    reason: str


class TermStudy(BaseModel):
    term: int
    blocks: list[Block]
    steps: list[Step]
    total_minutes: int


class StudyPlan(BaseModel):
    student_id: str
    version: int = 1
    parent_digest: str | None = None
    reason: str = "first plan"
    scale: float = 1.0
    cards: list[str] = Field(default_factory=list)  # change cards, JDG-04 style
    terms: list[TermStudy]

    def digest(self) -> str:
        return hashlib.sha256(canonical_json(self.model_dump(mode="json")).encode()).hexdigest()


# --- reading the transcript ---------------------------------------------------------------------------


def grades_of(session: Session, student_id: str) -> dict[str, float]:
    """Course code -> latest recorded score. Course completions and grade rows both count; later rows win."""
    rows = session.scalars(
        select(Evidence).where(Evidence.student_id == student_id, Evidence.kind.in_(["course_completed", "grade"]))
        .order_by(Evidence.id))
    return {e.course_code: e.score for e in rows if e.course_code}


def band(score: float) -> str:
    if score < CONFIG.pass_grade:
        return "failed"
    if score < CONFIG.low_grade:
        return "low"
    return "high" if score >= CONFIG.high_grade else "mid"


# --- the layer ----------------------------------------------------------------------------------------


def study_plan(p: Problem, plan: PlanContent, grades: dict[str, float], *, version: int = 1,
               parent_digest: str | None = None, reason: str = "first plan",
               cards: list[str] | None = None) -> StudyPlan:
    per = CONFIG.minutes_per_hour
    terms = []
    for ts in plan.terms:
        blocks: list[Block] = []
        steps: list[Step] = []
        for code in sorted(ts.courses):
            base = p.courses[code].hours * per
            pct, why = 0, []
            if code in grades and band(grades[code]) == "failed":
                pct += CONFIG.backlog_boost_pct
                why.append(f"{code} is a repeat: grade {grades[code]:g} was below {CONFIG.pass_grade:g}")
            for pre in sorted({pre for pre, _ in p.prereqs.get(code, [])}):
                if pre not in grades or (b := band(grades[pre])) in ("mid", "failed"):
                    continue
                if b == "low":
                    pct += CONFIG.low_boost_pct
                    why.append(f"{pre} grade {grades[pre]:g} is below {CONFIG.low_grade:g}")
                    steps.append(Step(kind="refresh", source=pre, before=code, minutes=CONFIG.refresh_minutes,
                                      reason=f"Refresh {pre} before {code}: grade {grades[pre]:g} is below "
                                             f"{CONFIG.low_grade:g}"))
                else:
                    pct -= CONFIG.high_cut_pct
                    why.append(f"{pre} grade {grades[pre]:g} is at or above {CONFIG.high_grade:g}")
                    steps.append(Step(kind="check", source=pre, before=code, minutes=CONFIG.check_minutes,
                                      reason=f"Quick check of {pre} before {code}: a grade shortens the time, "
                                             f"it does not replace the check"))
            pct = max(pct, CONFIG.min_factor_pct - 100)
            blocks.append(Block(course=code, minutes=base * (100 + pct) // 100, base_minutes=base, pct=pct,
                                reasons=why))
        steps.sort(key=lambda s: (s.before, s.source))
        terms.append(TermStudy(term=ts.term, blocks=blocks, steps=steps,
                               total_minutes=sum(b.minutes for b in blocks) + sum(s.minutes for s in steps)))
    return StudyPlan(student_id=p.student_id, version=version, parent_digest=parent_digest, reason=reason,
                     cards=cards or [], terms=terms)


def split(total: int, weights: list[tuple[str, int]]) -> dict[str, int]:
    """Share `total` whole minutes in proportion to the weights (largest remainder, ties by key)."""
    wsum = sum(w for _, w in weights)
    if wsum == 0:
        return {k: 0 for k, _ in weights}
    out = {k: total * w // wsum for k, w in weights}
    rest = total - sum(out.values())
    order = sorted(weights, key=lambda kw: (-(total * kw[1] % wsum), kw[0]))
    for k, _ in order[:rest]:
        out[k] += 1
    return out


def plan_study(session: Session, graph: GraphStore, req: PlanRequest, *, floor: float | None = None
               ) -> tuple[PlanContent | Infeasibility, StudyPlan | None]:
    """Plan from the live snapshot, then lay the study time over the chosen courses."""
    p = build_problem(session, graph, req)
    if floor is not None:
        with_floor(p, floor)
    result = solve(p)
    if not isinstance(result, PlanContent):
        return explain(session, graph, req, p, result), None
    return result, study_plan(p, result, grades_of(session, p.student_id))


# --- replan from a changed transcript -------------------------------------------------------------------


@dataclass(frozen=True)
class _Moved:
    course: str
    before: float | None
    after: float


def grade_cards(moved: list[_Moved], old: StudyPlan, new: StudyPlan) -> list[str]:
    old_blocks = {b.course: b.minutes for t in old.terms for b in t.blocks}
    cards = []
    for m in moved:
        was = "no grade" if m.before is None else f"{m.before:g} ({band(m.before)})"
        head = f"{m.course} grade {was} -> {m.after:g} ({band(m.after)})."
        effects = []
        for t in new.terms:
            for b in t.blocks:
                if any(r.startswith(f"{m.course} grade") or r.startswith(f"{m.course} is a repeat")
                       for r in b.reasons):
                    delta = b.minutes - old_blocks.get(b.course, b.base_minutes)
                    if delta:
                        effects.append(f"{b.course} {delta:+d} min a week")
            effects += [f"refresh step before {s.before}" for s in t.steps
                        if s.kind == "refresh" and s.source == m.course]
        cards.append(head + (" " + "; ".join(effects) + "." if effects else " No change to the plan."))
    return cards


def replan_with_grades(session: Session, graph: GraphStore, plan_id: int, new_grades: dict[str, float], *,
                       current_term: int | None = None
                       ) -> tuple[StoredPlan, StudyPlan, StudyPlan | None]:
    """A changed transcript at a semester boundary: a new plan version, and a new study version whose reason
    names each grade that moved. Returns (new plan, study before, study after)."""
    old = load_plan(session, plan_id)
    before_grades = grades_of(session, old.request.student_id)
    _, old_study = plan_study(session, graph, old.request)
    assert old_study is not None, "the plan being replanned must itself have a study layer"
    terms = {e.course_code: e.term for e in session.scalars(
        select(Evidence).where(Evidence.student_id == old.request.student_id,
                               Evidence.kind == "course_completed").order_by(Evidence.id))}
    evidence = [EvidenceIn(kind="course_completed", course_code=c, term=terms.get(c) or (current_term or 1) - 1,
                           score=s, source="transcript update")
                for c, s in sorted(new_grades.items()) if before_grades.get(c) != s]
    moved = [_Moved(c, before_grades.get(c), s) for c, s in sorted(new_grades.items()) if before_grades.get(c) != s]
    stored = replan(session, graph, plan_id, ReplanRequest(evidence=evidence, current_term=current_term))
    if stored.plan is None:
        return stored, old_study, None
    p = build_problem(session, graph, stored.request)
    grades = grades_of(session, p.student_id)
    draft = study_plan(p, stored.plan, grades)
    cards = grade_cards(moved, old_study, draft)
    reason = "Transcript changed: " + " ".join(cards) if cards else "Semester boundary: no grade changed."
    new_study = draft.model_copy(update={"version": old_study.version + 1, "parent_digest": old_study.digest(),
                                         "reason": reason, "cards": cards})
    return stored, old_study, new_study
