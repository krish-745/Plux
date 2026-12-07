"""Select the relevant curriculum from the shared planner graph."""

from __future__ import annotations

import copy
import functools
import re
from dataclasses import replace

from experiments.prototype_1_3 import ordinance

MAIN = "cse"
ECONOMICS_NOTE = ("Semesters 7 and 8 carry at least four specialisation electives (R049). A named specialisation "
                  "needs all four from one track; the plan picks the track that serves your goal, else the first complete one.")
PROGRAMME_WORDS = {
    "aids": ("artificial intelligence", "ai & ds", "ai and data science"),
    "cse": ("computer science",),
    "me": ("mechanical",),
    "econ": ("economics",),
}
OTHER_BTECH = "Other B.Tech branch"
CHEMICAL = "B.Tech in Chemical Engineering"
BTECH = re.compile(r"^(?:other\s+)?b\.?\s*tech\b", re.I)
MTECH = "M.Tech"


def key(programme: str | None) -> str | None:
    p = (programme or "").strip().lower()
    if p.startswith(("m.tech", "m tech", "mtech")):
        return None
    if p in PROGRAMME_WORDS:
        return p
    return next((k for k, words in PROGRAMME_WORDS.items() if any(w in p for w in words)), None)


def scope(kg, programme: str | None) -> str:
    loaded = kg.seed.get("programmes_loaded", (MAIN,))
    if key(programme) in loaded:
        return "programme"
    return "shared_btech" if kg.seed.get("course_programmes") and BTECH.search(programme or "") else "goal_only"


def view(kg, programme: str | None):
    """The graph as the student's programme sees it: its own courses, and its name as the catalogue's."""
    seed = getattr(kg, "seed", None) or {}
    cp = seed.get("course_programmes")
    if not cp:
        return kg
    kind = scope(kg, programme)
    v = copy.copy(kg)
    if kind == "programme":
        code = key(programme)
        v.courses = {c: course for c, course in kg.courses.items() if code in cp.get(c, ())}
        v.programme = programme
        return v
    if kind == "shared_btech":
        v.courses = {}
        for code, course in kg.courses.items():
            membership = set(cp.get(code, ()))
            if not {"cse", "me"} <= membership:
                continue
            if (course.course_type == "Core" and course.semester is not None
                    and course.semester <= ordinance.FIRST_YEAR_LAST_SEM):
                v.courses[code] = course
            elif course.course_type == "Open_Elective":
                v.courses[code] = replace(course, elective_slot=None)
        v.programme = programme
        return v
    # Profiles outside all covered degrees can still use the shared goal resources.
    v.courses = {}
    v.programme = None
    return v



def registered_view(kg, profile):
    """Keep existing registrations when a corrected curriculum becomes available."""
    v = view(kg, profile.programme)
    if v is not kg:
        for code in profile.registered_courses:
            if code not in v.courses and code in kg.courses:
                v.courses[code] = replace(kg.courses[code], course_type="Registered", elective_slot=None)
    return v


ACTIVE_FLOOR = 0.60  # verify.ACTIVE_SHARE: weeks that already pass are never touched


def keep_active(week: dict) -> dict:
    """A Mechanical topic often has notes but few questions, so a week can come out reading-heavy and fail the
    engine's own 60%-active rule. Drop reading-only blocks, latest first, until the week is active enough; they move to
    `deferred` (next week's list), so nothing disappears silently."""
    def mins(b, active=None):
        return sum(i["minutes"] for i in b["items"] if active is None or (not i["passive"]) == active)

    blocks = list(week.get("blocks", []))
    total = sum(mins(b) for b in blocks)
    act = sum(mins(b, True) for b in blocks)
    for b in reversed(list(blocks)):
        if not total or act / total >= ACTIVE_FLOOR:
            break
        if mins(b, True) == 0:
            blocks.remove(b)
            total -= mins(b)
            week.setdefault("deferred", []).append(b["micro"])
    if len(blocks) != len(week.get("blocks", [])):
        week = {**week, "blocks": blocks, "minutes": total}
    return week


_installed = False


def install() -> None:
    global _installed
    if _installed:
        return
    from experiments.prototype_1_3 import macro, micro, orchestrator, verify

    req = macro.requirements

    @functools.wraps(req)
    def requirements(profile, kg):
        return req(profile, view(kg, profile.programme))

    vp = verify.verify_plan

    @functools.wraps(vp)
    def verify_plan(plan, profile, kg, states, rules):
        return vp(plan, profile, registered_view(kg, profile), states, rules)

    sm = macro.solve_macro

    @functools.wraps(sm)
    def solve_macro(profile, goal, kg, *a, **kw):  # credit caps, cores and slots: the student's own programme only
        return sm(profile, goal, registered_view(kg, profile), *a, **kw)

    bw = micro.build_week

    @functools.wraps(bw)
    def build_week(*a, **kw):
        return keep_active(bw(*a, **kw))

    micro.build_week = build_week
    macro.requirements = requirements
    macro.solve_macro = solve_macro

    from prototype.api import core_loop_semester

    cs = core_loop_semester.solve_macro

    @functools.wraps(cs)
    def core_loop_solve(profile, goal, kg, *a, **kw):  # the same programme view for the core loop's degree rules
        return cs(profile, goal, registered_view(kg, profile), *a, **kw)

    cv = core_loop_semester.verify_plan

    @functools.wraps(cv)
    def core_loop_verify(plan, profile, kg, states, rules):  # every saved plan is checked by the core loop's rules
        return cv(plan, profile, registered_view(kg, profile), states, rules)

    macro.SEMESTER_SOLVER = core_loop_solve
    verify.verify_plan = verify_plan  # the old checks, used only with P1_SEMESTER_PLANNER=p1_3
    verify.PLAN_VERIFIER = core_loop_verify
    orchestrator.verify_plan = verify.check_plan
    _installed = True
