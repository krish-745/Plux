"""LLM v2 step 2b: side answers stream one checked sentence at a time (speed test 2026-12-01: first sentence p50 3.3 s
because the whole JSON answer arrived at once). The citations come before the text, so the citation check still runs
before the student sees a word, and each sentence passes the leak check before it is shown."""

from __future__ import annotations

import json
import uuid

import pytest

from prototype.api import jsonstream


# ---------------- the parser ----------------

def _feed_all(raw: str, size: int):
    p = jsonstream.TextFieldStream()
    heads, text = [], ""
    for i in range(0, len(raw), size):
        head, piece = p.feed(raw[i:i + size])
        if head is not None:
            heads.append(head)
        text += piece
    return p, heads, text


@pytest.mark.parametrize("size", [1, 2, 3, 7, 1000])
def test_the_parser_gives_the_head_once_then_the_text_in_pieces(size):
    raw = json.dumps({"answerable": True, "cites": ["P1", "P2"],
                      "text": 'A "stack" is LIFO.\nPush adds \\ pops é \U0001F600 removes.'})
    p, heads, text = _feed_all(raw, size)
    assert heads == [{"answerable": True, "cites": ["P1", "P2"]}]
    assert text == 'A "stack" is LIFO.\nPush adds \\ pops é \U0001F600 removes.'
    assert p.done


def test_text_before_the_citations_gives_an_empty_head():
    p, heads, text = _feed_all(json.dumps({"text": "Hi there.", "answerable": True, "cites": ["P1"]}), 4)
    assert heads == [{}] and text == "Hi there." and p.done


# ---------------- a whole turn ----------------

PASSAGE = {"id": "n_stack#0", "text": "A stack is last in, first out. Push adds, pop removes.", "note_id": "n_stack",
           "graph": "cs", "pages": [3], "rank": 1.0,
           "sources": [{"kind": "note", "label": "CSX06 notes · p. 3", "url": None, "recorded": True}]}


class _Res:
    def __init__(self, text, ok=True, finish="stop"):
        self.ok, self.text, self.finish_reason, self.effort = ok, text, finish, "low"
        self.error_kind, self.thinking = None, None


class _JsonStream:
    def __init__(self, pieces, log):
        self.pieces, self.log, self.result = pieces, log, None

    def events(self):
        try:
            for p in self.pieces:
                self.log.append(("piece", p))
                yield ("text", p)
        finally:
            self.result = _Res("".join(self.pieces))

    def close(self):
        pass


class _LLM:
    class ds:
        llm_fake = False

    def __init__(self, obj, size=6):
        raw = json.dumps(obj)
        self.pieces = [raw[i:i + size] for i in range(0, len(raw), size)]
        self.log: list = []

    def stream_json(self, kind, messages, *, schema, name):
        assert [k for k in schema["properties"]][-1] == "text"  # the text comes last, after what code checks
        return _JsonStream(self.pieces, self.log)

    def note_fallback(self, *a):
        pass

    def _count(self, *a):
        pass


def _run(client, monkeypatch, llm, text="What is a stack?"):
    from prototype.api import engine, professor
    from prototype.api.tests.test_stream import _sid

    monkeypatch.setattr(professor, "get_llm", lambda: llm)
    monkeypatch.setattr(professor.retrieval_port, "passages", lambda *a, **k: [dict(PASSAGE)])
    out = []
    for ev, data in professor.turn_events(engine.world(), _sid(43), text, client_turn_id=uuid.uuid4().hex):
        if ev == "sentence":
            out.append(("sentence", data, len(llm.log)))
        elif ev == "final":
            out.append(("final", data, len(llm.log)))
    return out


def test_a_main_line_side_answer_streams_its_sentences_before_the_reply_ends(client, monkeypatch):
    llm = _LLM({"answerable": True, "cites": ["P1"],
                "text": "A stack is last in, first out [P1]. Push adds an item and pop removes the top one."})
    out = _run(client, monkeypatch, llm)
    sentences = [(d, n) for k, d, n in out if k == "sentence"]
    assert [d for d, _ in sentences] == ["A stack is last in, first out.",
                                        "Push adds an item and pop removes the top one."]
    assert sentences[0][1] < len(llm.pieces)  # shown while the model was still writing
    final = out[-1][1]
    assert final["source"] == "llm" and final["cites"] == ["n_stack#0"] and final["sources"]
    assert "P1" not in final["text"]


def test_no_valid_citation_shows_nothing_from_the_model(client, monkeypatch):
    llm = _LLM({"answerable": True, "cites": ["P9"], "text": "Made up. Not from the notes."})
    out = _run(client, monkeypatch, llm)
    final = out[-1][1]
    assert final["source"] == "template" and "Made up" not in " ".join(d for k, d, _ in out if k == "sentence")


def test_a_declined_answer_says_there_are_no_notes(client, monkeypatch):
    llm = _LLM({"answerable": False, "cites": [], "text": ""})
    final = _run(client, monkeypatch, llm)[-1][1]
    assert "no notes on that" in final["text"].lower() and final["cites"] == []


def test_an_aside_streams_too(client, monkeypatch):
    llm = _LLM({"answerable": True, "cites": ["P1"], "answered_from": "notes",
                "text": "A stack is last in, first out [P1]. Pop removes the top item."})
    out = _run(client, monkeypatch, llm, "/btw what is a stack?")
    sentences = [(d, n) for k, d, n in out if k == "sentence"]
    assert sentences and sentences[0][0] == "A stack is last in, first out." and sentences[0][1] < len(llm.pieces)
    assert out[-1][1]["source"] == "llm" and out[-1][1]["cites"] == ["n_stack#0"]
