"""R7a: passages(), the citation check, and the Professor's side-question route. Needs the graphs loaded (the `client`
fixture starts the app on the test database, which loads them). No model is called: LLM_MODEL is empty."""

from __future__ import annotations

import pytest

from prototype.api import db, rag


@pytest.fixture(scope="module", autouse=True)
def _graphs(client):
    if not db.graph_loaded("cs"):
        pytest.skip("graphs not loaded")


def test_passages_come_back_ranked_with_a_source():
    ps = rag.passages(["cs", "common"], "What is a stack?")
    assert ps and len(ps) <= 5
    assert all(p["sources"] and p["sources"][0]["recorded"] and p["text"] for p in ps)
    assert all(p["graph"] in ("cs", "common") for p in ps)


def test_passages_are_scoped_to_the_students_graphs():
    assert rag.passages(["founder"], "What is a hash table?") == []
    assert rag.passages(["cs", "common"], "What is a hash table?")


def test_nothing_matches_gives_nothing():
    assert rag.passages(["cs", "common"], "What is a semaphore?") == []
    assert rag.passages(["cs", "common"], "what is the") == []


def test_passage_budget_caps_the_total(monkeypatch):
    monkeypatch.setenv("CHAT_PASSAGE_TOKENS", "300")
    ps = rag.passages(["cs", "common"], "What is a cache hit?", k=5)
    assert 1 <= len(ps) <= 2 and sum(len(p["text"]) for p in ps) // 4 <= 300 + 250


def test_check_cites_drops_ids_that_were_not_returned():
    ps = rag.passages(["cs", "common"], "What is a stack?")
    got = rag.check_cites(["P1", ps[0]["id"], "n_made_up#9", "P99"], ps)
    assert [p["id"] for p in got] == [ps[0]["id"]]
    assert rag.check_cites([], ps) == [] and rag.check_cites("P1", ps) == []


def test_no_passages_says_no_notes_and_returns_to_the_plan(client):
    r = client.post("/api/professor/turn", json={"student_id": "S026", "text": "What is a semaphore?"}).json()
    assert "no notes on that" in r["text"].lower() and r["sources"] == [] and r["cites"] == []
    assert any(a.get("target") == "today" for a in r["actions"])


def test_side_question_is_answered_with_sources_then_the_next_message_is_the_plan(client):
    r = client.post("/api/professor/turn", json={"student_id": "S026", "text": "What is a hash table?"}).json()
    assert r["intent"] == "side_question" and r["source"] == "template"
    assert r["text"].startswith("From your notes:") and r["sources"] and r["sources"][0]["recorded"]
    assert set(r["cites"]) <= set(r["detail"]["passages"]) and r["cites"]
    nxt = client.post("/api/professor/turn", json={"student_id": "S026", "text": "What should I do next?"}).json()
    assert nxt["intent"] == "what_next"


def test_an_edited_note_is_searchable_after_a_sync():
    """An Adminer or admin edit to a note's text reaches the index (it used to add new notes only)."""
    with db.cursor() as cur:
        cur.execute("SELECT k.id, k.note_text FROM kg_notes k JOIN kg_nodes n ON n.id = k.id WHERE n.graph = 'cs' LIMIT 1")
        row = cur.fetchone()
        cur.execute("UPDATE kg_notes SET note_text = coalesce(note_text, '') || ' zorblaxian quadruple' WHERE id = %s",
                    (row["id"],))
        try:
            rag.sync_index(cur)
            cur.execute("SELECT count(*) n FROM p1_note_fts WHERE note_id = %s AND v @@ to_tsquery('english', 'zorblaxian')",
                        (row["id"],))
            assert cur.fetchone()["n"] == 1
        finally:
            cur.execute("UPDATE kg_notes SET note_text = %s WHERE id = %s", (row["note_text"], row["id"]))
            rag.sync_index(cur)
