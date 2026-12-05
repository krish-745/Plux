"""R-022 fit band: how much of a goal the student's own courses cover, computed by code (never by a model).

band = (goal weight of the skills some course in the student's programme teaches) / (all the goal's weight).
The goal's outside material (founder and design graphs) is never taught by a course, so it counts in the total and
never in the covered part. A skill counts as taught at depth 0.5 or more, the same cut the planner and onboarding use.

Each uncovered skill the goal weighs 0.7 or more gets sourced actions when available. Otherwise it keeps the
shortest-resource estimate (30 minutes when none). The sum is stated as extra hours.
The engine's own weekly plan is not touched here; the steps are an overlay the app shows beside it (see loop_router).
"""

from __future__ import annotations

from typing import Callable

TAUGHT_AT = 0.5
STEP_MIN_WEIGHT = 0.7
DEFAULT_STEP_MINUTES = 30
SHOWN_STEPS = 12


def compute(courses: dict, targets: dict[str, float], ext: dict[str, float], minutes_for: Callable[[str], float],
            weekly_hours: float | None = None, *, actions_for: Callable[[str], list[dict]] | None = None) -> dict:
    """courses: the student's programme's catalogue ({code: obj with .teaches}); targets: skill -> weight for the
    goal's course-taught skills; ext: the goal's outside skills -> weight."""
    taught = {m for c in courses.values() for m, d in c.teaches.items() if d >= TAUGHT_AT}
    allw = {**{m: float(w) for m, w in targets.items()}, **{m: float(w) for m, w in ext.items() if m not in targets}}
    total = sum(allw.values())
    if not allw or total <= 0:
        return {"band": None, "percent": None, "covered_n": 0, "total_n": 0, "outside_steps": [], "outside_more": 0,
                "extra_hours": 0.0, "extra_weeks": None}
    covered = {m for m in allw if m in taught and m not in ext}
    got = sum(allw[m] for m in covered)
    missing = sorted((m for m in allw if m not in covered and allw[m] >= STEP_MIN_WEIGHT), key=lambda m: (-allw[m], m))
    steps = []
    for skill in missing:
        actions = actions_for(skill) if actions_for else []
        if not actions:
            minutes = minutes_for(skill)
            actions = [{"minutes": int(minutes or DEFAULT_STEP_MINUTES), "default": not minutes}]
        steps.extend({"skill": skill, "weight": round(allw[skill], 3), **action} for action in actions)
    hours = round(sum(s["minutes"] for s in steps) / 60.0, 1)
    band = round(got / total, 3)
    return {"band": band, "percent": round(band * 100), "covered_n": len(covered), "total_n": len(allw),
            "outside_steps": steps[:SHOWN_STEPS], "outside_more": max(0, len(steps) - SHOWN_STEPS),
            "extra_hours": hours,
            "extra_weeks": round(hours / weekly_hours, 1) if weekly_hours else None}


def words(r: dict, goal_name: str) -> str:
    if r["band"] is None:
        return f"We have no skills on file for {goal_name} yet, so there is no fit band."
    s = f"Your courses cover about {r['percent']}% of what {goal_name} needs."
    if r["extra_hours"]:
        s += f" The rest is outside your courses: about {r['extra_hours']:g} extra hours."
    return s


def _minutes_for(kg) -> Callable[[str], float]:
    def f(micro: str) -> float:
        ms = [r.minutes for r in kg.resources_for(micro) if getattr(r, "minutes", None)]
        return min(ms, default=0)
    return f


def for_student(w, profile) -> dict:
    """The band for one student's programme and goal, in the engine's world `w`."""
    from prototype.api import programmes, source_material
    from prototype.api.explain import goal_name, topic_name

    kg = w.kg
    goal = kg.goals.get(profile.goal_id)
    targets = dict(getattr(goal, "weights", {}) or {}) if goal else {}
    targets = {m: targets.get(m, 1.0) for m in (goal.targets if goal else {})}
    ext = dict(kg.ext_goal_targets.get(profile.goal_id, {}))
    seed = getattr(kg, "seed", None) or {}
    own = programmes.key(profile.programme)
    known = own in seed.get("programmes_loaded", (programmes.MAIN,))
    r = compute(programmes.view(kg, profile.programme).courses, targets, ext, _minutes_for(kg), profile.weekly_hours_available,
                actions_for=lambda skill: source_material.outside_steps(skill, profile.preferred_modalities))
    for s in r["outside_steps"]:
        s["name"] = topic_name(s["skill"])
    gname = goal_name(profile.goal_id)
    note = ""
    if known and own == "econ":
        note = programmes.ECONOMICS_NOTE
    elif not known:
        note = "The fit estimate uses the curriculum available for your route."
    description = " ".join(filter(None, (words(r, gname), note)))
    r.update(goal_id=profile.goal_id, goal=gname, programme=profile.programme, programme_on_file=known,
             words=description)
    return r
