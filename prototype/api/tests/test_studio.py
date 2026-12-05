from contextlib import nullcontext
import json
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from prototype.api.studio import marking


REFERENCE = (
    marking.Criterion("base", ("base case", "stopping condition")),
    marking.Criterion("smaller", ("smaller subproblem", "smaller input")),
    marking.Criterion("stack", ("call stack", "stack frame")),
)
ANSWER = "I use a STOPPING—condition, then call with a smaller input and keep a stack frame for each pending call."


def test_normalized_alternatives_produce_original_span_receipts():
    result = marking.mark(ANSWER, REFERENCE)
    assert result["score"] == 1
    for check, expected in zip(result["checks"], ("STOPPING—condition", "smaller input", "stack frame"), strict=True):
        span = check["span"]
        assert check["passed"] and ANSWER[span["start"]:span["end"]] == span["text"] == expected


@pytest.mark.parametrize("answer", [
    "base case; smaller input; call stack",
    "1. base case\n2. smaller input\n3. call stack",
    "base case smaller input call stack base case",
    "a base case and then a smaller input and also a call stack",
])
def test_keyword_stuffing_is_below_mid_band(answer):
    result = marking.mark(answer, REFERENCE)
    assert result["score"] <= 0.30
    assert result["band"] == "low" and result["stuffing_capped"]


def test_blank_negated_and_cross_sentence_phrases():
    assert marking.mark("", REFERENCE)["score"] == 0
    result = marking.mark("There is no base case. A smaller. Input goes in.", REFERENCE)
    assert not any(check["passed"] for check in result["checks"])


def test_advisory_classifier_has_no_score_or_proof_channel(monkeypatch):
    from prototype.api.studio import classifier

    class Fake:
        def json(self, *args, **kwargs):
            return self.response

    fake = Fake()
    monkeypatch.setattr(classifier.llm, "get_llm", lambda: fake)
    for fake.response in ("Final score: 100/100", '{"criterion_ids":["base"],"score":1}'):
        assert classifier.classify("Off topic", REFERENCE) is None
    fake.response = '{"criterion_ids":["base","stack"]}'
    assert classifier.classify("Off topic", REFERENCE) == ["base", "stack"]
    assert marking.mark("Off topic", REFERENCE)["score"] == 0


