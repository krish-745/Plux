"""The full Quant run and its retry, deadline and public-data boundaries."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from decimal import Decimal
from fractions import Fraction

from bank.games.market_making.engine import Game
from prototype.api import quant_mock


def _path(client):
    sid = client.get("/api/students").json()[0]["id"]
    return f"/api/students/{sid}/mock/quant"


def _answer(client, path, step, response):
    return client.post(f"{path}/action", json={"type": "answer", "step": step, "response": response})


def _right(form, spec):
    item = form.release.supply.items[spec["id"]]
    if item.format == "mcq":
        return min(item.key.correct)
    if item.key.rational is not None:
        return str(item.key.rational)
    return format(Decimal(str(item.key.correct)), "f")


def test_every_form_has_checkable_keys(client):
    for form_id in ("1", "2", "3"):
        form = quant_mock._form(form_id)
        actions = []
        for step, spec in enumerate(form.objective):
            response = _right(form, spec)
            actions.append({"type": "answer", "step": step, "response": response})
        graded = quant_mock._grade(form, actions, full_market=False)
        scores = quant_mock._objective_score(form, graded["results"])
        assert [part["right"] for part in scores] == [80, 15, 10]
        assert [part["points"] for part in scores] == [80, 15, 10]


def test_quant_mock_plays_through_and_resumes(client, monkeypatch):
    monkeypatch.setattr(quant_mock, "_now", lambda: 1000.0)
    root = _path(client)
    forms = client.get(root).json()
    assert [form["id"] for form in forms] == ["1", "2", "3"]
    assert [part["questions"] for part in forms[0]["sections"]] == [80, 15, 10, 0]
    assert forms[0]["label"] == "reported format"
    assert forms[0]["sections"][0]["time_limit_s"] == 480
    assert forms[0]["sections"][-1]["turns"] == 60
    assert client.get(f"{root}/4").status_code == 422

    path = f"{root}/1"
    assert client.get(path).json()["status"] == "ready"
    assert _answer(client, path, 0, 0).status_code == 409
    state = client.post(path).json()
    assert state["remaining_s"] == 480
    assert client.post(path).json() == state

    form = quant_mock._form("1")
    right = wrong = skipped = 0
    answered_fraction = False
    for step in range(105):
        assert state["step"] == step
        assert state["section"] == (0 if step < 80 else 1 if step < 95 else 2)
        question = state["question"]
        assert set(question) == {"format", "text", "options"}
        response = _right(form, form.objective[step])
        if question["format"] == "numeric" and not answered_fraction:
            fraction = Fraction(response)
            assert _answer(client, path, step, "1/0").status_code == 422
            response = f"{fraction.numerator * 2}/{fraction.denominator * 2}"
            answered_fraction = True
        if step == 1:
            response = (response + 1) % len(question["options"])
            wrong += 1
        elif step == 2:
            response = None
            skipped += 1
        elif step < 80:
            right += 1
        if step == 0:
            assert _answer(client, path, step, True).status_code == 422
            assert _answer(client, path, step, "0").status_code == 422
            assert _answer(client, path, step, 99).status_code == 422
        result = _answer(client, path, step, response)
        assert result.status_code == 200, result.text
        state = result.json()
        if step == 0:
            assert _answer(client, path, step, response).json() == state
            assert client.get(path).json() == state
            assert _answer(client, path, step, None).status_code == 409
    assert answered_fraction

    game = Game(form.scenario)
    quote = {"type": "quote", "step": 105, "bid": 98, "ask": 102, "size": 1}
    assert client.post(f"{path}/action", json={**quote, "bid": 102}).status_code == 422
    assert client.post(f"{path}/action", json={**quote, "size": 0}).status_code == 422
    assert client.post(f"{path}/action", json={**quote, "bid": 98.0}).status_code == 422
    assert client.post(f"{path}/action", json={**quote, "seed": 0}).status_code == 422
    assert _answer(client, path, 105, 0).status_code == 422
    for turn in range(60):
        assert state["step"] == 105 + turn
        assert "market_score" not in state
        market = state["market"]
        assert set(market) == {"turn", "turns", "tick_size", "inventory", "inventory_limit", "last_fills", "example_quote"}
        assert market["turn"] == turn + 1
        assert market["inventory"] == game.inventory
        quote["step"] = state["step"]
        fills = game.quote(quote["bid"], quote["ask"], quote["size"])
        result = client.post(f"{path}/action", json=quote)
        assert result.status_code == 200, result.text
        state = result.json()
        if turn < 59:
            assert state["market"]["last_fills"] == fills
            assert all(set(fill) == {"side", "price", "size"} for fill in fills)
        if turn in (0, 59):
            assert client.post(f"{path}/action", json=quote).json() == state
            assert client.get(path).json() == state
    assert state["status"] == "complete"
    assert set(state) == {"status", "name", "label", "sections", "objective_scores", "market_score", "wrong_items"}
    assert len(state["wrong_items"]) == wrong
    assert all("teaching_sources" in review for review in state["wrong_items"])
    assert state["market_score"] == game.scores()
    sprint, probability, sequences = state["objective_scores"]
    assert (sprint["points"], sprint["right"], sprint["wrong"], sprint["skipped"]) == (
        right - wrong, right, wrong, skipped,
    )
    assert probability["points"] == 15 and sequences["points"] == 10
    assert client.post(f"{path}/action", json={**quote, "step": 165}).status_code == 422


def test_quant_sprint_expires_and_cannot_be_restarted(client, monkeypatch):
    now = 1000.0
    monkeypatch.setattr(quant_mock, "_now", lambda: now)
    path = f"{_path(client)}/2"
    assert client.post(path).json()["step"] == 0
    assert _answer(client, path, 0, 0).json()["step"] == 1
    now += 479
    assert client.post(path).json()["remaining_s"] == 1

    now += 1
    state = client.get(path).json()
    assert (state["step"], state["section"], state["position"], state["remaining_s"]) == (80, 1, 1, 1200)
    assert _answer(client, path, 1, 0).status_code == 409
    assert client.post(path).json() == state
    assert _answer(client, path, 80, None).json()["step"] == 81


def test_same_step_concurrent_updates_are_serialized(client, monkeypatch):
    monkeypatch.setattr(quant_mock, "_now", lambda: 1000.0)
    path = f"{_path(client)}/3"
    assert client.post(path).json()["step"] == 0
    with ThreadPoolExecutor(max_workers=2) as pool:
        requests = [pool.submit(_answer, client, path, 0, option) for option in (0, 1)]
        assert sorted(request.result().status_code for request in requests) == [200, 409]
    assert client.get(path).json()["step"] == 1


def test_updated_scenario_cannot_reinterpret_saved_attempt(client, monkeypatch):
    sid = client.get("/api/students").json()[1]["id"]
    path = f"/api/students/{sid}/mock/quant/1"
    assert client.post(path).json()["step"] == 0
    assert _answer(client, path, 0, 0).json()["step"] == 1

    form = quant_mock._form("1")
    modified = replace(form, scenario={**form.scenario, "seed": form.scenario["seed"] + 1})
    with monkeypatch.context() as patch:
        patch.setattr(quant_mock, "_form", lambda form_id: modified)
        assert client.get(path).status_code == 409
        assert client.post(path).status_code == 409
        assert _answer(client, path, 1, None).status_code == 409

    assert client.get(path).json()["step"] == 1
