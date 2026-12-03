import json
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


FIXTURES = Path(__file__).resolve().parents[3] / "bank/scripts/design_ranges/fixtures"
REUSABLE = "design_reusable_control"
FORM = "design_build_form"
CARD = "design_repair_supply_card"


def _document(name):
    return json.loads((FIXTURES / f"{name}.json").read_text())


def test_selected_checks_pass_with_complete_receipts():
    from prototype.api.canvas_grading import grade_task

    result = grade_task(FORM, _document("card"))
    assert result["score"] == 100 and result["passed"] is True
    assert set(result["checks"]) == {"contrast", "line_height", "target_size"}
    for receipt in result["checks"].values():
        assert receipt["passed"] and receipt["measured"] and receipt["range"] and receipt["source"]


def test_one_failure_records_measurement_and_path():
    from prototype.api.canvas_grading import grade_task

    card = _document("card")
    card["frames"][0]["layers"][3]["width"] = 20
    result = grade_task(FORM, card)
    assert result["score"] == 66 and result["passed"] is False
    assert {rule for rule, row in result["checks"].items() if not row["passed"]} == {"target_size"}
    assert result["checks"]["target_size"]["measured"] == [
        {"passed": False, "value": {"width": 20, "height": 24}, "path": "/frames/0/layers/3"}
    ]


@pytest.mark.parametrize("fault", ["schema", "duplicate", "empty", "absent", "invalid_type"])
def test_unscorable_documents_return_zero(fault):
    from prototype.api.canvas_grading import grade_task

    card = _document("card")
    if fault == "schema":
        card["version"] = 2
    elif fault == "duplicate":
        card["frames"][0]["layers"].append(card["frames"][0]["layers"][0])
    elif fault == "empty":
        card["frames"][0]["layers"] = []
    elif fault == "absent":
        card = None
    else:
        card = []
    result = grade_task(CARD, card)
    assert result["score"] == 0 and result["passed"] is False and result["errors"]
    assert all(receipt["passed"] is False for receipt in result["checks"].values())


def test_reusable_task_checks_instances_and_variants():
    from prototype.api.canvas_grading import grade_task

    component = _document("component")
    result = grade_task(REUSABLE, component)
    assert result["score"] == 100 and result["passed"] is True
    assert result["checks"]["instance_screens"]["measured"]["count"] == 3
    del component["components"][0]["variants"]["hover"]
    failed = grade_task(REUSABLE, component)
    assert failed["passed"] is False and not failed["checks"]["variants"]["passed"]


def test_jsonb_incompatible_documents_are_treated_as_empty():
    from prototype.api.canvas_grading import storable_document

    assert storable_document({"text": "nul\x00"}) is None
    assert storable_document({"text": r"literal\u0000"}) == {"text": r"literal\u0000"}
    assert storable_document({"width": float("inf")}) is None


def test_unknown_blueprint_task_has_a_typed_error(monkeypatch):
    from fastapi import HTTPException

    from prototype.api import mock_bank

    monkeypatch.setenv("FUNDA_CANVAS_GRADING", "1")
    original = mock_bank.build.load_blueprint
    monkeypatch.setattr(mock_bank.build, "load_blueprint", lambda goal: {
        **original(goal), "canvas_range_checks": [{"id": "missing_canvas_task", "marks": 2}],
    })
    supply = mock_bank.supply.load_supply()
    release = mock_bank.ActiveBank(54, supply)
    with pytest.raises(HTTPException) as error:
        release.form("goal_designer", 0)
    assert error.value.status_code == 503
    assert error.value.detail["code"] == "canvas_policy_invalid"


def test_canvas_route_is_absent_by_default(client):
    from prototype.api.goal_mocks import router

    app = FastAPI()
    app.include_router(router)
    schema = app.openapi()
    assert not any("/canvas/" in path for path in schema["paths"])
    response = client.put("/api/students/N01/mock/goals/GOAL_DESIGNER/attempt/canvas/unknown", json={})
    assert response.status_code == 404


def test_live_mock_persists_canvas_receipts_and_uses_blueprint_marks(client, monkeypatch):
    from prototype.api import db, goal_mocks, mock_bank
    from prototype.api.engine import world

    original = mock_bank.build.load_blueprint

    def blueprint(goal):
        return {**original(goal), "canvas_range_checks": [
            {"id": FORM, "marks": 5},
            {"id": REUSABLE, "marks": 2},
            {"id": CARD, "marks": 7},
        ]}

    monkeypatch.setenv("FUNDA_CANVAS_GRADING", "1")
    monkeypatch.setattr(mock_bank.build, "load_blueprint", blueprint)
    app = FastAPI()
    app.include_router(goal_mocks.router)
    app.include_router(goal_mocks.canvas_routes, prefix=goal_mocks.router.prefix)
    enabled = TestClient(app)
    url = "/api/students/N01/mock/goals/GOAL_DESIGNER/attempt"
    prior = len(world().store.events("N01"))
    started = enabled.post(url)
    assert started.status_code == 200, started.text
    body = started.json()
    assert body["max_marks"] == body["available_marks"] == 29
    tasks = [question for question in body["questions"] if question["format"] == "canvas_range_check"]
    assert [task["id"] for task in tasks] == [FORM, REUSABLE, CARD]
    assert all(task["brief"] and task["skill_ids"] for task in tasks)
    token = {"attempt_id": body["attempt_id"]}
    assert enabled.put(f"{url}/canvas/unassigned", json=token).status_code == 422
    assert enabled.put(f"{url}/answers/{FORM}", json={**token, "response": None}).status_code == 422
    card = _document("card")
    overflow = json.dumps({**token, "response": card}).replace('"width": 24', '"width": 1e400')
    invalid_number = enabled.put(f"{url}/canvas/{FORM}", content=overflow,
                                 headers={"Content-Type": "application/json"})
    assert invalid_number.status_code == 200 and invalid_number.json()["responses"][FORM] is None
    card["frames"][0]["layers"][3]["width"] = 20
    assert enabled.put(f"{url}/canvas/{FORM}", json={**token, "response": card}).status_code == 200
    card["frames"][0]["layers"].append(card["frames"][0]["layers"][0])
    assert enabled.put(f"{url}/canvas/{CARD}", json={**token, "response": card}).status_code == 200
    component = _document("component")
    saved = enabled.put(f"{url}/canvas/{REUSABLE}", json={**token, "response": component})
    assert saved.status_code == 200
    assert "result" not in saved.json()
    completed = enabled.post(f"{url}/submit", json=token).json()["result"]
    practical = completed["practical"]
    assert practical["marks"] == completed["marks"] == "53/10"
    assert practical["max_marks"] == 14
    assert practical["tasks"][FORM]["score"] == 66
    assert "evidence_kind" not in practical["tasks"][FORM]
    passed = practical["tasks"][REUSABLE]
    assert passed["score"] == 100 and passed["passed"] is True
    assert passed["skill_ids"] == tasks[1]["skill_ids"]
    assert passed["evidence_kind"] == "code_checked_hygiene"
    invalid = practical["tasks"][CARD]
    assert invalid["score"] == 0 and "Duplicate IDs" in invalid["errors"][0]["message"]
    assert enabled.post(f"{url}/submit", json=token).json()["result"] == completed
    assert enabled.put(f"{url}/canvas/{CARD}", json=token).status_code == 409
    with db.cursor() as cur:
        row = cur.execute("SELECT result FROM p1_goal_mock WHERE attempt_id = %s", (token["attempt_id"],)).fetchone()
    assert row["result"] == completed
    assert len(world().store.events("N01")) == prior
