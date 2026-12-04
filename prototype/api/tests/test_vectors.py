"""WP 5b (memory-architecture-v2 §12): embeddings for memories, in fake mode. Hybrid is switched on per test only."""

from __future__ import annotations

import time

import pytest

from prototype.api import db, memory_store, vectors


@pytest.fixture
def hybrid(client, monkeypatch):
    from prototype.api import llm

    monkeypatch.setenv("MEMORY_RETRIEVAL", "hybrid")
    monkeypatch.setenv("LLM_FAKE", "1")
    monkeypatch.setattr(llm, "_llm", None)
    if not vectors.available():
        pytest.skip("pgvector is not available in this database")
    yield
    monkeypatch.setattr(llm, "_llm", None)


def _sid(i: int) -> str:
    from prototype.api.engine import world

    ids = list(world().student_ids)
    return ids[i % len(ids)]


def _clean(sid: str) -> None:
    with db.cursor() as cur:
        for t in ("p1_memory", "p1_memory_tombstones", "p1_memory_log", "p1_vectors"):
            cur.execute(f"DELETE FROM {t} WHERE student_id=%s", (sid,))


def _m(name, desc, type_="about"):
    return {"type": type_, "name": name, "description": desc, "body": desc}


def test_every_vector_query_filters_on_the_model(hybrid):
    sid = _sid(60)
    _clean(sid)
    row, _ = memory_store.save(sid, _m("evenings", "Studies in the evenings."))
    vectors.embed_rows(sid)
    with db.cursor() as cur:  # a row of another model and size must not break the query
        cur.execute("INSERT INTO p1_vectors (owner_kind, owner_id, student_id, model, text_sha, template_v, embedding) "
                    "VALUES ('memory', %s, %s, 'other@3', 'x', 1, '[1,0,0]'::halfvec)", (row["id"], sid))
    q, mode = vectors.message_vector(sid, "when do I study in the evening")
    cos = vectors.cosines(sid, "memory", q)
    assert mode == "hybrid" and set(cos) == {row["id"]}


def test_a_row_without_a_vector_is_still_found_by_full_text(hybrid):
    sid = _sid(61)
    _clean(sid)
    row, _ = memory_store.save(sid, _m("metro", "Revises on the metro."))
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_vectors WHERE student_id=%s", (sid,))
    got, _ = memory_store.bodies(sid, "metro revision", None, qvec=[0.0] * 768)
    assert [g["id"] for g in got] == [row["id"]]


def test_a_timeout_falls_back_to_full_text_with_the_same_bodies(hybrid, monkeypatch):
    from prototype.api.llm import get_llm

    sid = _sid(62)
    _clean(sid)
    memory_store.save(sid, _m("metro", "Revises on the metro."))
    fts_bodies, _ = memory_store.bodies(sid, "metro revision plan", None)
    monkeypatch.setenv("EMBED_TIMEOUT_MS", "50")
    door = get_llm().door
    monkeypatch.setattr(door, "embed", lambda *a, **k: time.sleep(0.5))
    q, mode = vectors.message_vector(sid, "metro revision plan please")
    assert q is None and mode == "fts_timeout"
    got, _ = memory_store.bodies(sid, "metro revision plan", None, None)
    assert [g["id"] for g in got] == [g["id"] for g in fts_bodies]


def test_embedding_calls_do_not_count_toward_the_chat_cap(hybrid):
    from prototype.api.llm import get_llm

    store = get_llm().door.store
    before = store.real_calls_today()
    store.log_call({"created_at": __import__("prototype.api.modeldoor.store", fromlist=["now_iso"]).now_iso(),
                    "call_type": "embed_rows", "model": "m", "system": "", "user": "sha256:x", "text": "", "ok": 1,
                    "latency_ms": 1, "cached": 0, "fake": 0, "attempts": 1})
    assert store.real_calls_today() == before and store.embed_calls_today() >= 1


def test_forget_leaves_no_vector_and_no_cache_entry(hybrid):
    from prototype.api import forget

    sid = _sid(63)
    _clean(sid)
    row, _ = memory_store.save(sid, _m("metro", "Revises on the metro."))
    vectors.embed_rows(sid)
    vectors.message_vector(sid, "metro revision plan please")
    assert any(k[1] == sid for k in vectors._cache)
    forget.forget(sid, row["id"])
    with db.cursor() as cur:  # the memory's vectors go; a session note's vector is not this memory
        cur.execute("SELECT count(*) AS n FROM p1_vectors WHERE student_id=%s AND owner_kind='memory'", (sid,))
        assert cur.fetchone()["n"] == 0
    assert not any(k[1] == sid for k in vectors._cache)


def test_a_dated_near_duplicate_goes_to_proposed(hybrid):
    sid = _sid(64)
    _clean(sid)
    a, _ = memory_store.save(sid, _m("internship-test", "Internship coding round on day 41.", "goals"))
    vectors.embed_rows(sid)
    b, _ = memory_store.save(sid, _m("internship-round", "Internship coding round on day 52.", "goals"))
    assert b["action"] == "proposed" and b["would_supersede"] == a["id"]


def test_a_backfill_resumes_after_a_crash(hybrid, monkeypatch):
    from prototype.api.llm import get_llm

    sid = _sid(65)
    _clean(sid)
    for i in range(5):
        memory_store.save(sid, _m(f"fact-{i}", f"Fact {i} about subjectx{i}."))
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_vectors WHERE student_id=%s", (sid,))
    monkeypatch.setattr(vectors, "BATCH", 2)
    door = get_llm().door
    real = door.embed
    calls = {"n": 0}

    def flaky(texts, *a, **k):
        calls["n"] += 1
        return None if calls["n"] == 2 else real(texts, *a, **k)

    monkeypatch.setattr(door, "embed", flaky)
    with pytest.raises(RuntimeError):
        vectors.embed_rows(sid)
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM p1_vectors WHERE student_id=%s", (sid,))
        assert cur.fetchone()["n"] == 2
    vectors.embed_rows(sid)
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM p1_vectors WHERE student_id=%s", (sid,))
        assert cur.fetchone()["n"] == 5
