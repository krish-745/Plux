"""Exam revision planner: a day-by-day topic plan between today and the last exam (revision.py)."""

import os
from datetime import UTC, date, datetime, timedelta

import pytest

from experiments.core_loop_final.core import SkillState
from experiments.core_loop_final.engine import CoreLoop
from experiments.core_loop_final.revision import GRADE_TARGETS, Exam, plan
from experiments.core_loop_final.store import MemoryStore

NOW = datetime(2026, 12, 1, 8, tzinfo=UTC)


def exam(eid, course, day, start=9, end=12):
    on = date(2026, 12, day)
    return Exam(id=eid, course_id=course,
                starts_at=datetime(on.year, on.month, on.day, start, tzinfo=UTC),
                ends_at=datetime(on.year, on.month, on.day, end, tzinfo=UTC))


def proven(skill, last_review_days_ago, reviews=1):
    """A proven skill whose card has `reviews` GOOD reviews, the last one `last_review_days_ago` before NOW."""
    last = NOW - timedelta(days=last_review_days_ago)
    card = [((last - timedelta(days=3 * (reviews - 1 - i))).isoformat(), 3) for i in range(reviews)]
    return SkillState("l", skill, status="proven", retention="retained", card=card)


def every_day(minutes, days=20):
    return {NOW.date() + timedelta(days=i): minutes for i in range(days)}


def sessions(result):
    return [(d["date"], s) for d in result["days"] for s in d["sessions"]]


def by_exam(result, eid):
    return next(e for e in result["exams"] if e["exam_id"] == eid)


def test_topics_split_into_learn_revise_and_safe():
    states = {"fresh": proven("fresh", 1, reviews=6), "faded": proven("faded", 60),
              "new": SkillState("l", "new"), "half": SkillState("l", "half", status="practising")}
    out = plan([exam("e1", "C1", 8)], {"C1": ["fresh", "faded", "new", "half", "untouched"]}, states,
               every_day(240), NOW, target_grade="A")
    topics = by_exam(out, "e1")["topics"]
    assert topics["learn"] == ["half", "new", "untouched"]
    assert topics["revise"] == ["faded"]
    assert topics["safe"] == ["fresh"]


def test_never_plans_on_or_after_the_exam_day_and_respects_capacity():
    exams = [exam("e1", "C1", 4), exam("e2", "C2", 6, start=14, end=17)]
    avail = every_day(120)
    out = plan(exams, {"C1": [f"a{i}" for i in range(6)], "C2": [f"b{i}" for i in range(6)]}, {}, avail, NOW)
    for day, s in sessions(out):
        e = by_exam(out, s["exam_id"])
        assert date.fromisoformat(day) < datetime.fromisoformat(e["starts_at"]).date()
    for d in out["days"]:
        assert d["planned_minutes"] <= max(0, d["available_minutes"] - d["exam_minutes"])
        assert d["planned_minutes"] == sum(s["minutes"] for s in d["sessions"])


def test_exam_hours_are_taken_out_of_that_days_time():
    out = plan([exam("e1", "C1", 3), exam("e2", "C2", 5)], {"C1": ["a"], "C2": [f"b{i}" for i in range(10)]},
               {}, every_day(200), NOW)
    exam_day = next(d for d in out["days"] if d["date"] == "2026-12-03")
    assert exam_day["exam_minutes"] == 180
    assert exam_day["planned_minutes"] <= 20


def test_the_day_before_an_exam_goes_to_that_course_first():
    exams = [exam("e1", "C1", 4), exam("e2", "C2", 5)]
    out = plan(exams, {"C1": [f"a{i}" for i in range(8)], "C2": [f"b{i}" for i in range(8)]}, {},
               every_day(60), NOW)
    eve = next(d for d in out["days"] if d["date"] == "2026-12-03")
    assert eve["sessions"] and eve["sessions"][0]["course_id"] == "C1"


def test_every_topic_that_needs_work_is_planned_or_reported():
    exams = [exam("e1", "C1", 3)]
    topics = [f"a{i}" for i in range(20)]
    out = plan(exams, {"C1": topics}, {}, every_day(60), NOW)
    e = by_exam(out, "e1")
    planned = {s["skill_id"] for _, s in sessions(out) if s["kind"] == "learn"}
    unplaced = {u["skill_id"] for u in e["unplaced"]}
    assert planned | unplaced == set(topics) and not planned & unplaced
    assert e["shortfall_minutes"] == sum(u["minutes"] for u in e["unplaced"]) > 0


def test_ample_time_brings_every_topic_to_the_target_on_exam_day():
    states = {"faded": proven("faded", 60), "new": SkillState("l", "new")}
    out = plan([exam("e1", "C1", 15)], {"C1": ["faded", "new"]}, states, every_day(120), NOW, target_grade="A")
    e = by_exam(out, "e1")
    assert e["below_target"] == []
    assert all(r >= GRADE_TARGETS["A"] for r in e["predicted_recall"].values())
    assert any(s["kind"] == "follow_up" for _, s in sessions(out)), "a new topic needs spaced follow-ups"


