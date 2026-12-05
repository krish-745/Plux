"""Offline T219/T221 contracts and scripted source-surface evals."""

import json
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from evals.plux.scripted import ScriptedModel
from prototype.api import notebook, retrieval_port, retrieve, source_material, tools
from prototype.api.plux import agent, router as plux_router
from prototype.api.studio import catalog, routes

CASES_PATH = Path(__file__).resolve().parents[3] / "evals" / "plux" / "source_surfaces.jsonl"
CASES = [json.loads(line) for line in CASES_PATH.read_text(encoding="utf-8").splitlines()]


def _note(skill_id, graph):
    return dict(id=f"n_{skill_id}", name="Study notes", text="A cited sentence.", graph=graph,
                pages=[2, 3], rank=0.8, sources=[])


@pytest.fixture(autouse=True)
def _reset_grounding(monkeypatch):
    monkeypatch.delenv("P1_EXTERNAL_GROUNDING", raising=False)


def test_contract_links_and_internal_passages_on_http(monkeypatch):
    skill = "conditional_probability_bayes"
    note = _note(skill, "cs")
    resource = dict(source_id="link", id="link", title="Link", graph="cs", rank=0.8, status="link",
                    url="https://example.org/resource", licence="proprietary")
    link = source_material._resource_passage(resource, skill) | {"text": "This must never be served."}
    linked = source_material._teaches("item", link) | {"text": "This must never be served."}
    monkeypatch.setattr(source_material, "_release_rows", lambda: ({skill: [link]}, {"item": [linked]}))
    monkeypatch.setattr(retrieve, "skill_materials", lambda graph, *_, **__: {"notes": [note] if graph == "cs" else []})
    app = FastAPI()
    app.include_router(source_material.router)
    http = TestClient(app)
    item_path = "/api/items/item/teaching-sources"
    passage_path = f"/api/skills/{skill}/passages"
    assert http.get("/openapi.json").json()["paths"]["/api/items/{item_id}/teaching-sources"]["get"]["responses"]["200"]
    assert http.get("/openapi.json").json()["paths"]["/api/skills/{skill_id}/passages"]["get"]["responses"]["200"]
    result, = http.get(item_path).json()
    assert result["url"] == resource["url"] and "text" not in result
    assert result["provenance"] == "external_by_skill" and result["citation"] == "Link"
    internal, = http.get(passage_path).json()
    assert internal["provenance"] == "internal" and internal["licence"] == "institute"
    assert internal["pages"] == [2, 3] and internal["citation"] == "Study notes, pp. 2–3"
    monkeypatch.setenv("P1_EXTERNAL_GROUNDING", "1")
    rows = http.get(passage_path).json()
    external = next(row for row in rows if row["id"] == "link")
    assert external["text"] == "" and external["url"] == resource["url"]
    assert rows[0] == internal


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_scripted_plux_source_cases(case, monkeypatch):
    graph, skill, goal = (case[key] for key in ("graph", "skill_id", "goal_id"))
    assert skill in source_material.goal_sets()[goal]["skill_ids"]
    monkeypatch.setattr(source_material, "profile_graphs", lambda _: (graph,))
    monkeypatch.setattr(source_material, "_item_skills", lambda _: [skill])
    monkeypatch.setattr("prototype.api.retrieval_port.item_notes", lambda _: [])
    monkeypatch.setattr(retrieve, "skill_materials", lambda *_, **__: {"notes": [_note(skill, graph)]
                                                                        if goal != "GOAL_CIVIL_SERVICES" else []})
    monkeypatch.setattr("prototype.api.engine.world",
                        lambda: SimpleNamespace(student_ids={"eval"}, profile=lambda _: SimpleNamespace(goal_id=goal)))
    name = case["tool"]
    args = {"query": name, "card": f"fixture-{skill}" if name == "learn_this" else skill}
    model = ScriptedModel([{"tool": "search_notes", "args": args}, {"text": "I found the study material."}])
    monkeypatch.setattr(agent, "_default_model", lambda _: SimpleNamespace(next=lambda offered, _: model.next(offered)))
    monkeypatch.setattr(agent.agent_context, "messages", lambda *_, **__: ([], {}))
    body = plux_router.TurnBody(student_id="eval", text=case["message"])
    events = [json.loads(row.removeprefix("data: ")) for row in plux_router.events(body)]
    result, = [event["result"] for event in events if event["type"] == "tool"]
    assert model.done and not events[-1]["fallback"]
    assert "search_notes" in model.seen_tools[0] and len(model.seen_tools[0]) <= 13
    assert "error" not in result
    if name == "learn_this":
        sources = result["teaching_sources"]
        assert sources and all(row["citation"] and "text" not in row for row in sources)
        assert any(row["provenance"] == "external_by_skill" and row["url"] for row in sources)
    elif name == "source_passages":
        row, = result["notes"]
        assert row["provenance"] == "internal" and row["citation"] and row["text"]
    else:
        assert result["status"] == "proposed"
        draft, = [event["data"] for event in events if event.get("kind") == "notebook_draft"]
        block, = draft["blocks"]
        assert block["kind"] == "citation" and block["content"]["citation"]
        assert result["citations"] == [block["content"]["citation"]]


