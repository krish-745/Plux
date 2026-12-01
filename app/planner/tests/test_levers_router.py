"""T056: the lever routes, through the API test client. The planner's database is the throwaway test copy."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.domain import PlanRequest
from app.graph.store import GraphStore
from app.models import Rule
from app.planner import cases
from app.service import create_plan
from prototype.api.engine2 import levers_router

REQ = PlanRequest(student_id="stu-a", goal_ids=["G-SDE"])


@pytest.fixture
def api(session: Session) -> TestClient:
    app = FastAPI()
    app.include_router(levers_router.router)
    app.dependency_overrides[levers_router.planner_session] = lambda: session
    return TestClient(app)


@pytest.fixture
def planned(session: Session, graph: GraphStore) -> None:
    create_plan(session, graph, REQ)


def blocked_shape(body: dict) -> None:
    assert body["error"] == "blocked" and set(body["detail"]) == {"blocked_by", "rule_text", "nearest"}


def test_study_time_lever(api: TestClient, planned) -> None:
    r = api.post("/api/engine2/stu-a/levers/study_time", json={"value": 0.5})
    assert r.status_code == 200
    b = r.json()
    assert b["ok"] and "study time x0.5" in b["card"] and b["changes"]["dropped"] == [] and b["plan"]["items"]
    assert r.json() == api.post("/api/engine2/stu-a/levers/study_time", json={"value": 0.5}).json()


def test_goal_lever_names_the_edit(api: TestClient, planned) -> None:
    r = api.post("/api/engine2/stu-a/levers/goal", json={"value": ["G-MLE"]})
    assert r.status_code == 200 and "goal changed from G-SDE to G-MLE" in r.json()["card"]


def test_score_and_offering_levers(api: TestClient, planned) -> None:
    r = api.post("/api/engine2/stu-a/levers/skill_score",
                 json={"skill": "S-HTTP", "value": 0.1, "source": "stronger evidence"})
    assert r.status_code == 200 and "score 0.1 for skill S-HTTP" in r.json()["card"]
    r = api.post("/api/engine2/stu-a/levers/offering", json={"course": "CS301", "from_term": 3, "value": 7})
    assert r.status_code in (200, 409)
    if r.status_code == 200:
        assert "CS301 offered in term 7 instead of term 3" in r.json()["card"]
    else:
        blocked_shape(r.json())


def test_credits_lever_is_blocked_without_rule_rows_then_works_with_them(api: TestClient, session: Session,
                                                                          planned) -> None:
    r = api.post("/api/engine2/stu-a/levers/credits", json={"value": 25})
    assert r.status_code == 409
    blocked_shape(r.json())
    assert r.json()["detail"]["blocked_by"] == cases.MIN_CREDITS_ROW
    session.add(Rule(id="T-MINCR", kind=cases.MIN_CREDITS_ROW, scope="institute", params={"value": 10},
                     description="t"))
    session.flush()
    ok = api.post("/api/engine2/stu-a/levers/credits", json={"value": 25})
    assert ok.status_code == 200 and "remaining credits limited to 25" in ok.json()["card"]
    low = api.post("/api/engine2/stu-a/levers/credits", json={"value": 9})
    assert low.status_code == 409 and low.json()["detail"]["nearest"] == "remaining credits 10"


def test_errors(api: TestClient, planned) -> None:
    assert api.post("/api/engine2/nobody/levers/study_time", json={"value": 0.5}).status_code == 404
    assert api.post("/api/engine2/stu-a/levers/nonsense", json={"value": 1}).status_code == 404
    assert api.post("/api/engine2/stu-a/levers/study_time", json={}).status_code == 422


def test_plan_or_blocked(api: TestClient, session: Session, graph: GraphStore) -> None:
    r = api.get("/api/engine2/stu-a/plan-or-blocked")  # no plan yet, no goal
    assert r.status_code == 200 and r.json()["status"] == "no_plan_yet" and r.json()["first_step"]
    r = api.get("/api/engine2/stu-a/plan-or-blocked", params={"goal": "G-SDE"})
    assert r.status_code == 200 and r.json()["status"] == "plan" and r.json()["study"]["terms"]
    assert api.get("/api/engine2/nobody/plan-or-blocked").status_code == 404


def test_plan_or_blocked_when_nothing_fits(api: TestClient, session: Session, graph: GraphStore) -> None:
    from app.llm.schemas import RuleKind, RuleSpec
    bad = REQ.model_copy(update={"rules": [RuleSpec(kind=RuleKind.max_credits_per_term, value=3),
                                           RuleSpec(kind=RuleKind.min_credits_per_term, value=8)]})
    create_plan(session, graph, bad)  # stored as infeasible
    r = api.get("/api/engine2/stu-a/plan-or-blocked")
    assert r.status_code == 409
    blocked_shape(r.json())
    assert "items" not in r.json() and r.json()["detail"]["nearest"]