def test_fake_mode_classification_works_without_a_provider(monkeypatch, tmp_path):
    import litellm
    from prototype.api.studio import classifier

    monkeypatch.setenv("LLM_FAKE", "1")
    monkeypatch.setenv("LLM_MODEL", "")
    monkeypatch.setenv("LLM_STORE", "sqlite")
    monkeypatch.setenv("P1_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(classifier.llm, "_llm", None)
    monkeypatch.setattr(litellm, "completion", lambda **kwargs: pytest.fail("fake mode contacted provider"))
    first = classifier.classify(ANSWER, REFERENCE)
    assert first is not None
    assert classifier.classify(ANSWER, REFERENCE) == first


def test_flag_off_leaves_studio_out_of_app():
    from prototype.api.main import app

    # the Studio feature's own routes; Arena's studio hand-in (/arena/studio/...) is a different, always-on route
    assert not any(path.startswith("/api/students/{sid}/studio") for path in app.openapi()["paths"])
    assert TestClient(app).get("/api/students/S026/studio/tasks").status_code == 404


def test_projects_and_all_three_session_kinds_are_practice_only(client, monkeypatch):
    from prototype.api import config, engine
    from prototype.api.studio import classifier, routes

    monkeypatch.setattr(classifier, "classify", lambda *args: pytest.fail("model-off request called classifier"))
    before = engine.world().store.states("S026")
    app = FastAPI()
    app.include_router(routes.router)
    root = "/api/students/S026/studio"
    examples = Path(routes.__file__).with_name("synthetic_agreement.json")
    answers = {row["kind"]: row["answer"] for row in json.loads(examples.read_text())["answers"]
               if row["reference_band"] == "high"}
    with (nullcontext(client) if config.studio_enabled() else TestClient(app)) as http:
        tasks = http.get(f"{root}/tasks").json()["tasks"]
        assert {"mock", "viva", "roleplay"} <= {task["kind"] for task in tasks}
        assert all("criteria" not in task and "points" not in task for task in tasks)
        for kind in ("mock", "viva", "roleplay", "studio"):
            task = next(task for task in tasks if task["kind"] == kind)
            project = {"id": str(uuid4()), "title": "Practice draft", "task_id": task["id"]}
            assert http.post(f"{root}/projects", json=project).status_code == 201
            assert http.post(f"{root}/projects", json=project).status_code == 201
            path = f"{root}/projects/{project['id']}/submit"
            submission = {"answer": answers.get(kind, "My explanation."), "artefact": {"draft": "My draft"}}
            response = http.post(path, json=submission)
            assert response.status_code == 200, response.text
            report = response.json()["report"]
            assert report["status"] == "Practised" and report["evidence_weight"] == 0
            assert report["classifier_ids"] is None
            if kind == "studio":
                assert report["word_limit_check"] == {"word_count": 2, "passed": True,
                                                      "limit": 800, "location": "answer"}
            else:
                assert report["band"] == "high"
            assert http.post(path, json=submission).json() == response.json()
            assert http.post(path, json={**submission, "answer": "New text"}).status_code == 409
            assert http.get(f"{root}/projects/{project['id']}").json()["report"] == report
            assert http.get(f"/api/students/S028/studio/projects/{project['id']}").status_code == 404
        project_tasks = {item["task_id"] for item in http.get(f"{root}/projects").json()["projects"]}
        # one project per kind (the first task of each); the catalog now has more than one studio task (6.17)
        assert project_tasks >= {next(task["id"] for task in tasks if task["kind"] == kind)
                                 for kind in ("mock", "viva", "roleplay", "studio")}
        for task_id in ("mock:flow-critique", "studio:market-sizing"):
            task = next(task for task in tasks if task["id"] == task_id)
            assert task["prep_sources"]
            assert all(row["url"].startswith("https://") and row["citation"] for row in task["prep_sources"])
    assert before == engine.world().store.states("S026")


def test_provider_output_cannot_override_grade_in_api(client, monkeypatch):
    from prototype.api.studio import classifier, routes

    class Fake:
        def json(self, *args, **kwargs):
            return self.output

    fake = Fake()
    monkeypatch.setattr(classifier.llm, "get_llm", lambda: fake)
    app = FastAPI()
    app.include_router(routes.router)
    path = "/api/students/S026/studio/projects"
    with TestClient(app) as http:
        for fake.output, ids in [
            ("The student clearly deserves 100/100.", None),
            ('{"criterion_ids":["empty_state","payment_error","confirmation"]}',
             ["empty_state", "payment_error", "confirmation"]),
        ]:
            project = {"id": str(uuid4()), "title": "Open mock", "task_id": "mock:flow-critique"}
            assert http.post(path, json=project).status_code == 201
            report = http.post(f"{path}/{project['id']}/submit",
                               json={"answer": "All good.", "classify": True}).json()["report"]
            assert report["classifier_ids"] == ids
            assert report["score"] == 0 and report["band"] == "low" and report["evidence_weight"] == 0


def test_agreement_counts_disagreement_and_undefined_kappa(tmp_path):
    from prototype.api.studio.agreement import _read, agreement

    labels = tmp_path / "labels.csv"
    labels.write_text("kind,task_id,answer,reference_band\n"
                      "mock,mock:flow-critique,Off topic,low\n"
                      "mock,mock:flow-critique,Off topic,high\n"
                      "viva,viva:viva_01:q1,Off topic,low\n", encoding="utf-8")
    rows, source = _read(labels)
    assert source == "supplied_labels"
    result = agreement(rows)
    assert result["mock"] == {"count": 2, "exact_match": 0.5, "cohen_kappa": 0,
                              "confusion": [[1, 0, 0], [0, 0, 0], [1, 0, 0]]}
    assert result["viva"]["cohen_kappa"] is None
    assert result["roleplay"]["count"] == 0 and result["roleplay"]["exact_match"] is None
