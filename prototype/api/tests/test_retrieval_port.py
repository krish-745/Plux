"""retrieval_port over tech-1's kb search: the passage shape callers rely on, the off-topic floor, and the fallbacks.
Tests run with EMBEDDING_MODEL="" (conftest), so kb searches on word match and the no-vector off-topic rule applies."""

from __future__ import annotations

import pytest

from prototype.api import rag, retrieval_port, retrieve

CS = {"programme": "cs", "goal_id": None}
KEYS = {"id", "text", "note_id", "graph", "pages", "rank", "sources"}


@pytest.fixture(autouse=True)
def _db(client):
    yield


def test_kb_passages_keep_the_shape_and_cite_from_the_visible_graphs(monkeypatch):
    monkeypatch.setenv("RETRIEVAL", "kb")
    ps = retrieval_port.passages(CS, "flip flop latch clock", 3)
    assert ps and len(ps) <= 3
    for p in ps:
        assert KEYS <= set(p) and p["text"] and p["graph"] in retrieve.visible("cs")
        assert all(isinstance(x, int) for x in p["pages"])


def test_notes_come_before_links(monkeypatch):
    monkeypatch.setenv("RETRIEVAL", "kb")
    kinds = [p["id"].startswith("n_") for p in retrieval_port.passages(CS, "binary search tree insertion", 5)]
    assert kinds == sorted(kinds, reverse=True)


def test_off_topic_question_gets_no_passages_without_vectors(monkeypatch):
    monkeypatch.setenv("RETRIEVAL", "kb")
    assert retrieval_port.passages(CS, "zzqx flurbington", 3) == []


def test_rag_switch_and_fallback(monkeypatch):
    marker = [{"id": "x#0", "text": "t", "note_id": "x", "graph": "cs", "pages": [], "rank": 1.0, "sources": []}]
    monkeypatch.setattr(rag, "passages", lambda *a, **k: marker)
    monkeypatch.setenv("RETRIEVAL", "rag")
    assert retrieval_port.passages(CS, "anything", 3) is marker
    monkeypatch.setenv("RETRIEVAL", "kb")

    def boom(*a, **k):
        raise RuntimeError("kb down")

    monkeypatch.setattr(retrieve._kb, "passages", boom)
    assert retrieval_port.passages(CS, "anything", 3) is marker  # a kb error never breaks a turn


def test_budget_trims_the_passages(monkeypatch):
    monkeypatch.setenv("RETRIEVAL", "kb")
    ps = retrieval_port.passages(CS, "flip flop latch clock", 5, budget_tokens=50)
    assert len(ps) == 1 and len(ps[0]["text"]) <= 50 * 4  # the first passage is cut to the budget; nothing else fits


def _one(sql: str, *args):
    from prototype.api import db

    with db.cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchone()


def test_preferred_notes_come_first_once_and_within_k(monkeypatch):
    monkeypatch.setenv("RETRIEVAL", "kb")
    base = retrieval_port.passages(CS, "flip flop latch clock", 3)
    vis = list(retrieve.visible("cs"))
    other = _one("SELECT n.id FROM kg_notes n JOIN kg_nodes k ON k.id = n.id WHERE k.graph = ANY(%s) "
                 "AND NOT n.id = ANY(%s) AND n.note_text IS NOT NULL ORDER BY n.id LIMIT 1", vis, [p["id"] for p in base])
    ps = retrieval_port.passages(CS, "flip flop latch clock", 3, prefer=[other["id"], base[0]["id"]])
    ids = [p["id"] for p in ps]
    assert ids[0] == other["id"] and len(ids) == len(set(ids)) <= 3 and base[0]["id"] in ids
    assert KEYS <= set(ps[0]) and ps[0]["text"]


def test_a_preferred_note_the_student_cannot_see_is_dropped(monkeypatch):
    monkeypatch.setenv("RETRIEVAL", "kb")
    hidden = _one("SELECT n.id FROM kg_notes n JOIN kg_nodes k ON k.id = n.id WHERE NOT k.graph = ANY(%s) LIMIT 1",
                  list(retrieve.visible("cs")))
    if hidden is None:
        pytest.skip("no note outside the cs graphs")
    ps = retrieval_port.passages(CS, "flip flop latch clock", 3, prefer=[hidden["id"]])
    assert hidden["id"] not in [p["id"] for p in ps]


def test_item_notes_follow_derived_from():
    e = _one("SELECT e.src, e.dst FROM kg_edges e JOIN kg_notes n ON n.id = e.dst WHERE e.type = 'derived_from' LIMIT 1")
    if e is None:
        pytest.skip("no derived question seeded")
    assert e["dst"] in retrieval_port.item_notes(f"quiz_{e['src']}__some_topic")
    assert retrieval_port.item_notes(None) == []


def test_the_aside_instruction_allows_a_partial_answer():
    from prototype.api import context

    assert "cover none of it" in context.ASIDE_INSTRUCTION and "only part" in context.ASIDE_INSTRUCTION
