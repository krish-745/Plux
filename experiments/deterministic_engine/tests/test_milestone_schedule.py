"""T174 regression coverage, using the package's synthetic SQLite fixtures."""

from datetime import date

import pytest

from app.domain import BlockedMilestone, Infeasibility, PlanContent, PlanRequest, SkillMilestone
from app.llm.schemas import RuleKind, RuleSpec
from app.models import Calendar, Offering
from app.planner.conflicts import plan_or_explain
from app.service import create_plan
from app.validator.check import validate_plan


def skill_milestone(kind, skill, within_terms):
    return SkillMilestone(kind=kind, id="target", name="Synthetic milestone", goal_id="G-SDE",
                          skill_id=skill, within_terms=within_terms)


def feasible(session, graph, req):
    result = plan_or_explain(session, graph, req)
    assert isinstance(result, PlanContent)
    assert validate_plan(session, req, result) == []
    return result


@pytest.fixture
def enabled(monkeypatch):
    monkeypatch.setenv("FUNDA_MILESTONES", "1")


def test_project_moves_the_plan(enabled, session, graph):
    req = PlanRequest(student_id="stu-a", goal_ids=["G-SDE"])
    base = feasible(session, graph, req)
    assert "HS201" not in {item.course_code for item in base.items}

    req.milestones = [skill_milestone("project", "S-USER", 2)]
    scheduled = feasible(session, graph, req)
    assert [(item.course_code, item.term) for item in scheduled.items if item.course_code == "HS201"] == [
        ("HS201", 4)
    ]
    target = next(m for m in scheduled.milestones if m.milestone_id == "target")
    assert (target.kind, target.status, target.met_by) == ("project", "met", "HS201")


def test_unreachable_milestone_keeps_the_rest_valid(enabled, session, graph):
    req = PlanRequest(student_id="stu-a", goal_ids=["G-SDE"],
                      rules=[RuleSpec(kind=RuleKind.avoid_course, course_code="CS202")],
                      milestones=[skill_milestone("internship", "S-TXN", 2)])
    stored = create_plan(session, graph, req)
    assert stored.validator["ok"] and stored.plan is not None
    assert all(item.course_code != "CS202" for item in stored.plan.items)
    target = next(m for m in stored.plan.milestones if m.milestone_id == "target")
    assert (target.name, target.status, target.reason_code) == (
        "Synthetic milestone", "unreachable", "constraint_conflict",
    )
    assert target.note
    missing = stored.plan.model_copy(update={"milestones": [m for m in stored.plan.milestones if m != target]})
    assert {v.kind for v in validate_plan(session, req, missing)} == {"milestone"}


def test_conflicting_milestones_preserve_earlier_admission(enabled, session, graph):
    session.get(Offering, ("CS301", 3)).timeslot_id = "MWF-11"
    project = skill_milestone("project", "S-SDLC", 1).model_copy(update={"id": "a-project"})
    interview = skill_milestone("internship", "S-INTERVIEW", 1)
    req = PlanRequest(student_id="stu-a", goal_ids=["G-SDE"], milestones=[interview],
                      rules=[RuleSpec(kind=RuleKind.avoid_course, course_code="OC102")])
    one = feasible(session, graph, req)
    assert next(m for m in one.milestones if m.milestone_id == "target").met_by == "CS306"

    req.milestones = [interview, project]
    both = feasible(session, graph, req)
    by_id = {m.milestone_id: m for m in both.milestones}
    assert by_id["a-project"].met_by == "CS301"
    assert by_id["target"].reason_code == "constraint_conflict"
    assert by_id["MS-SDE-INTERVIEW"].status == "met"


