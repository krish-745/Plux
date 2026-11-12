"""Plan verifier (Module 10's verify_plan), kept independent: it imports neither the solver nor OR-Tools.

It re-checks every rule from the catalogue and the profile alone. An empty list means the plan is valid.
"""

from __future__ import annotations

from experiments.prototype_1.graph import KnowledgeGraph
from experiments.prototype_1.schemas import SkillKTState, StudentProfile

ACTIVE_SHARE = 0.60


def _offered(offered: str, sem: int) -> bool:
    return offered == "Both" or (offered == "Odd") == (sem % 2 == 1)


def verify_plan(
    plan: dict, profile: StudentProfile, kg: KnowledgeGraph, states: dict[str, SkillKTState], rules: dict
) -> list[str]:
    v: list[str] = []
    sems = {int(s): cs for s, cs in plan.get("semesters", {}).items()}
    placed: dict[str, int] = {}
    for s, cs in sorted(sems.items()):
        if not profile.current_semester <= s <= profile.last_semester:
            v.append(f"semester {s} is outside the student's remaining semesters")
        credits = 0
        for c in cs:
            if c not in kg.courses:
                v.append(f"unknown course {c}")
                continue
            if c in placed:
                v.append(f"{c} planned twice")
            placed[c] = s
            course = kg.courses[c]
            credits += course.credits
            if not _offered(course.semester_offered, s):
                v.append(f"{c} is not offered in semester {s} ({course.semester_offered})")
            if profile.cgpa < course.min_cgpa:
                v.append(f"{c} needs CGPA {course.min_cgpa}")
            if c in profile.completed_courses:
                v.append(f"{c} already completed")
            if c in profile.locked_out_nodes:
                v.append(f"{c} was rejected by the student")
        cap = profile.next_sem_credit_headroom if s == profile.current_semester else rules["max_credits_per_sem"]
        if credits > cap:
            v.append(f"semester {s}: {credits} credits over the cap of {cap}")
    for c, s in placed.items():
        if c not in kg.courses:
            continue
        for p in kg.courses[c].prereqs:
            if p in profile.completed_courses:
                continue
            if p not in placed or placed[p] >= s:
                v.append(f"{c} in semester {s} needs {p} first")
    electives = sum(1 for c in placed if c in kg.courses and kg.courses[c].course_type == "Open_Elective")
    if electives > profile.remaining_open_electives:
        v.append(f"{electives} open electives, only {profile.remaining_open_electives} slots")
    pairs = {tuple(sorted(p)) for p in list(profile.mutex_course_pairs) + kg.mutex}
    for a, b in pairs:
        if a in placed and b in placed and placed[a] == placed[b]:
            v.append(f"{a} and {b} cannot be taken in the same semester")

    week = plan.get("week", {})
    total = active = 0
    order = []
    for b in week.get("blocks", []):
        m = b["micro"]
        if m not in kg.micro:
            v.append(f"unknown micro-topic {m}")
            continue
        if states[m].proficiency_demonstrated and b["reason"] != "BRIDGE_VERIFY":
            v.append(f"{m} is already proven but planned again")
        order.append(m)
        for i in b["items"]:
            if i["id"] not in kg.resources:
                v.append(f"unknown resource {i['id']}")
            total += i["minutes"]
            active += 0 if i["passive"] else i["minutes"]
    if total > profile.weekly_hours_available * 60:
        v.append(f"week uses {total} minutes, budget {profile.weekly_hours_available * 60:.0f}")
    if total and active / total < ACTIVE_SHARE:
        v.append(f"active practice is {active / total:.0%} of the week, under {ACTIVE_SHARE:.0%}")
    pos = {m: i for i, m in enumerate(order)}
    for m in order:
        for p in kg.direct_prereqs(m):
            if p in pos and pos[p] > pos[m]:
                v.append(f"{m} is planned before its prerequisite {p}")
    return sorted(set(v))
