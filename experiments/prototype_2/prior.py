"""Where a skill's ability starts (ARCHITECTURE.md 5.3). Pure functions.

Order of trust: a course grade, then the student's abilities on the skill's prerequisites, then nothing.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from experiments.prototype_2.belief import logit
from experiments.prototype_2.config import Config


@dataclass(frozen=True)
class CourseGrade:
    course_id: str
    grade: float  # 0 to 1
    completed_at: datetime


@dataclass(frozen=True)
class Prior:
    theta: float
    var: float
    source: str  # "grade:<course>", "prereqs", "none"


def from_grade(g: CourseGrade, b_ref: float, now: datetime, cfg: Config) -> Prior:
    """Halfway between the grade and 0.75 on the success scale, anchored at the skill's own typical question.
    The older the grade, the less sure: var grows by var_grade_per_day up to var_max."""
    p = cfg.grade_mid_weight * min(max(g.grade, 0.0), 1.0) + cfg.grade_mid_offset
    days = max(0.0, (now - g.completed_at).total_seconds() / 86400)
    var = min(cfg.var_max, cfg.var_grade + cfg.var_grade_per_day * days)
    return Prior(logit(p) + b_ref, var, f"grade:{g.course_id}")


def initial(b_ref: float, grades: list[CourseGrade], prereq_thetas: list[float], now: datetime, cfg: Config) -> Prior:
    """`grades`: the student's grades in courses that teach this skill. The best one counts (as prototype 1's
    combine_grades), and its own age sets the uncertainty. `prereq_thetas`: abilities already held on the skill's
    prerequisites."""
    if grades:
        best = max(grades, key=lambda g: (g.grade, g.completed_at, g.course_id))
        return from_grade(best, b_ref, now, cfg)
    if prereq_thetas:
        return Prior(sum(prereq_thetas) / len(prereq_thetas), cfg.var_prereq, "prereqs")
    return Prior(b_ref, cfg.var_max, "none")
