from prototype.api import goal_mocks


def test_gre_quant_uses_checked_supply_in_every_adaptive_variant():
    from bank.families.gre_quant.select import select
    from bank.mocks.gre import adaptive_form, form, grade
    from bank.mocks.supply import load_supply

    release = load_supply()
    paper = form(0, release)
    assert paper["status"] == "full", paper["short_slots"]
    assert len(paper["sections"][0]["items"]) == 12
    opening_ids = {q["id"] for q in paper["sections"][0]["items"]}
    for variant in paper["section_two_variants"].values():
        ids = {q["id"] for q in variant["items"]}
        assert len(ids) == 15 and opening_ids.isdisjoint(ids)
        assert (opening_ids | ids) <= set(select(0)["items"]) & release.items.keys()
    lesson = adaptive_form(paper, release, {})
    assert lesson["sections"][1] == paper["section_two_variants"]["easy"]
    first = lesson["sections"][0]["items"][0]
    qid = first["id"]
    key = release.items[qid].key.correct
    value = min(key) if first["format"] == "mcq" else list(key) if first["format"] == "msq" else str(key)
    result = grade(lesson, release, {qid: value})
    assert result["marks"] == "1" and result["results"][qid] is True
    assert sum(check is None for check in result["results"].values()) == 26


def test_quant_interview_http_contract_is_available_with_roleplay_enabled(monkeypatch):
    from contextlib import nullcontext

    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from prototype.api import quant_mock
    from prototype.api.plux import roleplay

    monkeypatch.setenv("PLUX_LANES_L", "1")
    monkeypatch.setattr(quant_mock, "_student", lambda sid: nullcontext())
    monkeypatch.setattr(roleplay, "STORE", roleplay.Store())
    app = FastAPI()
    app.include_router(quant_mock.interview_router)
    reply = TestClient(app).post("/api/students/synthetic/mock/quant-interview").raise_for_status().json()
    assert reply["turn_url"] == "/api/plux/turn"
    assert reply["page"] == {"modality_session": reply["session_id"], "kind": "M5"}
    assert reply["evidence_status"] == "Practised"


def test_gre_quant_uses_two_timed_sections_and_server_grading(client, monkeypatch):
    from prototype.api.mock_bank import active_bank

    url = "/api/students/S026/mock/goals/GRE_QUANT/attempt"
    clock = [1000.0]
    monkeypatch.setattr(goal_mocks, "_now", lambda: clock[0])
    response = client.post(url)
    assert response.status_code == 200, response.text
    first = response.json()
    assert [(s["expected_items"], s["time_limit_s"]) for s in first["sections"]] == [(12, 1260), (15, 1560)]
    assert first["section"] == 0 and first["remaining_s"] == 1260
    assert len(first["questions"]) == 12
    question = first["questions"][0]
    assert {"answer", "key", "correct"}.isdisjoint(question)
    key = active_bank().supply.items[question["id"]].key.correct
    value = min(key) if question["format"] == "mcq" else list(key) if question["format"] == "msq" else str(key)
    token = {"attempt_id": first["attempt_id"]}
    answer_url = f"{url}/answers/{question['id']}"
    assert client.put(answer_url, json={**token, "response": value}).status_code == 200
    clock[0] += 1260
    second = client.get(url).raise_for_status().json()
    assert second["section"] == 1 and second["remaining_s"] == 1560
    assert len(second["questions"]) == 15
    assert {q["id"] for q in first["questions"]}.isdisjoint(q["id"] for q in second["questions"])
    assert client.put(answer_url, json={**token, "response": None}).status_code == 422
    clock[0] += 1560
    complete = client.get(url).raise_for_status().json()
    assert complete["reason"] == "time_limit"
    assert complete["result"]["results"][question["id"]] is True
    assert complete["result"]["marks"] == "1"


def test_quant_interview_starts_seeded_probability_roleplay(client, monkeypatch):
    from prototype.api.plux import roleplay

    monkeypatch.setenv("PLUX_LANES_L", "1")
    url = "/api/students/S026/mock/quant-interview"
    payload = client.post(url).raise_for_status().json()
    session = roleplay.STORE.get(payload["session_id"], "S026")
    assert session.kind == "M5" and roleplay.briefs()[session.brief_id]["kind"] == "probability"
    assert payload["status"] == "pending" and payload["time_limit_s"] == 900
    assert payload["evidence_status"] == "Practised"
    assert "points" not in payload


def test_gre_can_finish_its_first_section_early_without_extra_time(client, monkeypatch):
    url = "/api/students/S028/mock/goals/GRE_QUANT/attempt"
    clock = [1000.0]
    monkeypatch.setattr(goal_mocks, "_now", lambda: clock[0])
    first = client.post(url).raise_for_status().json()
    token = {"attempt_id": first["attempt_id"]}
    clock[0] += 30
    second = client.post(f"{url}/advance", json=token).raise_for_status().json()
    assert second["section"] == 1 and second["deadline_at"] == 2590
    clock[0] += 12
    resumed = client.post(f"{url}/advance", json=token).raise_for_status().json()
    assert resumed["deadline_at"] == 2590 and resumed["remaining_s"] == 1548
