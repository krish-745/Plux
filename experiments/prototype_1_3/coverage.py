"""The coverage boundary: what the catalogue can and cannot give a student for their goal.

Computed from data alone, never by a model. Two things are kept apart:
- the **catalogue boundary**: what the catalogue has nothing for (declared on the goal, or a listed
  topic with no course and no material). This decides the coverage level.
- **eligibility limits**: what the catalogue has but this student cannot take (a CGPA cut-off, a
  rejected course). These never lower the level; the topics move to self-paced study.

Levels: full | partial | unreviewed | none. "full" needs a goal that someone has reviewed and
declared complete (`outside_catalogue == []`). A goal nobody has reviewed is "unreviewed", not "full".
"""

from __future__ import annotations

from experiments.prototype_1_3.academic_rules import Registration
from experiments.prototype_1_3.graph import Goal, KnowledgeGraph
from experiments.prototype_1_3.schemas import StudentProfile


def coverage(
    goal: Goal, kg: KnowledgeGraph, profile: StudentProfile, semesters: dict, excluded: dict[str, str],
    *, registration: Registration | None = None,
) -> dict:
    planned = {c for cs in semesters.values() for c in cs}
    done = set(profile.completed_courses)
    via_course, self_paced, no_material = [], [], []
    for t in sorted(goal.targets):
        if any(c in done or c in planned for c in kg.courses_teaching(t)):
            via_course.append(t)
        elif kg.resources_for(t):
            self_paced.append(t)
        else:
            no_material.append(t)

    in_cat = [c for c in sorted(goal.courses) if c in kg.courses]
    courses = {
        "planned": [c for c in in_cat if c in planned],
        "completed": [c for c in in_cat if c in done],
        "not_in_catalogue": [c for c in sorted(goal.courses) if c not in kg.courses],
    }
    limits = []
    for code in sorted(excluded):
        if code not in kg.courses:
            continue
        course = kg.courses[code]
        topics = sorted(set(course.teaches) & set(goal.targets))
        if not topics and code not in goal.courses:
            continue
        limit = {"course": code, "reason": excluded[code], "topics": topics}
        if excluded[code].startswith(("CGPA_BELOW_MIN", "CGPA_UNKNOWN")):
            minor = registration.minor_minimum(course) if registration and " per " in excluded[code] else None
            limit["needs_cgpa"] = minor[0] if minor else course.min_cgpa
            limit["cgpa"] = profile.cgpa if profile.cgpa_known else None
        limits.append(limit)

    covered_any = bool(via_course or self_paced or courses["planned"] or courses["completed"])
    gaps = bool(goal.outside_catalogue) or bool(no_material) or bool(courses["not_in_catalogue"]) or not goal.targets
    if not covered_any:
        level = "none"
    elif gaps:
        level = "partial"
    elif goal.outside_catalogue is None:
        level = "unreviewed"
    else:
        level = "full"
    return {
        "goal": goal.id,
        "level": level,
        "reviewed": goal.outside_catalogue is not None,
        "topics": {"via_course": via_course, "self_paced": self_paced, "no_material": no_material},
        "courses": courses,
        "outside_catalogue": list(goal.outside_catalogue or []),
        "no_topic_map": not goal.targets,
        "milestones_not_scheduled": sorted(goal.milestones),
        "limits": limits,
    }


def statement(cov: dict) -> str:
    """The coverage boundary in plain words. Always built in code, also when an LLM narrates the rest."""
    t = cov["topics"]
    n = len(t["via_course"]) + len(t["self_paced"])
    have = []
    if n:
        have.append(
            f"{n} topic{'s' if n != 1 else ''} ({len(t['via_course'])} through courses, "
            f"{len(t['self_paced'])} as self-paced study)"
        )
    goal_courses = cov["courses"]["planned"] + cov["courses"]["completed"]
    if goal_courses:
        have.append("the course" + ("s " if len(goal_courses) > 1 else " ") + ", ".join(goal_courses))
    missing = list(cov["outside_catalogue"])
    if cov["no_topic_map"]:
        missing.append("a topic-by-topic map for this goal")
    missing += [f"any course or material for {k}" for k in t["no_material"]]
    missing += [f"the course {c}" for c in cov["courses"]["not_in_catalogue"]]

    level = cov["level"]
    if level == "none" and any(lim["reason"].startswith("CGPA_UNKNOWN") for lim in cov["limits"]):
        out = [f"Coverage of {cov['goal']}: none. This plan has no route for this goal yet."]
    elif level == "none":
        out = [
            f"Coverage of {cov['goal']}: none. The catalogue has nothing for this goal yet, "
            "so there is no route to give."
        ]
    elif level == "partial":
        out = [
            f"Coverage of {cov['goal']}: partial. From the catalogue this plan gives you {' and '.join(have)}. "
            f"The catalogue has nothing on: {'; '.join(missing)}. Treat this as a partial route."
        ]
    elif level == "unreviewed":
        out = [
            f"Coverage of {cov['goal']}: not reviewed. The catalogue has {' and '.join(have)} for this goal, "
            "but nobody has recorded whether the goal needs more than that."
        ]
    else:
        out = [f"Coverage of {cov['goal']}: full. The catalogue has everything this goal lists: {' and '.join(have)}."]
    for lim in cov["limits"]:
        topics = ", ".join(lim["topics"]) or "this goal"
        if "needs_cgpa" in lim and lim["cgpa"] is None:
            why = f"needs a CGPA of at least {lim['needs_cgpa']} (your CGPA is unknown)"
        elif "needs_cgpa" in lim:
            why = f"needs a CGPA of {lim['needs_cgpa']} (yours is {lim['cgpa']})"
        elif lim["reason"] == "REJECTED_BY_STUDENT":
            why = "you turned it down"
        else:
            why = f"cannot be planned for you ({lim['reason']})"
        self_paced = bool(lim["topics"])
        if lim["reason"].startswith("CGPA_UNKNOWN"):
            self_paced = self_paced and all(topic in t["self_paced"] for topic in lim["topics"])
        tail = "so those topics are planned as self-paced study" if self_paced else "so it is left out"
        out.append(f"{lim['course']} would cover {topics} but {why}, {tail}.")
    if cov["milestones_not_scheduled"]:
        out.append(
            "Milestones listed for this goal but not scheduled by this plan yet: "
            + ", ".join(cov["milestones_not_scheduled"])
            + "."
        )
    return " ".join(out)
