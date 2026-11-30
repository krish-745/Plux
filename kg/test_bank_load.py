"""Our own notes (bank/notes) and hints (kg/hints) load into their graphs (kg/load_pg.py)."""
import importlib
import os

import pytest


@pytest.mark.parametrize("graph", ["cs", "design"])
def test_bank_notes_parse_for_their_graph(graph, monkeypatch):
    monkeypatch.setenv("FUNDA_GRAPH", graph)
    import load_pg
    lp = importlib.reload(load_pg)
    srcs, files, texts = lp.bank_notes()
    notes = [n for ns in files.values() for n in ns]
    assert notes and len(srcs) == len(notes) == len(texts)
    for n in notes:
        assert n["id"].startswith("note_") and n["covers"] and texts[n["id"]]
        assert n["from_source"] in {s["id"] for s in srcs}


def test_hints_are_two_rungs():
    import load_pg
    for qid, (nudge, step) in load_pg.hints().items():
        assert qid and nudge.strip() and step.strip()
