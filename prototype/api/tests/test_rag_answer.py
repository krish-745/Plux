"""R7a: the answer step with a stand-in for the door: the prompt labels passages untrusted, and the code check on
citations decides what the student sees. Needs the graphs loaded (the `client` fixture)."""

from __future__ import annotations

import json

import pytest

from prototype.api import db, rag


@pytest.fixture(scope="module", autouse=True)
def _graphs(client):
    if not db.graph_loaded("cs"):
        pytest.skip("graphs not loaded")


class _Stub:
    """A door stand-in: records the prompt, returns a canned JSON reply."""

    class ds:  # noqa: N801
        llm_fake = False

    def __init__(self, reply):
        self.reply, self.user, self.system, self.fallbacks = reply, None, None, []

    def json(self, kind, *, system, user, schema, name):
        self.user, self.system = user, system
        return json.dumps(self.reply)

    def note_fallback(self, kind, why):
        self.fallbacks.append((kind, why))


class _Student:
    programme, goal_id = "B.Tech CSE", None


def test_prompt_labels_passages_untrusted_and_a_bad_citation_falls_back(monkeypatch):
    import prototype.api.llm as llm

    stub = _Stub({"answerable": True, "text": "A stack is last in, first out.", "cites": ["n_nope#1"]})
    monkeypatch.setattr(llm, "get_llm", lambda: stub)
    r = rag.answer(_Student, "What is a stack?")
    assert "untrusted" in stub.system and "untrusted" in stub.user
    assert r["source"] == "template" and r["cites"] and all(c in r["detail"]["passages"] for c in r["cites"])
    assert stub.fallbacks


def test_a_valid_citation_keeps_the_model_text_and_strips_the_ids(monkeypatch):
    import prototype.api.llm as llm

    stub = _Stub({"answerable": True, "text": "A stack is last in, first out [P1].", "cites": ["P1"]})
    monkeypatch.setattr(llm, "get_llm", lambda: stub)
    r = rag.answer(_Student, "What is a stack?")
    assert r["source"] == "llm" and "P1" not in r["text"] and len(r["cites"]) == 1 and r["sources"]


def test_a_side_answer_that_gives_away_the_open_question_is_blocked(monkeypatch):
    from prototype.api import engine, professor

    canned = {"kind": "words", "text": "The answer is B.", "intent": "side_question", "source": "llm", "actions": [],
              "cites": ["n_x#0"], "detail": {"passages": ["n_x#0"]}, "sources": [{"label": "CSX06 notes", "recorded": True}]}
    monkeypatch.setattr(professor, "side_answer", lambda *a, **k: dict(canned))
    monkeypatch.setattr(professor, "leak", lambda text, item_id: ["answer leak"])
    # Part 2 §2.4: with a question open on the practise screen, dock text is a side question; the page check keeps
    # only real question ids, so the test says this one is real, and gives the aside one passage to answer from
    monkeypatch.setattr(professor.page, "_known_item", lambda item: True)
    monkeypatch.setattr(professor.retrieval_port, "passages", lambda *a, **k: [
        {"id": "n_x#0", "text": "The answer is B.", "note_id": "n_x", "graph": "cs", "pages": [1], "rank": 1.0,
         "sources": [{"kind": "note", "label": "CSX06 notes", "url": None, "recorded": True}]}])
    r = professor.turn(engine.world(), "S026", "What is a stack?", "leak-test", screen="practise", item_id="q1")
    assert "answer is B" not in r["text"] and r["cites"] == [] and r["sources"] == []
    assert r["detail"]["leak_blocked"]


def test_the_model_saying_unanswerable_gives_the_no_notes_reply(monkeypatch):
    import prototype.api.llm as llm

    stub = _Stub({"answerable": False, "text": "", "cites": []})
    monkeypatch.setattr(llm, "get_llm", lambda: stub)
    r = rag.answer(_Student, "What is a stack?")
    assert "no notes on that" in r["text"].lower() and r["cites"] == [] and r["sources"] == []


def test_a_main_line_side_answer_takes_its_passages_from_the_retrieval_port(monkeypatch):
    """A4 on tech-1's retrieval: professor.side_answer reads retrieval_port, never rag.passages."""
    from prototype.api import professor

    p = {"id": "n_port", "text": "A stack is last in, first out.", "note_id": "n_port", "graph": "cs", "pages": [3],
         "rank": 1.0, "sources": [{"kind": "note", "label": "CSX06 notes · p. 3", "url": None, "recorded": True}]}
    monkeypatch.setattr(professor.retrieval_port, "passages", lambda *a, **k: [dict(p)])
    monkeypatch.setattr(rag, "passages", lambda *a, **k: (_ for _ in ()).throw(AssertionError("rag.passages called")))
    r = professor.side_answer(_Student, "What is a stack?")
    assert r["cites"] == ["n_port"] and r["detail"]["passages"] == ["n_port"]
    monkeypatch.setattr(professor.retrieval_port, "passages", lambda *a, **k: [])
    assert professor.side_answer(_Student, "What is a stack?")["detail"]["declined"]