def test_a_higher_target_grade_never_plans_less():
    states = {f"p{i}": proven(f"p{i}", 10 + 5 * i, reviews=2) for i in range(6)}
    course = {"C1": sorted(states)}
    minutes = {g: sum(s["minutes"] for _, s in sessions(plan([exam("e1", "C1", 12)], course, states,
                                                               every_day(240), NOW, target_grade=g)))
               for g in ("A", "B", "C")}
    assert GRADE_TARGETS["A"] > GRADE_TARGETS["B"] > GRADE_TARGETS["C"]
    assert minutes["A"] >= minutes["B"] >= minutes["C"]
    assert minutes["A"] > minutes["C"]


def test_a_topic_shared_by_two_courses_counts_its_earlier_revision():
    states = {"shared": proven("shared", 40, reviews=2)}
    out = plan([exam("e1", "C1", 6), exam("e2", "C2", 7)], {"C1": ["shared"], "C2": ["shared"]}, states,
               every_day(120), NOW)
    assert by_exam(out, "e2")["predicted_recall"]["shared"] >= GRADE_TARGETS["A"]


def test_past_exams_are_listed_and_not_planned():
    out = plan([exam("old", "C1", 1, start=6, end=7), exam("e1", "C2", 5)], {"C1": ["a"], "C2": ["b"]}, {},
               every_day(120), NOW)
    assert out["past_exams"] == ["old"]
    assert all(s["exam_id"] != "old" for _, s in sessions(out))


def test_bad_input_is_refused():
    with pytest.raises(ValueError):
        exam("e1", "C1", 5, start=12, end=9)
    with pytest.raises(ValueError):
        plan([exam("e1", "C1", 5), exam("e1", "C2", 6)], {"C1": [], "C2": []}, {}, {}, NOW)
    with pytest.raises(ValueError):
        plan([exam("e1", "C1", 5)], {}, {}, {}, NOW)
    with pytest.raises(ValueError):
        plan([exam("e1", "C1", 5)], {"C1": []}, {}, {}, NOW, target_grade="Z")


def test_same_input_same_plan():
    args = ([exam("e1", "C1", 6), exam("e2", "C2", 8)], {"C1": list("abcdef"), "C2": list("ghijkl")}, {},
            every_day(90), NOW)
    assert plan(*args) == plan(*args)


def test_core_loop_plans_from_the_learners_stored_state():
    store = MemoryStore()
    st = proven("faded", 60)
    store.save_skill(st, None)
    loop = CoreLoop(store)
    out = loop.revision_plan("l", [exam("e1", "C1", 10)], {"C1": ["faded", "new"]}, every_day(120), NOW)
    topics = by_exam(out, "e1")["topics"]
    assert topics["revise"] == ["faded"] and topics["learn"] == ["new"]


def test_course_topics_come_from_the_knowledge_graph_in_postgres():
    psycopg = pytest.importorskip("psycopg")
    from experiments.core_loop_final.planner.store import KG
    from experiments.core_loop_final.revision import course_topics

    url = os.environ.get("CORE_LOOP_TEST_DB") or os.environ.get("DATABASE_URL") \
        or "postgresql://funda:funda@127.0.0.1:5434/funda"
    try:
        conn = psycopg.connect(url, connect_timeout=3)
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"no Postgres at {url.split('@')[-1]}: {exc}")
    with conn:
        row = conn.execute("SELECT course_id FROM kg_skills GROUP BY 1 ORDER BY count(*) DESC, 1 LIMIT 1").fetchone()
        if row is None:
            pytest.skip("knowledge graph is empty")
        kg = KG(conn)
        topics = course_topics(kg, [row[0]])
        assert topics[row[0]] and set(topics[row[0]]) == set(kg.course_skills(row[0]))
        out = plan([exam("e1", row[0], 20)], topics, {}, every_day(600, 25), NOW)
        e = by_exam(out, "e1")
        assert set(e["topics"]["learn"]) == set(topics[row[0]])


def test_a_topic_is_never_learned_before_its_prerequisite():
    from experiments.core_loop_final.revision import _prerequisites_first
    pre = {"a": ["c"], "b": ["a"], "c": []}
    assert _prerequisites_first(["b", "a", "c"], pre) == ["c", "a", "b"]
    assert _prerequisites_first(["x", "y"], {"x": ["y"], "y": ["x"]}) == ["x", "y"], "a cycle still ends"
    out = plan([exam("e1", "C1", 10)], {"C1": ["b", "a", "c"]}, {}, every_day(30), NOW, prerequisites=pre)
    first_day = {s["skill_id"]: day for day, s in sessions(out) if s["kind"] == "learn"}
    assert first_day["c"] <= first_day["a"] <= first_day["b"]


