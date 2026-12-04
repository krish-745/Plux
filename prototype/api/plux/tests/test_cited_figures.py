"""T223. Local crop metadata only, with a fake carrier cursor and scripted model."""
import json
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest
from jsonschema import Draft202012Validator, ValidationError

from kb import retrieve
from prototype.api import engine, retrieval_port
from prototype.api.plux import lanes, tools
from prototype.api.plux.agent import TurnIn, run_turn
from prototype.api.plux.ledger import MemoryLedger

SAMPLES = Path(__file__).with_name("fixtures") / "figures.json"
SCHEMA = Path(__file__).resolve().parents[4] / "kb/contracts/figure.schema.json"


@pytest.fixture
def figure_rows():
    return json.loads(SAMPLES.read_text(encoding="utf-8"))


@pytest.fixture
def carrier(monkeypatch, figure_rows):
    class Cursor:
        calls = 0

        def execute(self, sql, params):
            self.calls += 1
            assert "kg_external_passages" in sql
            assert "p.passage->'reviewed' = 'true'::jsonb" in sql
            self.params = params

        def fetchall(self):
            # Deliberately include unreviewed rows so this also exercises the Python gate.
            return [{"passage": r} for r in figure_rows if r["graph"] in self.params["graphs"]
                    and (self.params["skill"] in r["skill_ids"]
                         or (self.params["passage"] is not None
                             and self.params["passage"] in (r["id"], r.get("passage_id"))))]

    cursor = Cursor()

    @contextmanager
    def connect():
        yield cursor

    monkeypatch.setattr(retrieve.db, "cursor", connect)
    return cursor


def test_figure_contract(figure_rows):
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    assert len(figure_rows) == 5
    assert len({r["image_ref"] for r in figure_rows}) == 5
    for row in figure_rows:
        validator.validate(row)
        assert row["source_id"] and row["page"] > 0 and row["caption"]
        assert row["reviewed"] is False
    with pytest.raises(ValidationError):
        validator.validate({**figure_rows[0], "reviewed": True})
    with pytest.raises(ValidationError):
        validator.validate({**figure_rows[0], "image_ref": "../unreviewed.jpg"})


def test_retrieval_requires_flag_and_human_review(monkeypatch, figure_rows, carrier):
    row = figure_rows[0]
    selector = {"skill_id": row["skill_ids"][0]}
    monkeypatch.delenv("PLUX_FIGURES", raising=False)
    assert retrieve.figure_passages(["me"], **selector) == []
    assert carrier.calls == 0
    monkeypatch.setenv("PLUX_FIGURES", "1")
    assert retrieve.figure_passages(["me"], **selector) == []
    assert retrieval_port._shape([row]) == []
    row.update(reviewed="true", reviewed_by="tech-pm")
    assert retrieve.figure_passages(["me"], **selector) == []
    row.update(reviewed=True, reviewed_by=None)
    assert retrieve.figure_passages(["me"], **selector) == []
    row.update(reviewed_by="tech-pm")
    assert retrieve.figure_passages(["cs"], **selector) == []
    assert retrieve.figure_passages(["me"], **selector) == [row]
    row["passage_id"] = "n_associated"
    result, = retrieval_port.figure_passages({"programme": "me"}, passage_id="n_associated")
    for field in ("source_id", "page", "caption", "citation", "image_ref", "reviewed"):
        assert result[field] == row[field]
    assert result["pages"] == [row["page"]]
    row.update(provenance="external", status="ship", licence="CC-BY-4.0")
    assert retrieve.figure_passages(["me"], **selector) == []
    row.update(provenance="internal", status="internal", licence="institute")
    monkeypatch.delenv("PLUX_FIGURES", raising=False)
    assert retrieval_port._shape([row]) == []


def test_plux_attaches_one_reviewed_figure_without_sending_metadata_to_model(monkeypatch, figure_rows, carrier):
    monkeypatch.setattr(engine, "current_world", lambda: SimpleNamespace(profile=lambda sid: {"programme": "me"}))
    row = figure_rows[0]
    args = {"skill_id": row["skill_ids"][0], "passage_id": None}
    ctx = tools.Ctx("S900", "main", False, {}, [])
    monkeypatch.delenv("PLUX_FIGURES", raising=False)
    assert lanes.offered("main") == set(tools.NAMES)
    assert "attach_figure" not in lanes.agent_offered("main")
    assert tools.run("attach_figure", args, ctx) == {"none": True}
    assert carrier.calls == 0

    monkeypatch.setenv("PLUX_FIGURES", "1")
    assert "attach_figure" in lanes.offered("main")
    assert "attach_figure" in lanes.agent_offered("main")
    assert "attach_figure" not in lanes.agent_offered("main", roleplay=True)
    assert tools.run("attach_figure", args, ctx) == {"none": True}
    assert not ctx.shows
    assert tools.run("attach_figure", {**args, "passage_id": row["id"]}, ctx)["error"] == "blocked"

    row.update(reviewed=True, reviewed_by="tech-pm")
    attached = tools.run("attach_figure", {"passage_id": row["id"]}, ctx)
    assert attached["figure"]["citation"] == row["citation"]
    assert tools.run("attach_figure", args, ctx) == {"none": True}

    class Model:
        def next(self, offered, messages):
            if messages[-1]["role"] == "tool":
                assert json.loads(messages[-1]["content"]) == {"attached": True}
                return {"text": "Here is a figure."}
            assert "attach_figure" in offered
            return {"tool": "attach_figure", "args": args}

    out = run_turn(TurnIn("S900", "Can you show a figure?"), model=Model(), ledger=MemoryLedger())
    assert not out.fallback_used
    show, = out.shows
    assert show["kind"] == "figure"
    figure = show["data"]
    assert figure["id"] == row["id"] and figure["citation"] == row["citation"]
    assert figure["image_ref"] == row["image_ref"] and figure["reviewed"] is True
    assert out.cites == [row["id"]]