def test_calendar_routes_around_exam_and_booking_days(enabled, session, graph):
    req = PlanRequest(student_id="stu-a", goal_ids=["G-SDE"])
    base = feasible(session, graph, req)
    exams = BlockedMilestone(kind="exam_window", id="exam", name="Exam window",
                             start_date=date(2026, 7, 20), end_date=date(2026, 7, 22))
    booking = BlockedMilestone(kind="booking", id="booking", name="Offline booking",
                               start_date=date(2026, 7, 23), end_date=date(2026, 7, 23))
    req.milestones = [exams, booking]
    scheduled = feasible(session, graph, req)
    assert scheduled.blocked_windows == [booking, exams]
    before = next(item for item in base.items if item.course_code == "CS201")
    after = next(item for item in scheduled.items if item.course_code == "CS201")
    assert (before.study_day, after.study_day) == (date(2026, 7, 21), date(2026, 7, 28))
    for block in (exams, booking):
        assert all(not block.start_date <= item.study_day <= block.end_date for item in scheduled.items)
        bad_items = [item.model_copy(update={"study_day": block.end_date}) if item == after else item
                     for item in scheduled.items]
        bad_plan = scheduled.model_copy(update={"items": bad_items})
        assert {v.kind for v in validate_plan(session, req, bad_plan)} == {"calendar"}


@pytest.mark.parametrize(("kind", "reason"), [
    ("exam_window", "conflicts_with_exam_window"),
    ("booking", "conflicts_with_booking"),
])
def test_blocked_deadline_is_reported_with_its_cause(enabled, session, graph, kind, reason):
    # The only Monday in term 3 is blocked. Tuesday offerings still fit, but
    # CS301 cannot be taken by the exam milestone's deadline.
    session.get(Calendar, 3).end_date = "2026-07-21"
    req = PlanRequest(student_id="stu-a", goal_ids=["G-SDE"], milestones=[
        skill_milestone("exam", "S-SDLC", 1),
        BlockedMilestone(kind=kind, id="closure", name="Calendar closure",
                         start_date=date(2026, 7, 20), end_date=date(2026, 7, 20)),
    ])
    scheduled = feasible(session, graph, req)
    target = next(m for m in scheduled.milestones if m.milestone_id == "target")
    assert (target.kind, target.status, target.reason_code) == ("exam", "unreachable", reason)
    assert all(item.course_code != "CS301" or item.term > 3 for item in scheduled.items)


def test_repeat_run_matches_bytes(enabled, session, graph):
    req = PlanRequest(student_id="stu-a", goal_ids=["G-SDE"],
                      milestones=[skill_milestone("project", "S-USER", 2)])
    assert feasible(session, graph, req).canonical() == feasible(session, graph, req).canonical()


@pytest.mark.parametrize(("student", "goal", "rules", "status", "digest"), [
    ("stu-a", "G-SDE", [RuleSpec(kind=RuleKind.no_class_before, hour=9)], "feasible",
     "53b8bb2d834acf41953dd2dccaed5391197f2899e601128accf9c9fa98d6508b"),
    ("stu-b", "G-MLE", [], "feasible",
     "648de641729bcca0547fe79ac9131fa04058e541fb1604ea770c5c8185a6a42d"),
    ("stu-a", "G-SDE", [RuleSpec(kind=RuleKind.max_courses_per_term, value=1)], "infeasible",
     "e3b17d8c4a72b0f21436e3cf32511382ed7ab87f587ea9e6d37c8054087a0a16"),
])
def test_flag_off_matches_the_pre_change_fixture_bytes(monkeypatch, session, graph, student, goal, rules,
                                                      status, digest):
    # Canonical output hashes captured at 08969f49 with OR-Tools 9.15.6755.
    monkeypatch.delenv("FUNDA_MILESTONES", raising=False)
    req = PlanRequest(student_id=student, goal_ids=[goal], rules=rules)
    stored = create_plan(session, graph, req)
    assert (stored.status, stored.content_hash) == (status, digest)
    result = stored.plan or stored.infeasibility
    assert isinstance(result, (PlanContent, Infeasibility))

    monkeypatch.setenv("FUNDA_MILESTONES", "0")
    req.milestones = [BlockedMilestone(kind="exam_window", id="all", name="Full window",
                                       start_date=date(2026, 1, 1), end_date=date(2030, 1, 1))]
    assert plan_or_explain(session, graph, req).canonical() == result.canonical()
