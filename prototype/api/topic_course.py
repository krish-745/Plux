"""Which course a topic belongs to for one student, from the same topic -> course mapping the semester view's feeds
use (the programme's view of each course's `teaches`).

In order: a course they are registered in this semester, then the plan's courses (current semester first, then
later ones), then courses they finished; among several, the one that covers the topic most deeply (code breaks a
tie). A topic none of their courses teach (an outside or goal topic) belongs to their goal. None only when neither
holds; callers never print a placeholder word in its place.
"""

from __future__ import annotations


def _codes(w, sid: str, p) -> list[list[str]]:
    groups = [list(p.registered_courses)]
    try:
        plan = w.latest(sid)[1]
        sems = sorted(((int(s), codes) for s, codes in (plan.get("semesters") or {}).items()), key=lambda x: x[0])
        groups.append([c for s, codes in sems if s >= p.current_semester for c in codes])
    except KeyError:  # no plan yet
        pass
    groups.append(sorted(p.completed_courses))
    return groups


def course_of(w, sid: str, topic: str, courses=None, groups=None) -> str | None:
    """The code of the student's course that teaches `topic`, or None."""
    from prototype.api import programmes

    p = w.profile(sid)
    courses = courses if courses is not None else programmes.view(w.kg, p.programme).courses
    for codes in groups if groups is not None else _codes(w, sid, p):
        teach = sorted((-courses[c].teaches.get(topic, 0.0), c) for c in codes if c in courses)
        if teach and teach[0][0] < 0:
            return teach[0][1]
    return None


def labeller(w, sid: str):
    """label(topic) -> {"course", "course_code", "course_kind"} for many topics of one student, reading the
    profile, plan and course view once."""
    from prototype.api import kg_read, programmes
    from prototype.api.explain import goal_name

    p = w.profile(sid)
    courses = programmes.view(w.kg, p.programme).courses
    groups = _codes(w, sid, p)
    names = kg_read.course_names()
    goal = goal_name(p.goal_id) if p.goal_id else None

    def label(topic: str) -> dict:
        code = course_of(w, sid, topic, courses, groups)
        if code:
            c = courses.get(code) or w.kg.courses.get(code)
            name = (names.get(code) or {}).get("name") or (c.title if c else None) or code
            return {"course": name, "course_code": code, "course_kind": "course"}
        if goal:
            return {"course": goal, "course_code": None, "course_kind": "goal"}
        return {"course": None, "course_code": None, "course_kind": None}

    return label
