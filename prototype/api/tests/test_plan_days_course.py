"""/plan/days names each session's real course (code and name) from the semester view's topic -> course mapping, or
the student's goal for a topic none of their courses teach. Never the placeholder word "Course"."""

from __future__ import annotations

from types import SimpleNamespace

from prototype.api import programmes, topic_course


def test_every_session_names_a_real_course_or_the_goal(client):
    from prototype.api.engine import world

    w = world()
    seen = 0
    for sid in ["S026", "S028", *[s["id"] for s in client.get("/api/students").json()[:4]]]:
        days = client.get(f"/api/students/{sid}/plan/days")
        if days.status_code != 200:
            continue
        p = w.profile(sid)
        courses = programmes.view(w.kg, p.programme).courses
        for d in days.json()["days"]:
            for s in d["sessions"]:
                seen += 1
                assert s["course"] and s["course"] != "Course", s
                if s["course_kind"] == "course":
                    assert courses[s["course_code"]].teaches.get(s["card"], 0) > 0, s
                else:
                    assert s["course_kind"] == "goal" and s["course_code"] is None, s
    assert seen, "some sessions were placed"


def _w(registered=(), planned=None, completed=()):
    courses = {"A1": SimpleNamespace(teaches={"heap": 0.4}), "B2": SimpleNamespace(teaches={"heap": 0.9}),
               "C3": SimpleNamespace(teaches={"graph": 1.0})}
    p = SimpleNamespace(registered_courses=list(registered), completed_courses=dict.fromkeys(completed),
                        current_semester=5, programme=None, goal_id=None)
    plan = {"semesters": planned or {}}
    return SimpleNamespace(kg=SimpleNamespace(courses=courses, seed={}), profile=lambda sid: p,
                           latest=lambda sid: (1, plan)), courses


def test_a_course_this_term_wins_then_the_plan_then_finished_courses():
    w, courses = _w(registered=["A1"], planned={"6": ["B2"]})
    assert topic_course.course_of(w, "s", "heap", courses) == "A1"  # registered, though B2 goes deeper
    w, courses = _w(planned={"4": ["A1"], "6": ["B2"]})
    assert topic_course.course_of(w, "s", "heap", courses) == "B2"  # semester 4 is behind them
    w, courses = _w(completed=["A1", "B2"])
    assert topic_course.course_of(w, "s", "heap", courses) == "B2"  # the deeper one
    assert topic_course.course_of(w, "s", "trie", courses) is None
