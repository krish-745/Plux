"""Adobe case 8: infeasible requests without an existing plan."""

from urllib.parse import quote

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from experiments.core_loop_final import router as core_api
from experiments.core_loop_final.planner.engine import Engine
from experiments.core_loop_final.planner.onboarding import Onboarding
from experiments.core_loop_final.planner.weekly import week_start
from experiments.core_loop_final.store import PgStore
from experiments.core_loop_final.tests.planner.conftest import T0, save_facts_with_first_year_passes


@pytest.fixture
def weekly_client(pg, pg_url, monkeypatch):
    schema = pg.execute("SELECT current_schema()").fetchone()[0]
    PgStore(pg).migrate()
    pg.commit()
    separator = "&" if "?" in pg_url else "?"
    options = quote(f"-csearch_path={schema},public", safe="")
    monkeypatch.setenv("DATABASE_URL", f"{pg_url}{separator}options={options}")
    monkeypatch.setattr(core_api, "_now", lambda at: T0 if at is None else at)
    app = FastAPI()
    app.include_router(core_api.router)
    with TestClient(app) as client:
        yield client


def test_first_plan_drops_impossible_placement_and_week_uses_legal_term(pg, weekly_client):
    student = "first-plan"
    onboarding = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(
        onboarding, pg, student, T0, programme="cse", semester=5, hours_per_week=8,
    )
    store = PgStore(pg)
    assert store.get_week_plan(student, week_start(T0).isoformat()) is None
    term = onboarding.semester_plan(student, T0, placements={"CSX19": 6})
    assert term["status"] == "INFEASIBLE_RELAXED"
    assert "USER_PLACE_CSX19_S6" in term["dropped_requests"]
    assert "CSX19" in term["semesters"][5]
    assert "CSX19" not in term["semesters"][6]

    pg.commit()
    response = weekly_client.post(f"/api/core-loop/{student}/weekly-plan", json={"event_id": "first"})
    assert response.status_code == 200, response.text
    week = response.json()
    assert week["version"] == 1
    assert "CSX19" in week["plan"]["course_ids"]


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="Semester result lacks the blocked-response contract")
def test_impossible_first_request_identifies_rule_and_nearest_option(pg):
    onboarding = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(onboarding, pg, "new", T0, programme="cse", semester=5)
    term = onboarding.semester_plan("new", T0, placements={"CSX19": 6})
    assert term.get("blocked_by") and term.get("rule_text") and term.get("nearest")


def test_no_profile_prompts_for_programme_and_term_without_writing_a_week(pg, weekly_client):
    onboarding = Onboarding(Engine(pg))
    store = PgStore(pg)
    first_step = "save a programme and semester"
    with pytest.raises(ValueError, match=first_step):
        onboarding.semester_plan("empty", T0)
    pg.commit()
    response = weekly_client.post("/api/core-loop/empty/weekly-plan", json={"event_id": "first"})
    assert response.status_code == 422, response.text
    assert first_step in response.json()["detail"]
    assert store.get_week_event("empty", "first") is None
    assert store.get_week_plan("empty", week_start(T0).isoformat()) is None


def test_infeasible_first_registration_does_not_publish_a_week(pg, weekly_client):
    student = "invalid-registration"
    onboarding = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(
        onboarding, pg, student, T0, programme="cse", semester=5,
        constraints={"semester_plan": {"registered_courses": {6: ["CSX19"]}}},
    )
    pg.commit()

    with pytest.raises(ValueError, match="registered courses conflict.*CSX19"):
        onboarding.semester_plan(student, T0)
    pg.commit()

    response = weekly_client.post(f"/api/core-loop/{student}/weekly-plan", json={"event_id": "first"})
    assert response.status_code == 422, response.text
    assert "CSX19" in response.json()["detail"]
    store = PgStore(pg)
    assert store.get_week_event(student, "first") is None
    assert store.get_week_plan(student, week_start(T0).isoformat()) is None
