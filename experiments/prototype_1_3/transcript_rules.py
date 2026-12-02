"""The transcript rules (T043) for this engine: small, pure, config-driven. No state, no model, no I/O.

Numbers come from `app.planner.transcript_config`, the one config row the team agreed (explained in
app/planner/TRANSCRIPT_RULES.md); none is repeated here. Two places call this module:
  micro.build_week  : a course lesson gets more or fewer minutes by the grades of that course's prerequisites
  macro._Model      : near the CGPA floor, no extra credits beyond the programme and fewer open electives

A grade is a hint, never proof (PRN-01): nothing here touches a skill state, and a lesson is never dropped, so the
topic still has to be checked.
"""

from __future__ import annotations

from app.planner.transcript_config import CONFIG
from experiments.prototype_1_3.realdata import UNKNOWN_GRADE


def band(grade: float) -> str:
    if grade < CONFIG.pass_grade:
        return "failed"
    if grade < CONFIG.low_grade:
        return "low"
    return "high" if grade >= CONFIG.high_grade else "mid"


def lesson_pct(course: str, kg, profile) -> tuple[int, list[str]]:
    """Percent change to a course's lesson minutes, with the reasons. One rule: if any prerequisite grade is low,
    the lesson takes the config's boost longer (once, however many are low: a weak foundation is weak); if none is
    low and any is high, it takes the config's cut less. A grade the student did not show (stored as UNKNOWN_GRADE)
    says nothing, so it is not counted."""
    c = kg.courses.get(course)
    graded = {pre: profile.completed_courses[pre] for pre in sorted(c.prereqs if c else [])
              if pre in profile.completed_courses and profile.completed_courses[pre] != UNKNOWN_GRADE}
    low = [p for p, g in graded.items() if band(g) == "low"]
    high = [p for p, g in graded.items() if band(g) == "high"]
    if low:
        return CONFIG.low_boost_pct, [f"{p} grade {graded[p]:g} is below {CONFIG.low_grade:g}" for p in low]
    if high:
        return -CONFIG.high_cut_pct, [f"{p} grade {graded[p]:g} is at or above {CONFIG.high_grade:g}" for p in high]
    return 0, []


def scale_bundle(block: dict, pct: int, why: list[str]) -> dict:
    """The block with every item's minutes scaled by pct (so the active share stays), and the reason on it."""
    if not pct:
        return block
    items = [{**i, "minutes": max(1, (i["minutes"] * (100 + pct) + 50) // 100)} for i in block["items"]]
    return {**block, "items": items, "time_change": {"pct": pct, "because": why}}


def near_floor(profile) -> bool:
    """CGPA under floor + margin. A student who did not disclose it is not treated as near (it is a placeholder)."""
    return bool(profile.cgpa_known) and profile.cgpa < CONFIG.cgpa_floor + CONFIG.near_floor_margin


def extra_credit_limit(profile, limit):
    """No overload near the floor: extra credits (beyond the programme's own) stay within a normal load."""
    if limit is not None and near_floor(profile):
        return min(limit, CONFIG.normal_load_credits)
    return limit


def open_elective_limit(profile) -> int:
    """Fewer electives near the floor."""
    if near_floor(profile):
        return min(profile.remaining_open_electives, CONFIG.max_electives_near_floor)
    return profile.remaining_open_electives
