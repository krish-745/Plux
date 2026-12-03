"""The study-time lever (R-007, "half the study time"): a new study version from an edit (T043).

It scales the weekly study budget, not the course list, so core courses stay and the order of priorities
is kept. The admin HTTP route that calls this lives in engine2/ (another lane); this is the Python call.
"""

from __future__ import annotations

from app.planner.transcript import StudyPlan, TermStudy, split


def set_study_time(parent: StudyPlan, scale: float, *, edit: str) -> StudyPlan:
    """Scale every term's weekly minutes by `scale`. Blocks and steps share the total in proportion to what
    they had, so the ranking of courses does not change. `edit` is the words of the edit, for the reason."""
    if scale <= 0:
        raise ValueError("scale must be above zero")
    terms = []
    for t in parent.terms:
        weights = [(f"b:{b.course}", b.minutes) for b in t.blocks] + \
                  [(f"s:{s.before}:{s.source}", s.minutes) for s in t.steps]
        got = split(round(t.total_minutes * scale), weights)
        terms.append(TermStudy(
            term=t.term, total_minutes=sum(got.values()),
            blocks=[b.model_copy(update={"minutes": got[f"b:{b.course}"],
                                         "reasons": [*b.reasons, f"study time x{scale:g} ({edit})"]})
                    for b in t.blocks],
            steps=[s.model_copy(update={"minutes": got[f"s:{s.before}:{s.source}"]}) for s in t.steps]))
    before = sum(t.total_minutes for t in parent.terms)
    after = sum(t.total_minutes for t in terms)
    reason = f"Edit: {edit} (study time x{scale:g}). Weekly minutes across the plan went from {before} to {after}."
    return StudyPlan(student_id=parent.student_id, version=parent.version + 1, parent_digest=parent.digest(),
                     reason=reason, scale=round(parent.scale * scale, 6), cards=[reason], terms=terms)
