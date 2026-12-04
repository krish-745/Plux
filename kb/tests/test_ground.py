"""ground() (R-235, R-260, R-262; docs/prd_v2/04d section 2): graph first, the frontier fuse, logged fallbacks, and
word-only search when the embedding fails. Runs on the whole seed in kb_test, with fake vectors."""
import json
import logging
import socket
import time
from pathlib import Path

import pytest

psycopg = pytest.importorskip("psycopg")
from kb import db, ground as g, retrieve, vectors  # noqa: E402
from test_retrieve import _graphs, fake_embed  # noqa: E402,F401  (the seed fixture)

OFF = [json.loads(x) for x in
       (Path(g.__file__).parent / "eval" / "offgraph.jsonl").read_text(encoding="utf-8").splitlines()]
QUERY = "how does a clocked SR latch behave when the enable is low"


@pytest.fixture
def no_model(monkeypatch):
    monkeypatch.delenv("EMBEDDING_MODEL", raising=False)


@pytest.fixture
def fake_model(monkeypatch, test_dsn):
    monkeypatch.setenv("EMBEDDING_MODEL", "fake")
    monkeypatch.setenv("EMBEDDING_DIMENSIONS", "64")
    monkeypatch.setattr(vectors, "_query_embed", fake_embed)
    with psycopg.connect(test_dsn) as c:
        vectors.ensure(c, embed=fake_embed)


def test_find_nodes_lists_returns_word_and_vector_ids(fake_model):
    r = retrieve.find_nodes("cs", QUERY, 5, lists=True)
    assert r["words"] and r["vec"]
    assert r["hits"] == retrieve.find_nodes("cs", QUERY, 5)


def test_ground_resolves_skills_and_cites_passages(fake_model):
    r = g.ground("cs", QUERY)
    assert r.fallback is None and r.nodes and 0 < len(r.skills) <= 10
    assert r.passages and all(p["sources"] for p in r.passages)
    assert set(r.ms) == {"embed", "nodes", "passages"}


def test_resolved_skills_without_material_say_no_scope_and_do_not_widen(fake_model, monkeypatch):
    """T226: skills resolve, none has linked material -> fallback no_scope, the skill ids kept, no passages, no silent
    search of the whole graph; widen=True searches it and marks every row out of scope."""
    monkeypatch.setattr(retrieve, "_scope", lambda cur, graphs, skills: [])
    r = g.ground("cs", QUERY, record_event=False)
    assert r.fallback == "no_scope" and r.skills and r.passages == []
    w = g.ground("cs", QUERY, record_event=False, widen=True)
    assert w.fallback == "no_scope" and w.skills == r.skills
    assert w.passages and not any(p["in_scope"] for p in w.passages)


def test_no_scope_is_written_to_the_trace(fake_model, monkeypatch):
    monkeypatch.setattr(retrieve, "_scope", lambda cur, graphs, skills: [])
    g.ground("cs", QUERY)
    with db.cursor() as cur:
        cur.execute("SELECT reason FROM retrieval_events ORDER BY id DESC LIMIT 1")
        assert cur.fetchone()["reason"] == "no_scope"


def test_material_in_scope_is_not_no_scope(fake_model):
    r = g.ground("cs", QUERY, record_event=False)
    assert r.fallback is None and r.passages and all(p["in_scope"] for p in r.passages)


def test_ground_reuses_the_turn_vector_or_words_only_decision(fake_model, monkeypatch):
    calls = []
    qv = (vectors.model_key(), vectors.to_halfvec(fake_embed([QUERY])[0]))

    def embed(texts):
        calls.extend(texts)
        return fake_embed(texts)

    monkeypatch.setattr(vectors, "_query_embed", embed)

    reused = g.ground("cs", QUERY, qv=qv)
    words_only = g.ground("cs", QUERY, qv=False)
    assert calls == []
    assert reused.fallback is None and reused.query_vector == qv
    assert words_only.fallback == "no_vector" and words_only.query_vector is False
    assert "query_vector" not in reused.model_dump() and "_qv" not in reused.model_dump()

    embedded = g.ground("cs", QUERY)
    assert calls == [QUERY]
    assert embedded.query_vector == qv
    assert embedded.nodes == reused.nodes and embedded.passages == reused.passages


def test_without_a_frontier_the_nodes_are_find_nodes(fake_model):
    assert [n["id"] for n in g.ground("cs", QUERY).nodes] == [n["id"] for n in retrieve.find_nodes("cs", QUERY, 50)]


