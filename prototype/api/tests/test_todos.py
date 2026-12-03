"""T171: the Today to-do contract against the shipped planner and Postgres."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pytest
from psycopg.types.json import Jsonb

from prototype.api import db, progress, todos
from prototype.api.engine import world
from prototype.api.tests.test_outside_check import _answers, _ok, _set_goal

SID = "S028"
BASE = f"/api/students/{SID}"
TODOS = f"{BASE}/todos"
SKILL = "des_8pt_spacing_system"


@pytest.fixture
def design(client, monkeypatch):
    monkeypatch.setenv("P1_TODOS", "1")
    _ok(client.post("/api/admin/reset"))
    _set_goal(client, SID, "GOAL_DESIGNER")
    yield client
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_todos WHERE source_id LIKE 'test-%'")
        cur.execute("DELETE FROM p1_todo_sources WHERE id LIKE 'test-%'")


def _source(name, *, demo=False, verified=True, valid_to=30, checked=-1,
            eligibility=None, skill=SKILL, opens=-30, kind="platform"):
    today = date.today()
    with db.cursor() as cur:
        cur.execute(
            """INSERT INTO p1_todo_sources
               (id, kind, label, action, source, skill_tags, minutes, eligibility,
                valid_from, valid_to, last_checked, verified, demo)
               VALUES (%s,%s,%s,%s,%s,%s,10,%s,%s,%s,%s,%s,%s)""",
            (f"test-{name}", kind, "Practice set", "Work through the spacing practice set.",
             "Editorial curation", [skill], Jsonb(eligibility or {}),
             today + timedelta(days=opens), today + timedelta(days=valid_to),
             today + timedelta(days=checked), verified, demo),
        )


def _refresh(client):
    return _ok(client.post(f"{TODOS}/refresh"))


def test_flag_off_returns_status_before_looking_up_student(client, monkeypatch):
    monkeypatch.delenv("P1_TODOS", raising=False)
    assert _ok(client.post("/api/students/unknown/todos/refresh")) == {"status": "disabled"}
    assert _ok(client.post("/api/students/unknown/todos/123/accept")) == {"status": "disabled"}


def test_release_selects_only_eligible_fresh_verified_plan_sources(design):
    _source("good")
    _source("demo", demo=True)
    _source("stale", valid_to=-1)
    _source("old-check", checked=-181)
    _source("unverified", verified=False)
    _source("future", opens=1)
    _source("grade", eligibility={"min_cgpa": 11})
    _source("year", eligibility={"years": [9]})
    _source("programme", eligibility={"programmes": ["unknown"]})
    _source("unplanned", skill="not_a_plan_skill")
    first = _refresh(design)
    assert first == _refresh(design)
    assert first["return_check"] is None
    card, = first["coming_up"]
    assert card["source"]["id"] == "test-good"
    assert card["why"]["goal_id"] == "GOAL_DESIGNER"
    assert card["why"]["skill"] == SKILL
    assert card["status"] == "proposed"
    assert first["outside_steps"] == []


def test_concurrent_refresh_cap_and_skip(design):
    for i in range(6):
        _source(str(i))
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: _refresh(design), range(4)))
    ids = [card["id"] for card in results[0]["coming_up"]]
    assert len(ids) == 3 and len(set(ids)) == 3
    assert all(result == results[0] for result in results)
    response = design.post(f"{TODOS}/{ids[0]}/skip", json={"reason": "not_relevant"})
    assert _ok(response)["todo"]["status"] == "skipped"
    next_ids = [card["id"] for card in _refresh(design)["coming_up"]]
    assert len(next_ids) == 3 and ids[0] not in next_ids


def test_demo_seed_does_not_enter_release_and_role_copy_omits_identifiers(design, monkeypatch):
    class DemoDate(date):
        @classmethod
        def today(cls):
            return cls(2026, 12, 3)

    monkeypatch.setattr(todos, "date", DemoDate)
    monkeypatch.setenv("P1_TODOS", "demo")
    monkeypatch.setenv("LLM_FAKE", "1")
    with db.cursor() as cur:
        todos.seed(cur.connection)
    demo_cards = _refresh(design)["coming_up"]
    assert demo_cards and all(card["source"]["demo"] for card in demo_cards)
    monkeypatch.setenv("LLM_FAKE", "0")
    assert _refresh(design) == {"status": "disabled"}
    monkeypatch.setenv("LLM_FAKE", "1")
    monkeypatch.setenv("P1_TODOS", "1")
    assert _refresh(design)["coming_up"] == []
    assert design.post(f"{TODOS}/{demo_cards[0]['id']}/accept").status_code == 404


def test_generic_role_copy_omits_seed_identity(design):
    _source("synthetic-identity", kind="faculty")
    with db.cursor() as cur:
        cur.execute(
            """UPDATE p1_todo_sources SET label='Synthetic Person', action='Visit Synthetic Institute',
               source='Synthetic Institute', source_url='https://synthetic-institute.example'
               WHERE id='test-synthetic-identity'""",
        )
    card, = _refresh(design)["coming_up"]
    assert card["kind"] == "meet"
    assert card["source"]["label"] == "Faculty member"
    assert card["source"]["url"] is None
    assert "synthetic" not in str(card).lower()


def test_done_offers_check_on_same_visit(design):
    _source("good")
    card, = _refresh(design)["coming_up"]
    route = f"{TODOS}/{card['id']}"
    _ok(design.post(f"{route}/accept"))
    result = _ok(design.post(f"{route}/done"))
    assert result["return_check"]["reason"] == "outside_done"
    assert _refresh(design)["return_check"] == result["return_check"]


def test_wall_clock_absence_can_offer_existing_plan_check_without_a_source(design):
    assert _refresh(design)["return_check"] is None
    with db.cursor() as cur:
        cur.execute("UPDATE p1_todo_visits SET last_visit=now()-interval '8 days' WHERE student_id=%s", (SID,))
    returned = _refresh(design)
    assert returned["coming_up"] == []
    assert returned["return_check"]["reason"] == "absence"
    assert _ok(design.post(returned["return_check"]["start_path"]))["status"] == "question"


def test_return_check_after_absence_and_done_alone_never_write_evidence(design):
    _source("good")
    learner = world()
    proof_before = learner.store.events(SID)
    strength_before = learner.states(SID)
    outside_before = progress.outside_status(SID)
    card, = _refresh(design)["coming_up"]
    route = f"{TODOS}/{card['id']}"
    assert design.post(f"{route}/done").status_code == 409
    assert design.post(f"/api/students/S026/todos/{card['id']}/accept").status_code == 404
    assert _ok(design.post(f"{route}/accept"))["todo"]["status"] == "accepted"
    active = _refresh(design)
    assert active["outside_steps"] == active["coming_up"]
    assert active["return_check"] is None
    assert learner.states(SID) == strength_before
    _ok(design.post(f"{BASE}/clock/advance", json={"days": 7}))
    strength_on_return = learner.states(SID)
    check = _refresh(design)["return_check"]
    assert check["reason"] == "absence" and check["minutes"] == 2
    assert _refresh(design)["return_check"] == check
    done = _ok(design.post(f"{route}/done"))
    assert done["todo"]["status"] == "done"
    assert done["return_check"] == {**check, "reason": "outside_done"}
    assert learner.store.events(SID) == proof_before
    assert learner.states(SID) == strength_on_return
    assert progress.outside_status(SID) == outside_before
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM p1_outside_checks WHERE student_id=%s", (SID,))
        assert cur.fetchone()["n"] == 0

    issued = _ok(design.post(check["start_path"]))
    assert issued["status"] == "question"
    token = issued["attempt_id"]
    _, right = _answers(token, issued["question"]["options"])
    assert _ok(design.post(check["answer_path"], json={"attempt_id": token, "response": right}))["checked"]
    assert SKILL in progress.outside_status(SID)[1]
    assert _refresh(design)["return_check"] is None
    assert learner.store.events(SID) == proof_before