def test_notebook_draft_reports_missing_skills_and_returns_saveable_blocks(monkeypatch):
    from prototype.api import engine

    monkeypatch.setattr(engine, "world", lambda: SimpleNamespace(profile=lambda _: object()))
    monkeypatch.setattr(source_material, "profile_graphs", lambda _: ("cs",))
    monkeypatch.setattr(retrieve, "skill_materials",
                        lambda graph, skill, **_: {"notes": [_note(skill, graph)] if skill == "known" else []})
    response = notebook.draft("eval", notebook.NotesRequest(skill_ids=["known", "missing", "known"]))
    assert response.status == "proposed" and response.missing_skill_ids == ["missing"]
    block, = response.blocks
    assert block.kind == "citation" and block.author == "verbatim"
    assert block.content["text"] == "A cited sentence." and block.content["pages"] == [2, 3]


def test_link_only_and_untrusted_requests_cannot_create_a_notes_proposal(monkeypatch):
    rows = [{"id": "link", "text": ""}]
    monkeypatch.setattr(source_material, "source_passages", lambda *_, **__: rows)
    assert source_material.notes_draft(["fixture"]) == {
        "status": "no_notes", "blocks": [], "missing_skill_ids": ["fixture"],
    }
    ctx = tools.Ctx(w=None, sid="eval", untrusted=True)
    assert tools.allowed("make_notes", ctx)
    assert ctx.notebook_draft is None


def test_free_text_tool_filters_before_truncating_grounding(monkeypatch):
    link = {"id": "link", "text": "legacy summary", "sources": [{"kind": "resource"}]}
    external = {"id": "ext", "provenance": "external", "status": "ship", "text": "External excerpt"}
    internal = {"id": "note", "provenance": "internal", "status": "internal", "text": "Internal excerpt"}
    monkeypatch.setattr(retrieval_port, "passages", lambda *_, **__: [link, external, internal])
    assert retrieval_port.study_passages(object(), "example", 1) == [internal]
    monkeypatch.setenv("P1_EXTERNAL_GROUNDING", "1")
    assert retrieval_port.study_passages(object(), "example", 2) == [internal, external]


def test_studio_prep_returns_founder_and_designer_links(monkeypatch):
    monkeypatch.setattr(routes, "_student", lambda _: nullcontext())
    tasks = {row["id"]: row for row in routes.tasks("eval")["tasks"]}
    for task in catalog.TASKS.values():
        if task.prep_skills:
            rows = tasks[task.id]["prep_sources"]
            assert rows and all(row["url"] and row["citation"] and "text" not in row for row in rows)
