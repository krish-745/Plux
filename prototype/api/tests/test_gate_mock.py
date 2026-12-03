"""Run the draft GATE session against the real regenerated CSE forms and Postgres."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest

from prototype.api import db, gate_mock
from scripts.draft_gate_digital_logic import regenerate


@pytest.fixture(scope="module")
def draft_dir(tmp_path_factory):
    cwd = regenerate.ROOT
    destination = tmp_path_factory.mktemp("gate-draft") / "forms"
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(sys, "argv", ["regenerate", "--out", str(destination)])
        regenerate.main()
    seed = cwd / "seed_data/kg/cs"
    prompts = {row["id"]: row["question_text"] for row in json.loads((seed / "kg_questions.json").read_text())}
    keys = {row["question_id"]: {**row, "question_text": prompts[row["question_id"]]}
            for row in json.loads((seed / "kg_answers.json").read_text())}
    keys.update({row["id"]: row for row in json.loads((destination / "draft_items.json").read_text())["items"]})
    return destination, keys


@pytest.fixture
def gate(client, draft_dir, monkeypatch):
    path, keys = draft_dir
    monkeypatch.setenv("GATE_DRAFT_FORMS_DIR", str(path))
    sid = client.get("/api/students").json()[0]["id"]
    with db.cursor() as cursor:
        cursor.execute("TRUNCATE p1_gate_mock")
    return client, f"/api/students/{sid}/mock/gate", path, keys


def _specs(path, i):
    form = json.loads((path / f"gate_form_{i}.json").read_text())
    return [item for section in form["sections"] for item in section["items"]]


def _with_points(points):
    return {"numerator": points, "denominator": 1}


def _answer(client, path, attempt, position, response):
    return client.put(f"{path}/answers/{position}", json={"attempt_id": attempt, "response": response})


def _submit(client, path, attempt):
    return client.post(f"{path}/submit", json={"attempt_id": attempt})


def _key(spec, keys):
    answer = keys[spec["id"]]["answer"]
    if spec["format"] == "numeric":
        return answer
    if spec["format"] == "mcq":
        return ord(answer) - ord("A")
    return sorted(ord(option) - ord("A") for option in answer if option in "ABCD")


def test_default_and_tracked_baseline_are_unavailable(gate, monkeypatch):
    client, root, _, _ = gate
    monkeypatch.delenv("GATE_DRAFT_FORMS_DIR")
    assert client.get(root).status_code == 404
    pivot = next(goal for goal in client.get("/api/goals").json() if goal["id"] == "GOAL_GATE_CS")
    assert not pivot["mock"]["available"]
    assert client.post(f"{root}/1").status_code == 404
    monkeypatch.setenv("GATE_DRAFT_FORMS_DIR", str(regenerate.ROOT / "bank/mocks/out"))
    assert client.get(root).status_code == 503
    pivot = next(goal for goal in client.get("/api/goals").json() if goal["id"] == "GOAL_GATE_CS")
    assert not pivot["mock"]["available"]


def test_three_regenerated_forms_score_100_and_never_expose_keys(gate, monkeypatch):
    client, root, draft, keys = gate
    monkeypatch.setattr(gate_mock, "_now", lambda: 1000.0)
    response = client.get(root)
    assert response.status_code == 200, response.text
    pivot = next(goal for goal in client.get("/api/goals").json() if goal["id"] == "GOAL_GATE_CS")
    assert pivot["mock"]["available"]
    forms = response.json()
    assert [form["id"] for form in forms] == ["1", "2", "3"]
    all_ids = set()
    for i, form in enumerate(forms, 1):
        specs = _specs(draft, i)
        assert all_ids.isdisjoint(spec["id"] for spec in specs)
        all_ids.update(spec["id"] for spec in specs)
        assert form["sections"] == [{"name": "General Aptitude", "questions": 10, "marks": 15},
                                    {"name": "Technical", "questions": 55, "marks": 85}]
        assert form["duration_s"] == 10800 and form["max_marks"] == 100
        path = f"{root}/{i}"
        assert client.get(path).json()["status"] == "ready"
        response = client.post(path)
        assert response.status_code == 200, response.text
        state = response.json()
        assert state["deadline_at"] - state["started_at"] == 10800
        assert state["remaining_s"] == 10800
        assert len(state["questions"]) == 65 and state["responses"] == {}
        assert "result" not in state
        for position, (question, spec) in enumerate(zip(state["questions"], specs, strict=True), 1):
            assert set(question) == {"position", "section", "format", "text", "options", "marks"}
            assert question["position"] == position
            assert question["format"] == ("nat" if spec["format"] == "numeric" else spec["format"])
            assert question["marks"] == spec["marks"] and spec["id"] not in response.text
            if question["format"] == "nat":
                assert question["options"] is None
            else:
                assert len(question["options"]) == 4
            answer = _key(spec, keys)
            update = _answer(client, path, state["attempt_id"], position, answer)
            assert update.status_code == 200, update.text
        result = _submit(client, path, state["attempt_id"]).json()
        assert result["status"] == "complete"
        assert result["result"]["marks"] == _with_points(100)
        assert [section["marks"] for section in result["result"]["sections"]] == [_with_points(15), _with_points(85)]
        assert client.get(path).json() == result
        assert _submit(client, path, state["attempt_id"]).json() == result
    assert len(all_ids) == 195


def test_deadline_submits_saved_answers_and_rejects_late_changes(gate, monkeypatch):
    client, root, draft, keys = gate
    path = f"{root}/1"
    now = 1000.0
    monkeypatch.setattr(gate_mock, "_now", lambda: now)
    started = client.post(path).json()
    token = started["attempt_id"]
    first = _specs(draft, 1)[0]
    response = _key(first, keys)
    assert _answer(client, path, token, 1, response).status_code == 200
    now += 10799
    resumed = client.get(path).json()
    assert resumed == client.post(path).json()
    assert resumed["remaining_s"] == 1 and resumed["responses"] == {"1": response}
    now += 1
    assert _answer(client, path, token, 1, None).status_code == 409
    complete = client.get(path).json()
    assert complete["status"] == "complete" and complete["reason"] == "time_limit"
    assert complete["submitted_at"] == started["deadline_at"]
    assert complete["result"]["marks"] == _with_points(first["marks"])
    now += 60
    assert complete == client.post(path).json() == _submit(client, path, token).json()
    assert _submit(client, path, "00000000-0000-0000-0000-000000000000").status_code == 409


def test_strict_marking_and_concurrent_submit(gate, monkeypatch):
    client, root, draft, keys = gate
    monkeypatch.setattr(gate_mock, "_now", lambda: 1000.0)
    for i in range(1, 4):
        specs = _specs(draft, i)
        fixed = next((j for j, item in enumerate(specs, 1) if keys[item["id"]]["answer"] == "-1.375"), None)
        if fixed is not None:
            break
    path = f"{root}/{i}"
    token = client.post(path).json()["attempt_id"]
    one_mark, mcq, msq, integer = (next(j for j, item in enumerate(specs, 1) if predicate(item))
                         for predicate in (lambda item: item["format"] == "mcq" and item["marks"] == 1 and "section" not in item,
                                           lambda item: item["format"] == "mcq" and item["marks"] == 2 and "section" in item,
                                           lambda item: item["format"] == "msq",
                                           lambda item: item["format"] == "numeric" and
                                           "exact integer" in keys[item["id"]]["question_text"] and
                                           "or round to 3 decimal places" not in keys[item["id"]]["question_text"]))
    for pos, invalid in [(mcq, True), (mcq, "1"), (mcq, 4), (msq, [0, 0]), (msq, []), (msq, [4]),
                         (integer, "2.0"), (fixed, -1.375), (fixed, "-1.3750"), (fixed, "-1.37"),
                         (fixed, "-11/8"), (fixed, "-1375e-3")]:
        assert _answer(client, path, token, pos, invalid).status_code == 422
    assert _answer(client, path, token, 66, "1").status_code == 422
    wrong_mcq = (_key(specs[mcq - 1], keys) + 1) % 4
    wrong_one = (_key(specs[one_mark - 1], keys) + 1) % 4
    incomplete_msq = _key(specs[msq - 1], keys)[:1]
    correct_integer = _key(specs[integer - 1], keys)
    for pos, answer in [(mcq, wrong_mcq), (one_mark, wrong_one), (msq, incomplete_msq), (fixed, "-1.374"),
                        (integer, correct_integer), (integer, None)]:
        assert _answer(client, path, token, pos, answer).status_code == 200
    with ThreadPoolExecutor(max_workers=2) as pool:
        first, second = list(pool.map(lambda _: _submit(client, path, token), range(2)))
    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()
    result = first.json()["result"]
    assert result["marks"] == _with_points(-1)
    assert (result["correct"], result["wrong"], result["unanswered"]) == (0, 4, 61)
    assert result["sections"][0]["marks"] == {"numerator": -1, "denominator": 3}
    assert result["sections"][1]["marks"] == {"numerator": -2, "denominator": 3}


def test_a_replaced_form_cannot_reinterpret_saved_answer_positions(gate, monkeypatch, tmp_path):
    client, root, draft, _ = gate
    path = f"{root}/1"
    for file in draft.iterdir():
        (tmp_path / file.name).write_bytes(file.read_bytes())
    monkeypatch.setenv("GATE_DRAFT_FORMS_DIR", str(tmp_path))
    token = client.post(path).json()["attempt_id"]
    form_path = tmp_path / "gate_form_1.json"
    doc = json.loads(form_path.read_text())
    items = doc["sections"][0]["items"]
    items[0], items[1] = items[1], items[0]
    form_path.write_text(json.dumps(doc))
    assert client.get(path).status_code == 409
    assert client.post(path).status_code == 409
    assert _answer(client, path, token, 1, None).status_code == 409
    assert _submit(client, path, token).status_code == 409