def test_a_frontier_skill_rises_but_does_not_beat_a_double_match(fake_model):
    plain = [n["id"] for n in g.ground("cs", QUERY).nodes if n["level"] == 3]
    low = plain[-1]
    r = g.ground("cs", QUERY, frontier=[low])
    ids = [n["id"] for n in r.nodes]
    assert ids.index(low) < [n["id"] for n in g.ground("cs", QUERY).nodes].index(low)
    lists = retrieve.find_nodes("cs", QUERY, 50, lists=True)
    both = lists["words"][0]
    if both == lists["vec"][0]:
        assert ids[0] == both


def test_frontier_neighbourhood_stays_in_the_visible_graphs(no_model):
    skill = retrieve.find_nodes("cs", QUERY, 1)[0]["id"]
    near = g.neighbourhood(["cs"], [skill])
    assert near[0] == skill and len(near) == len(set(near)) > 1
    assert g.neighbourhood(["founder"], [skill]) == []


@pytest.mark.parametrize("row", OFF, ids=[r["id"] for r in OFF])
def test_off_graph_questions_log_the_specified_fallback(no_model, caplog, row):
    with caplog.at_level(logging.INFO, "kb.ground"):
        r = g.ground(row["graph"], row["query"], frontier=[])
    # Six questions have incidental word matches; the specified rule accepts those, so the off-graph bar is unmet.
    expected = "no_vector" if row["id"] in {"o01", "o02", "o06", "o07", "o08", "o09"} else "no_node"
    assert r.fallback == expected
    assert bool(r.skills) == (expected == "no_vector")
    logged = [m.getMessage() for m in caplog.records if "retrieval_fallback" in m.getMessage()]
    assert len(logged) == 1 and row["query"] not in logged[0]
    event = json.loads(logged[0].split(" ", 1)[1])
    assert set(event) == {"query_sha", "graphs", "reason"} and event["reason"] == r.fallback


def test_vector_only_hit_below_top_ten_is_low_rank(monkeypatch, caplog):
    monkeypatch.setattr(retrieve, "question_vector", lambda text: ("fake", "vector"))
    monkeypatch.setattr(retrieve, "find_nodes", lambda *args, **kwargs: {
        "words": [], "vec": [str(i) for i in range(11)], "hits": [{"id": "10"}]})
    monkeypatch.setattr(retrieve, "passages", lambda *args, **kwargs: [])
    with caplog.at_level(logging.INFO, "kb.ground"):
        result = g.ground("cs", "a private query")
    assert result.fallback == "low_rank" and result.skills == []
    assert "a private query" not in caplog.text


def test_on_graph_word_only_is_marked_no_vector(no_model):
    r = g.ground("cs", QUERY)
    assert r.fallback == "no_vector" and r.skills and r.passages


def test_a_failed_embedding_is_tried_once_and_word_search_answers(fake_model, monkeypatch):
    calls = []

    def boom(model, text):
        calls.append(text)
        raise TimeoutError

    monkeypatch.setattr(vectors, "_query_embed", None)
    monkeypatch.setattr(vectors, "_query_vector", boom)
    monkeypatch.setenv("EMBED_TIMEOUT_MS", "250")
    r = g.ground("cs", QUERY)
    assert r.ms["embed"] < 500
    assert r.fallback == "no_vector" and r.passages and len(calls) == 1


def test_provider_error_does_not_log_question(monkeypatch, caplog):
    monkeypatch.setenv("EMBEDDING_MODEL", "fake")
    monkeypatch.setattr(vectors, "_query_embed", None)

    def fail(model, text):
        raise ValueError(text)

    monkeypatch.setattr(vectors, "_query_vector", fail)
    assert vectors.query_vector("private question") is None
    assert "private question" not in caplog.text


def test_a_silent_provider_times_out(monkeypatch):
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen()  # accepts the connection, never answers
    monkeypatch.setenv("EMBEDDING_MODEL", "openai/text-embedding-3-small")
    monkeypatch.setenv("LLM_API_BASE", f"http://127.0.0.1:{server.getsockname()[1]}/v1")
    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.setenv("EMBED_TIMEOUT_MS", "250")
    monkeypatch.setattr(vectors, "_query_embed", None)
    vectors.query_vector("warm the litellm import")
    start = time.monotonic()
    assert vectors.query_vector("a question nobody asked before") is None
    assert time.monotonic() - start < 0.75
    server.close()


def test_search_stays_word_only_while_vectors_embed_in_the_background(fake_model, test_dsn, monkeypatch):
    import threading
    gate = threading.Event()
    with psycopg.connect(test_dsn) as c:
        c.execute("DELETE FROM kg_vectors WHERE model = 'fake@64' AND item_id IN "
                  "(SELECT item_id FROM kg_vectors WHERE model = 'fake@64' ORDER BY item_id LIMIT 100)")

    def slow(texts):
        gate.wait(30)
        return fake_embed(texts)

    t = vectors.ensure_background(lambda: psycopg.connect(test_dsn), embed=slow)
    assert retrieve.question_vector(QUERY) is None
    gate.set()
    t.join(60)
    assert retrieve.question_vector(QUERY) is not None
    with psycopg.connect(test_dsn) as c:
        assert vectors.missing(c, "fake@64") == []


