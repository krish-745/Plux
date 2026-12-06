"""Fix 5: a goal's outside skills (founder, design) count toward readiness the same way on every screen.
Proven means the return check passed; a claim alone never counts. A stub world: no database, no seed."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from prototype.api import progress, riff_pages, views


class _State(SimpleNamespace):
    proficiency_demonstrated: bool = False
    assessments_taken: int = 0


@pytest.fixture
def stub(monkeypatch):
    goal = SimpleNamespace(name="Product or founder", targets={"t1": 0.7}, weights={})
    kg = SimpleNamespace(goals={"GOAL_FOUNDER": goal},
                         ext_goal_targets={"GOAL_FOUNDER": {"x1": 1, "x2": 1, "x3": 1, "t1": 1}})
    p = SimpleNamespace(goal_id="GOAL_FOUNDER", goal_ids=[])
    w = SimpleNamespace(kg=kg, profile=lambda sid: p,
                        states=lambda sid: {"t1": _State(proficiency_demonstrated=True, assessments_taken=3)})
    status = ({"x2"}, {"x1"})  # x2 only claimed, x1 passed its return check
    monkeypatch.setattr(progress, "outside_status", lambda sid: status)
    monkeypatch.setattr(views.pts, "outside_status", lambda sid: status)
    from prototype.api import goal_graphs
    monkeypatch.setattr(goal_graphs, "plan_scope", lambda kg, gid: {"mapped": True, "plan_mode": "plan"})
    return w


def test_readiness_and_goals_overview_agree(stub):
    r = views.readiness(stub, "S")
    g = next(x for x in riff_pages.goals_overview(stub, "S")["goals"] if x["id"] == "GOAL_FOUNDER")
    # t1 is a course target and an outside target: counted once
    assert r["topics"] == g["of"] == 4
    assert r["proven"] == g["proven"] == 2  # t1 proven in course, x1 checked; x2's claim does not count
    assert r["outside_proven"] == g["outside_proven"] == 1
    assert r["has_topic_map"] is True
    assert round(100 * r["proven_share"]) == g["ready"]


def test_a_goal_with_only_outside_skills_has_a_readiness(stub):
    stub.kg.goals["GOAL_FOUNDER"].targets = {}
    r = views.readiness(stub, "S")
    assert r["has_topic_map"] and r["topics"] == 4 and r["proven"] == 1 and r["course_topics"] == 0


def test_score_lever_takes_outside_skills_and_never_proves(stub, monkeypatch):
    """Fix 17: a reported score on an outside skill is done or not, never proven."""
    from prototype.api.engine2 import levers_router

    w = SimpleNamespace(buddy=SimpleNamespace(kg=SimpleNamespace(micro={"t1"}, ext_goal_targets=stub.kg.ext_goal_targets)),
                        clock=lambda sid: 3.0)
    assert levers_router.outside_skill(w, "x3") and not levers_router.outside_skill(w, "t1")
    assert not levers_router.outside_skill(w, "nope")
    hi = levers_router.outside_score(w, "S", "x3", 0.8, save=False)
    lo = levers_router.outside_score(w, "S", "x3", 0.3, save=False)
    assert hi["done"] and not hi["proven"] and not lo["done"]
    assert levers_router.outside_score(w, "S", "x1", 0.9, save=False)["proven"]  # x1 passed its return check
