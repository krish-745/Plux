"""Offline T219/T221 contracts and scripted source-surface evals."""

import json
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from prototype.api import notebook, professor, retrieve, source_material, tools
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
    monkeypatch.setattr(tools.db, "cursor", lambda: nullcontext(SimpleNamespace(execute=lambda *_: None)))
    world = SimpleNamespace(profile=lambda _: SimpleNamespace(goal_id=goal))
    name = case["tool"]
    args = {"item_id": f"fixture-{skill}"} if name == "learn_this" else (
        {"skill_id": skill} if name == "source_passages" else {"skill_ids": [skill]}
    )
    tool_results = []

    def complete_tools(*, messages, tools, **_):
        assert name in {entry["function"]["name"] for entry in tools}
        if messages and messages[-1]["role"] == "tool":
            tool_results.append(json.loads(messages[-1]["content"]))
            return SimpleNamespace(ok=True, text="I found the study material."), []
        return SimpleNamespace(ok=True, text=None), [
            dict(id="fixture", name=name, raw=json.dumps(args), arguments=args),
        ]

    monkeypatch.setattr(professor.context, "assemble", lambda *_, **__: ([], {"sections": [], "tokens": 0}))
    monkeypatch.setattr(professor.page, "for_model", lambda *_, **__: {})
    monkeypatch.setattr(professor, "humanize", lambda text: text)
    for helper in ("_focus", "_facts_for", "_plan_shown"):
        monkeypatch.setattr(professor, helper, lambda *_, **__: {})
    turn = professor.Turn(sid="eval", session="eval", text=case["message"], thread={"id": "eval"})
    llm = SimpleNamespace(door=SimpleNamespace(complete_tools=complete_tools), _count=lambda *_: None)
    loop = professor.loop_events(world, turn, llm, {}, {"text": "Study material unavailable."}, [])
    with pytest.raises(StopIteration) as finished:
        while True:
            next(loop)
    response = finished.value.value
    result, = tool_results
    assert "error" not in result
    if name == "learn_this":
        sources = result["teaching_sources"]
        assert sources and all(row["citation"] and "text" not in row for row in sources)
        assert any(row["provenance"] == "external_by_skill" and row["url"] for row in sources)
    elif name == "source_passages":
        row, = result["passages"]
        assert row["provenance"] == "internal" and row["citation"] and row["text"]
    else:
        assert result["status"] == "proposed"
        block, = result["blocks"]
        assert block["kind"] == "citation" and block["content"]["citation"]
        assert response["actions"][0]["draft"]["blocks"] == [block]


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


def test_studio_prep_returns_founder_and_designer_links(monkeypatch):
    monkeypatch.setattr(routes, "_student", lambda _: nullcontext())
    tasks = {row["id"]: row for row in routes.tasks("eval")["tasks"]}
    for task in catalog.TASKS.values():
        if task.prep_skills:
            rows = tasks[task.id]["prep_sources"]
            assert rows and all(row["url"] and row["citation"] and "text" not in row for row in rows)
