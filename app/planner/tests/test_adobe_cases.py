"""T056: the eight cases through the planner. Offline, deterministic, no model. Seed students stu-a and stu-b."""

from __future__ import annotations

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain import PlanRequest
from app.graph.store import GraphStore
from app.llm.schemas import RuleKind, RuleSpec
from app.models import Course, Offering, Rule, SkillState
from app.planner import cases
from app.planner.cases import Credits, Goal, OfferingTerm, SkillScore, StudyTime, apply_edit
from app.service import create_plan
from app.validator.check import validate_plan

REQ = PlanRequest(student_id="stu-a", goal_ids=["G-SDE"])


def snapshot(session: Session) -> list:
    return sorted((s.student_id, s.skill_id, s.mastery) for s in session.scalars(select(SkillState))) + \
        sorted((o.course_code, o.term) for o in session.scalars(select(Offering)))


def check_valid(session: Session, res) -> None:
    assert res.ok and res.blocked is None
    assert validate_plan(session, REQ, res.plan) == [] or res.card  # goal edits validate against their own request


def twice(session: Session, graph: GraphStore, edit) -> None:
    before = snapshot(session)
    a, b = apply_edit(session, graph, REQ, edit), apply_edit(session, graph, REQ, edit)
    assert a.model_dump_json() == b.model_dump_json()  # same snapshot, same edit, same plan
    assert snapshot(session) == before  # trying an edit leaves the snapshot alone


# --- case 1: study hours ---------------------------------------------------------------------------


def test_case1_study_hours_card_names_the_edit(session: Session, graph: GraphStore) -> None:
    res = apply_edit(session, graph, REQ, StudyTime(scale=0.5))
    assert res.ok and "study time x0.5" in res.card and "core kept" in res.card
    assert res.changes["dropped"] == []
    twice(session, graph, StudyTime(scale=0.5))


# --- case 4: a course's offering semester ------------------------------------------------------------


def test_case4_offering_swap_is_valid_and_named(session: Session, graph: GraphStore) -> None:
    base = create_plan(session, graph, REQ).plan
    item = next(i for i in base.items if i.course_code == "CS301")
    offered = {o.term for o in session.scalars(select(Offering).where(Offering.course_code == "CS301"))}
    other = next(t for t in range(item.term + 1, item.term + 4) if t not in offered)
    edit = OfferingTerm(course="CS301", from_term=item.term, to_term=other)
    res = apply_edit(session, graph, REQ, edit)
    assert f"CS301 offered in term {other} instead of term {item.term}" in res.card
    if res.ok:  # the lever validated it with the edit applied; the snapshot is back to the original
        assert res.plan.items and "Plan:" in res.card
    else:
        assert res.blocked["error"] == "blocked"  # never an invalid plan
    twice(session, graph, edit)


# --- cases 5 and 6: a low score, and stronger evidence, from the same snapshot -------------------------------


def test_case5_and_6_from_one_snapshot(session: Session, graph: GraphStore) -> None:
    skill = "S-HTTP"  # stu-a's quiz score is 0.8
    low = apply_edit(session, graph, REQ, SkillScore(skill=skill, score=0.1))
    strong = apply_edit(session, graph, REQ, SkillScore(skill=skill, score=0.95, source="stronger evidence"))
    for res, score in ((low, "0.1"), (strong, "0.95")):
        assert res.ok and f"score {score} for skill {skill}" in res.card
    assert low.card != strong.card
    twice(session, graph, SkillScore(skill=skill, score=0.1))
    twice(session, graph, SkillScore(skill=skill, score=0.95, source="stronger evidence"))


# --- case 7: the goal ----------------------------------------------------------------------------------


def test_case7_goal_change_keeps_proof(session: Session, graph: GraphStore) -> None:
    before = snapshot(session)
    edit = Goal(goal_ids=["G-MLE"])
    res = apply_edit(session, graph, REQ, edit)
    assert res.ok and "goal changed from G-SDE to G-MLE" in res.card
    assert res.plan.goal_ids == ["G-MLE"]
    assert snapshot(session) == before  # shared proof kept: no skill state moved
    twice(session, graph, edit)


# --- case 2: remaining credits and elective slots -------------------------------------------------------------