def test_stuck_topics_are_flagged_and_today_is_listed():
    stuck = SkillState("l", "s", status="practising")
    stuck.stuck = True  # set after init: the stuck detector's field may not be on SkillState yet
    states = {"s": stuck}
    out = plan([exam("e1", "C1", 5)], {"C1": ["s", "t"]}, states, every_day(120), NOW)
    learn = {s["skill_id"]: s for _, s in sessions(out) if s["kind"] == "learn"}
    assert learn["s"].get("stuck") is True and "stuck" not in learn["t"]
    assert out["today"] == out["days"][0]["sessions"] and out["days"][0]["date"] == NOW.date().isoformat()


def test_availability_comes_from_the_weekly_plan_row():
    from experiments.core_loop_final.revision import availability_from
    row = {"weekly_minutes": 700, "day_overrides": {"2026-12-02": 0}}
    out = availability_from(row, date(2026, 12, 1), date(2026, 12, 3))
    assert out == {date(2026, 12, 1): 100, date(2026, 12, 2): 0, date(2026, 12, 3): 100}
    assert availability_from(None, date(2026, 12, 1), date(2026, 12, 3)) == {}


def test_the_core_loop_plans_from_the_saved_timetable():
    store = MemoryStore()
    store.save_skill(proven("faded", 60), None)
    loop = CoreLoop(store)
    topics = lambda ids: {"C1": ("faded", "new")}  # noqa: E731
    with pytest.raises(ValueError):
        loop.revision_plan_for("l", NOW, topics, availability=every_day(120))
    with pytest.raises(ValueError):
        loop.save_exam_timetable("l", [exam("e1", "C9", 10)], "A", NOW, known_courses={"C1"})
    saved = loop.save_exam_timetable("l", [exam("e1", "C1", 10)], "B", NOW, known_courses={"C1"})
    assert saved["target_grade"] == "B" and saved["exams"][0]["course_id"] == "C1"
    assert loop.exam_timetable("l") == saved
    out = loop.revision_plan_for("l", NOW, topics, availability=every_day(120))
    assert out["target_grade"] == "B" and out["target_grade_source"] == "saved"
    assert out["exams"][0]["topics"] == {"learn": ["new"], "revise": ["faded"], "safe": []}
    assert loop.revision_plan_for("l", NOW, topics, availability=every_day(120),
                                  target_grade="C")["target_grade_source"] == "request"


def test_saved_weekly_hours_are_used_when_no_availability_is_sent():
    store = MemoryStore()
    if not hasattr(store, "save_availability"):
        pytest.skip("this store keeps no weekly hours (the weekly-plan bridge adds them)")
    loop = CoreLoop(store)
    loop.save_exam_timetable("l", [exam("e1", "C1", 10)], None, NOW)
    topics = lambda ids: {"C1": ("a",)}  # noqa: E731
    with pytest.raises(ValueError):
        loop.revision_plan_for("l", NOW, topics)
    store.save_availability("l", "a1", NOW - timedelta(days=1), 840, {})
    assert loop.revision_plan_for("l", NOW, topics)["days"][0]["available_minutes"] == 120


def test_exam_days_are_counted_in_the_learners_timezone():
    from zoneinfo import ZoneInfo
    ist = ZoneInfo("Asia/Kolkata")
    # 01:00 on 8 Dec in India is still 7 Dec in UTC: the 7th must stay a study day for it.
    e = Exam(id="e1", course_id="C1", starts_at=datetime(2026, 12, 8, 1, tzinfo=ist),
             ends_at=datetime(2026, 12, 8, 3, tzinfo=ist))
    now = datetime(2026, 12, 6, 9, tzinfo=ist)
    avail = {date(2026, 12, 6): 0, date(2026, 12, 7): 60}
    out = plan([e], {"C1": ["a"]}, {}, avail, now)
    assert [d["date"] for d in out["days"] if d["sessions"]] == ["2026-12-07"]
    with pytest.raises(ValueError):
        plan([e], {"C1": ["a"]}, {}, avail, now.replace(tzinfo=None))


def test_short_time_still_revises_what_the_learner_already_knows():
    states = {f"p{i}": proven(f"p{i}", 60) for i in range(3)}
    course = {"C1": sorted(states) + [f"n{i}" for i in range(30)]}
    out = plan([exam("e1", "C1", 4)], course, states, every_day(60), NOW)
    revised = {s["skill_id"] for _, s in sessions(out) if s["kind"] == "revise"}
    assert revised == set(states), "cheap revision of proven topics comes before learning that cannot all fit"
    assert by_exam(out, "e1")["shortfall_minutes"] > 0
