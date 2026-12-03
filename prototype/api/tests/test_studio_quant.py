from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient


def test_checked_final_does_not_promote_proof_reasoning():
    from fractions import Fraction

    from prototype.api.studio.catalog import TASKS
    from prototype.api.studio.quant import proof_report

    task = TASKS["g_proof_problems_0001"]
    for proof in (task for task in TASKS.values() if task.modality == "M22"):
        assert proof_report(proof, "", str(Fraction(proof.key)))["code_checks"][0]["passed"]
    for answer, expected in [("25/12", True), ("50/24", True), ("2.08", False)]:
        result = proof_report(task, "", answer)
        assert result["code_checks"][0]["passed"] is expected
        assert result["rubric"]["status"] == "Practised"
        assert result["evidence_weight"] == 0


def test_market_round_suppresses_private_state_and_refuses_a_late_quote():
    import pytest
    from fastapi import HTTPException

    from prototype.api.quant_mock import Quote, _scenarios
    from prototype.api.studio.quant import market_state

    scenario = next(iter(_scenarios().values()))
    saved = {"started_at": 1000, "quotes": []}
    quote = Quote(step=0, type="quote", bid=98, ask=102, size=1)
    result = market_state(scenario, saved, 1479, quote)
    assert result["step"] == 1 and result["remaining_s"] == 1
    assert {"fair", "seed", "traders", "reference_scores"}.isdisjoint(result)
    assert market_state(scenario, saved, 1480, quote)["status"] == "expired"
    with pytest.raises(HTTPException) as exc:
        market_state(scenario, saved, 1480, quote.model_copy(update={"step": 1}))
    assert exc.value.status_code == 409


def test_quant_studio_projects_check_exact_final_and_play_the_published_game(client, monkeypatch):
    from bank.games.market_making.engine import Game
    from prototype.api.quant_mock import _scenarios
    from prototype.api.studio import routes

    app = FastAPI()
    app.include_router(routes.router)
    root = "/api/students/S026/studio"
    clock = [1000.0]
    monkeypatch.setattr(routes, "_clock", lambda: clock[0], raising=False)
    with TestClient(app) as studio:
        cards = studio.get(f"{root}/tasks").raise_for_status().json()["tasks"]
        market = [task for task in cards if task.get("modality") == "M20"]
        proofs = [task for task in cards if task.get("modality") == "M22"]
        assert len(market) == 20 and len(proofs) == 30
        assert all({"answer", "seed", "reference", "solution"}.isdisjoint(t) for t in market + proofs)
        proof_id = uuid4()
        studio.post(f"{root}/projects", json={"id": str(proof_id), "title": "Proof", "task_id": proofs[0]["id"]}).raise_for_status()
        proof = studio.post(f"{root}/projects/{proof_id}/submit", json={
            "answer": "Sum the indicator expectations by linearity.", "artefact": {"final_answer": "25/12"},
        }).raise_for_status().json()["report"]
        assert proof["code_checks"][0] == {"id": "final_answer", "passed": True, "location": "artefact.final_answer"}
        assert proof["status"] == "Practised" and proof["evidence_weight"] == 0

        market_id = uuid4()
        project = f"{root}/projects/{market_id}"
        studio.post(f"{root}/projects", json={"id": str(market_id), "title": "Market", "task_id": market[0]["id"]}).raise_for_status()
        assert studio.get(f"{project}/market").raise_for_status().json()["status"] == "ready"
        assert studio.post(f"{project}/market").raise_for_status().json()["remaining_s"] == 480
        assert studio.post(f"{project}/submit", json={}).status_code == 409
        other = project.replace("S026", "S028")
        assert studio.get(f"{other}/market").status_code == 404
        game = Game(_scenarios()[market[0]["title"]])
        for step in range(game.scenario["turns"]):
            quote = {"step": step, "type": "quote", "bid": 98, "ask": 102, "size": 1}
            state = studio.post(f"{project}/market/quote", json=quote).raise_for_status().json()
            game.quote(98, 102, 1)
        assert state["status"] == "complete" and state["report"]["metrics"] == game.scores()
        assert studio.post(f"{project}/market/quote", json=quote).raise_for_status().json() == state
        projects = studio.get(f"{root}/projects").raise_for_status().json()["projects"]
        assert {p["id"] for p in projects if p["report"]} >= {str(proof_id), str(market_id)}
        blocks = client.get("/api/students/S026/notebook").raise_for_status().json()
        receipts = [block["content"].get("studio_project_id") for block in blocks]
        assert receipts.count(str(proof_id)) == receipts.count(str(market_id)) == 1