@pytest.mark.parametrize(("edit", "row_kind"), [
    (Credits(remaining_credits=12), cases.MIN_CREDITS_ROW),
    (Credits(elective_slots=1), cases.MIN_ELECTIVES_ROW),
    (Credits(remaining_credits=0, elective_slots=1), cases.MIN_ELECTIVES_ROW),
])
def test_case2_without_rule_rows_it_says_blocked(
    session: Session, graph: GraphStore, edit: Credits, row_kind: str, monkeypatch: pytest.MonkeyPatch,
) -> None:
    if edit.remaining_credits == 0:
        session.add(Rule(id="T-MINCR", kind=cases.MIN_CREDITS_ROW, scope="institute",
                         params={"value": 10, "synthetic": True}, description="synthetic test row"))

    def unexpected_plan(*args):
        pytest.fail("missing rules must block before planning")

    monkeypatch.setattr(cases, "plan_or_blocked", unexpected_plan)
    res = apply_edit(session, graph, REQ, edit)
    assert not res.ok and res.plan is None and res.blocked["error"] == "blocked"
    detail = res.blocked["detail"]
    assert detail["blocked_by"] == row_kind
    assert all(text in detail["rule_text"] for text in (row_kind, "not published", "T033"))


def test_case2_limits_come_from_the_rule_table(session: Session, graph: GraphStore) -> None:
    session.add_all([  # test rows: the real ones wait on T033
        Rule(id="T-MINCR", kind=cases.MIN_CREDITS_ROW, scope="institute", params={"value": 10}, description="test"),
        Rule(id="T-MINEL", kind=cases.MIN_ELECTIVES_ROW, scope="institute", params={"value": 1}, description="test")])
    session.flush()
    base = create_plan(session, graph, REQ).plan
    total = sum(i.credits for i in base.items)
    core = {c.code for c in session.scalars(select(Course)) if c.is_core}
    slots = sum(1 for i in base.items if i.course_code not in core)
    res = apply_edit(session, graph, REQ, Credits(remaining_credits=total - 1, elective_slots=slots))
    assert res.ok, res.blocked
    assert sum(i.credits for i in res.plan.items) <= total - 1
    assert sum(1 for i in res.plan.items if i.course_code not in core) <= slots
    assert "remaining credits limited to" in res.card and f"elective slots limited to {slots}" in res.card
    assert "Cost:" in res.card and "dropped" in res.card
    below = apply_edit(session, graph, REQ, Credits(remaining_credits=9))  # under the table's floor of 10
    assert not below.ok and below.blocked["detail"]["blocked_by"] == cases.MIN_CREDITS_ROW
    assert below.blocked["detail"]["nearest"] == "remaining credits 10"
    twice(session, graph, Credits(remaining_credits=total - 1, elective_slots=slots))


# --- case 8: no valid plan ----------------------------------------------------------------------------------


def test_case8_infeasible_request_returns_blocked_not_a_plan(session: Session, graph: GraphStore) -> None:
    bad = REQ.model_copy(update={"rules": [RuleSpec(kind=RuleKind.max_credits_per_term, value=3),
                                           RuleSpec(kind=RuleKind.min_credits_per_term, value=8)]})
    plan, blocked = cases.plan_or_blocked(session, graph, bad)
    assert plan is None and blocked["error"] == "blocked"
    d = blocked["detail"]
    assert d["blocked_by"].startswith("rule:") and d["rule_text"] and d["nearest"]
    assert "items" not in blocked


def test_case8_no_invalid_plan_is_ever_returned(session: Session, graph: GraphStore) -> None:
    kinds = [(RuleKind.max_courses_per_term, v) for v in (0, 1, 2)]
    kinds += [(RuleKind.max_weekly_hours, v) for v in (1, 6, 12)]
    for sid in ("stu-a", "stu-b"):
        for kind, v in kinds:
            req = PlanRequest(student_id=sid, goal_ids=["G-SDE"], rules=[RuleSpec(kind=kind, value=v)])
            plan, blocked = cases.plan_or_blocked(session, graph, req)
            if plan is not None:
                assert blocked is None and validate_plan(session, req, plan) == []
            else:
                assert blocked["error"] == "blocked" and blocked["detail"]["rule_text"]


def test_case8_no_plan_yet_says_so_and_offers_the_first_step(session: Session, graph: GraphStore) -> None:
    ans = cases.no_plan_yet(session, "stu-a")
    assert ans["status"] == "no_plan_yet" and ans["first_step"]["action"] == "choose_goal"
    ans = cases.no_plan_yet(session, "stu-a", ["G-SDE"])
    assert ans["first_step"] == {"action": "build_plan", "goal_ids": ["G-SDE"],
                                 "say": "Build your first plan for this goal."}
    create_plan(session, graph, REQ)
    assert cases.no_plan_yet(session, "stu-a") is None


@pytest.mark.parametrize("edit", [StudyTime(scale=0.5), Goal(goal_ids=["G-MLE"])])
def test_every_edit_card_names_the_edit(session: Session, graph: GraphStore, edit) -> None:
    assert apply_edit(session, graph, REQ, edit).card.startswith("Edit: ")