# ---- F3 embedding budget and retrieval_events (04h section 5) ----


@pytest.mark.parametrize(("setting", "budget_ms"), [(None, 2500), ("250", 250)])
def test_ground_answers_inside_the_budget_when_the_embedder_hangs(fake_model, monkeypatch, setting, budget_ms):
    """Return word results without waiting for an embedder stuck past the configured deadline."""
    import threading
    release = threading.Event()
    finished = threading.Event()

    def slow_embedding(model, text):
        release.wait(10)
        finished.set()

    if setting is None:
        monkeypatch.delenv("EMBED_TIMEOUT_MS", raising=False)
    else:
        monkeypatch.setenv("EMBED_TIMEOUT_MS", setting)
    monkeypatch.setattr(vectors, "_query_embed", None)
    monkeypatch.setattr(vectors, "_query_vector", slow_embedding)
    with db.cursor() as cur:
        cur.execute("SELECT count(DISTINCT tablename) AS n FROM pg_stats "
                    "WHERE schemaname = 'public' AND tablename IN ('kg_notes', 'kg_resources')")
        assert cur.fetchone()["n"] == 2
    try:
        r = g.ground("cs", QUERY)
        assert not finished.is_set()
    finally:
        release.set()
    assert budget_ms - 25 <= r.ms["embed"] <= budget_ms + 250
    assert r.fallback == "no_vector" and r.nodes and r.passages


EVENT_COLUMNS = {"id", "turn_id", "query_sha", "graphs", "reason", "ms", "at"}


def _events():
    with db.cursor() as cur:
        cur.execute("SELECT * FROM retrieval_events ORDER BY id")
        return cur.fetchall()


def test_a_fallback_is_stored_as_a_hash_and_never_the_text(no_model):
    with db.cursor() as cur:
        cur.execute("DELETE FROM retrieval_events")
    secret = "my private worry about exam failure xyzzy"
    r = g.ground("cs", secret, turn_id=7)
    rows = _events()
    assert len(rows) == 1 and set(rows[0]) == EVENT_COLUMNS
    row = rows[0]
    assert row["reason"] == r.fallback and row["turn_id"] == 7 and row["graphs"] == ["cs"]
    assert row["query_sha"] == __import__("hashlib").sha256(secret.encode("utf-8")).hexdigest()
    assert set(row["ms"]) == {"embed", "nodes", "passages"}
    assert "xyzzy" not in json.dumps({k: str(v) for k, v in row.items()})


def test_a_clean_grounding_stores_no_event(fake_model):
    with db.cursor() as cur:
        cur.execute("DELETE FROM retrieval_events")
    assert g.ground("cs", QUERY).fallback is None
    assert _events() == []


def test_a_failing_event_write_never_breaks_the_turn(no_model, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("db down")
    monkeypatch.setattr(g, "_store_event", broken)
    assert g.ground("cs", QUERY).fallback == "no_vector"


def test_ground_reads_the_database_only_on_the_callers_thread(fake_model, monkeypatch):
    """The prototype keeps one connection per thread: a thread per turn would open (and strand) one each time."""
    import threading
    seen = set()
    real = db.cursor

    def spy():
        seen.add(threading.get_ident())
        return real()

    monkeypatch.setattr(db, "cursor", spy)
    g.ground("cs", QUERY)
    assert seen == {threading.get_ident()}


def test_a_failed_event_write_leaves_a_transaction_usable(no_model, test_dsn):
    """On a connection that is not autocommit, a failed INSERT must not abort what the caller does next."""
    conn = psycopg.connect(test_dsn)  # autocommit off
    try:
        conn.execute("DROP TABLE IF EXISTS retrieval_events")
        conn.commit()
        db.use(conn)
        r = g.ground("cs", QUERY)  # falls back, tries to store the event, the table is gone
        assert r.fallback == "no_vector"
        with db.cursor() as cur:
            cur.execute("SELECT 1 AS one")
            assert cur.fetchone()["one"] == 1
    finally:
        conn.rollback()
        conn.execute("CREATE TABLE IF NOT EXISTS retrieval_events (id bigserial PRIMARY KEY, turn_id bigint, "
                     "query_sha text, graphs text[], reason text, ms jsonb, at timestamptz DEFAULT now())")
        conn.commit()
        conn.close()

