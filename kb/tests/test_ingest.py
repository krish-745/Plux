"""Live uploads (kb.ingest; docs/architecture/live-ingest.md section 10). The model and the embedder are faked; the graph
is the whole seed plus its vectors in kb_test (tests/conftest.py; the database tests skip when the server is down).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

from kb.ingest import locate, model, tag, write
from kb.ingest.tags import check

SEED = Path(__file__).resolve().parents[2] / "seed_data"
MODEL = "text-embedding-3-large@768"
HASHING = """<!-- page 1 -->
# Hash Tables
A hash table stores key-value pairs in an array. A hash function maps each key to an index, giving expected O(1)
insert, delete and lookup when the load factor is kept bounded. Two keys can hash to the same slot. With separate
chaining each slot holds a linked list of the entries that hashed there; the expected chain length equals the load
factor alpha = n/m, so a lookup costs O(1 + alpha) on average.
<!-- page 2 -->
# Open addressing
All entries live in the array itself. On a collision we probe: linear probing tries i+1, i+2 and so on; quadratic
probing and double hashing reduce primary clustering. Deletion needs tombstones so that later searches do not stop
early at a slot that was emptied.
"""


WORDS = ("key value table slot probe chain load factor array index bucket hash insert delete lookup collision resize "
         "tombstone cluster linear quadratic double expected cost entry search amortised").split()


def fresh(seed: int) -> str:
    """Two pages of shuffled words, different for every seed, so the duplicate check never links one test's upload to
    another's (the embedder and the model are fakes, so the words only need to differ)."""
    import random
    r = random.Random(seed)
    return "".join(f"<!-- page {n} -->\n# Section {n}\n" + " ".join(r.choice(WORDS) for _ in range(90)) + "\n"
                   for n in (1, 2))


# ---------- no database ----------

def test_split_oversized_cuts_groups_over_600_words_and_keeps_tags():
    g = [{"pids": ["n1", "n2", "n3"], "title": "T", "covers": [{"skill": "s", "w": 0.8}], "junk": False}]
    out = tag.split_oversized(g, {"n1": 300, "n2": 250, "n3": 200})
    assert [x["pids"] for x in out] == [["n1", "n2"], ["n3"]]
    assert [x["title"] for x in out] == ["T", "T (part 2)"]
    assert all(x["covers"] == g[0]["covers"] for x in out)
    assert tag.split_oversized([{"pids": ["n1"], "title": "x"}], {"n1": 900})[0]["pids"] == ["n1"]  # one piece stays


def test_check_refuses_a_skill_that_was_not_on_the_short_list():
    batch = "=== chunk sha=abc pid=n1 words=10 pages=[1] | t\ntext"
    line = json.dumps({"sha": "abc", "pids": ["n1"], "title": "t", "covers": [{"skill": "not_listed", "w": 1}]})
    assert any("unknown skill" in e for e in check(batch, line, {"listed"}))
    assert check(batch, line.replace("not_listed", "listed"), {"listed"}) == []


def test_a_batch_wrong_twice_is_dropped_not_saved(monkeypatch):
    calls = []

    def fake(messages, max_tokens=16000):
        calls.append(1)
        return {"text": json.dumps({"sha": "abc", "pids": ["n1"], "title": "t", "covers": [{"skill": "made_up", "w": 1}]}),
                "secs": 0, "in": 0, "out": 0}
    monkeypatch.setattr(model, "complete", fake)
    pieces = [{"pid": "n1", "words": 10, "pages": [1], "title": "t", "text": "text"}]
    groups, stats = tag.tag(None, "abc", pieces, "listed | Listed", {"listed"})
    assert groups == [] and len(calls) == 2 and stats["dropped_batches"] == 1


def test_low_weights_are_dropped_and_junk_has_no_skills(monkeypatch):
    lines = [{"sha": "abc", "pids": ["n1"], "title": "a", "covers": [{"skill": "x", "w": 0.7}, {"skill": "y", "w": 0.1}]},
             {"sha": "abc", "pids": ["n2"], "title": "b", "covers": [], "junk": True}]
    monkeypatch.setattr(model, "complete", lambda m, max_tokens=16000: {"text": "\n".join(map(json.dumps, lines))})
    pieces = [{"pid": f"n{i}", "words": 10, "pages": [i], "title": "t", "text": "text"} for i in (1, 2)]
    groups, _ = tag.tag(None, "abc", pieces, "", {"x", "y"})
    assert groups[0]["covers"] == [{"skill": "x", "w": 0.7}] and groups[1]["covers"] == []


def test_vote_picks_the_course_most_pieces_point_at():
    index = {"courses": {"a1": {"A"}, "a2": {"A"}, "b1": {"B"}}}
    near = [(["a1", "b1", "a2"], [0.9, 0.8, 0.7]), (["b1", "a2"], [0.9, 0.8])]
    assert [c for c, _ in locate.vote(index, near)] == ["A", "B"]  # A: 1 + 1/3 + 1/2, B: 1/2 + 1


def test_home_graph_rules():
    g = {"c1": "common", "c2": "common", "cs1": "cs", "me1": "me", "f1": "founder"}
    cov = lambda *s: [{"skill": k, "w": w} for k, w in s]  # noqa: E731
    assert write.home_graph(cov(("c1", 0.5), ("c2", 0.3)), g)[0] == "common"
    home, ok, dropped = write.home_graph(cov(("c1", 0.6), ("cs1", 0.3)), g)
    assert (home, len(ok), dropped) == ("cs", 2, 0)  # cs notes may link to common
    home, ok, dropped = write.home_graph(cov(("me1", 0.3), ("cs1", 0.6)), g)
    assert (home, [c["skill"] for c in ok], dropped) == ("cs", ["cs1"], 1)
    home, ok, dropped = write.home_graph(cov(("f1", 0.5), ("c1", 0.4)), g)
    assert (home, [c["skill"] for c in ok], dropped) == ("founder", ["f1"], 1)  # founder never links to common


def test_off_topic_cut():
    assert locate.off_topic([(["s"], [0.40]), (["s"], [0.44])])
    assert not locate.off_topic([(["s"], [0.40]), (["s"], [0.46])])


# ---------- database: the whole path on the seed ----------

@pytest.fixture(scope="module")
def conn(test_dsn):
    psycopg = pytest.importorskip("psycopg")
    from kb import vectors
    from kb.db import migrate
    sys.path.insert(0, str(SEED.parent / "kg"))
    from load_pg import load_seed
    c = psycopg.connect(test_dsn)
    c.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    migrate(c)
    load_seed(c, SEED / "kg")
    vectors.load(c, MODEL)
    yield c
    c.close()


@pytest.fixture
def fakes(conn, monkeypatch):
    """Embeddings: a piece gets the vector of the skill named in fakes['near'] (or a far-away one); the model answers with
    fakes['answer'] (a list of group dicts, pids filled from the batch)."""
    from kb import vectors
    from kb.ingest import worker
    state = {"near": "separate_chaining", "answer": None, "calls": 0}
    monkeypatch.setenv("EMBEDDING_MODEL", "openai/text-embedding-3-large")
    monkeypatch.setenv("EMBEDDING_DIMENSIONS", "768")

    def vec(skill):
        row = conn.execute("SELECT embedding::text FROM kg_vectors WHERE model = %s AND item_id = %s", (MODEL, skill)).fetchone()
        return np.fromstring(row[0].strip("[]"), sep=",").tolist()

    def embed_pieces(c, pieces):
        if state["near"] is None:
            v = np.zeros(768, dtype=np.float32)
            v[0] = 1  # one axis: far from every skill
            return np.stack([v] * len(pieces))
        m = np.array([vec(state["near"])] * len(pieces), dtype=np.float32)
        return m / np.linalg.norm(m, axis=1, keepdims=True)

    def fake_embed(texts):
        return [vec(state["near"] or "separate_chaining")] * len(texts)
    fake_embed.tokens = 0

    def complete(messages, max_tokens=16000):
        state["calls"] += 1
        pids = [p for p in __import__("re").findall(r"pid=(\w+)", messages[1]["content"])]
        sha = __import__("re").search(r"sha=(\w+)", messages[1]["content"])[1]
        lines = [{"sha": sha, "pids": [p], "title": f"part {p}", "junk": False, "missing": None, **state["answer"][0]}
                 for p in pids]
        return {"text": "\n".join(map(json.dumps, lines)), "secs": 0, "in": 0, "out": 0}

    monkeypatch.setattr(worker, "embed_pieces", embed_pieces)
    monkeypatch.setattr(vectors, "litellm_embed", lambda *a, **k: fake_embed)
    monkeypatch.setattr(model, "complete", complete)
    conn.execute("DELETE FROM kg_llm_cache")
    conn.commit()
    return state


def _upload(conn, name, body):
    from kb.ingest import worker
    uid = worker.submit(conn, name, body.encode())
    return uid, worker.process(conn, uid)


def test_an_upload_becomes_searchable_notes_linked_to_skills(conn, fakes):
    fakes["answer"] = [{"covers": [{"skill": "separate_chaining", "w": 0.8}]}]
    uid, r = _upload(conn, "hashing.md", HASHING)
    assert r["status"] == "done", r
    notes = conn.execute("""SELECT k.id, k.graph, n.pages FROM kg_nodes k JOIN kg_notes n ON n.id = k.id
                            WHERE k.origin = 'upload'""").fetchall()
    assert len(notes) == 2 and {g for _, g, _ in notes} == {conn.execute(
        "SELECT graph FROM kg_nodes WHERE id = 'separate_chaining'").fetchone()[0]}
    assert all(e == ("separate_chaining", "covers") for e in conn.execute(
        "SELECT dst, type FROM kg_edges WHERE src = ANY(%s)", ([n[0] for n in notes],)).fetchall())
    assert conn.execute("SELECT count(*) FROM kg_vectors WHERE item_id = ANY(%s)", ([n[0] for n in notes],)).fetchone()[0] == 2
    assert conn.execute("SELECT count(*) FROM kg_search_rows WHERE item_id = ANY(%s)", ([n[0] for n in notes],)).fetchone()[0] == 2
    assert conn.execute("SELECT bucket FROM documents d JOIN kg_uploads u ON u.document_id = d.id WHERE u.id = %s",
                        (uid,)).fetchone()[0] == "admin_upload"
    assert "Collision resolution" in r["message"] or "chaining" in r["message"].lower()
    from kb.db import migrate
    migrate(conn)  # every start re-runs every migration: must not trip over uploaded rows


def test_the_same_file_again_is_rejected_without_a_model_call(conn, fakes):
    fakes["answer"] = [{"covers": [{"skill": "separate_chaining", "w": 0.8}]}]
    _upload(conn, "hashing.md", HASHING)
    before = fakes["calls"]
    _, r = _upload(conn, "hashing (copy).md", HASHING)
    assert r["status"] == "rejected" and "already" in r["message"] and fakes["calls"] == before


def test_off_topic_is_rejected_before_the_model(conn, fakes):
    fakes["near"], fakes["answer"] = None, [{"covers": []}]
    _, r = _upload(conn, "biryani.md", "<!-- page 1 -->\n# Biryani\nLayer the rice over the chicken and seal the pot.")
    assert r["status"] == "rejected" and "doesn't match any subject" in r["message"] and fakes["calls"] == 0


def test_nothing_matches_reports_the_missing_topics(conn, fakes):
    fakes["answer"] = [{"covers": [], "missing": "tomato growing"}]
    uid, r = _upload(conn, "tomatoes.md", fresh(1))
    assert r["status"] == "rejected" and "tomato growing" in r["message"]
    assert conn.execute("SELECT topic FROM kg_upload_missing WHERE upload_id = %s", (uid,)).fetchone()[0] == "tomato growing"


def test_save_is_all_or_nothing(conn):
    bad = {"title": "x", "text": "some text", "pages": [1], "graph": "founder", "parts": [],
           "covers": [{"skill": "separate_chaining", "w": 0.5}]}  # a founder note may not link to a cs skill (010)
    good = {**bad, "text": "other text", "graph": conn.execute(
        "SELECT graph FROM kg_nodes WHERE id = 'separate_chaining'").fetchone()[0]}
    n = conn.execute("SELECT count(*) FROM kg_nodes").fetchone()[0]
    with pytest.raises(Exception):
        write.save(conn, "f.md", "f" * 64, 1, None, [good, bad])
    conn.rollback()
    assert conn.execute("SELECT count(*) FROM kg_nodes").fetchone()[0] == n
    assert not conn.execute("SELECT 1 FROM documents WHERE sha256 = %s", ("f" * 64,)).fetchone()


def test_undo_leaves_nothing_behind(conn, fakes):
    from kb.ingest import worker
    fakes["answer"] = [{"covers": [{"skill": "separate_chaining", "w": 0.8}]}]
    uid, r = _upload(conn, "hashing-2.md", fresh(2))
    doc = conn.execute("SELECT document_id FROM kg_uploads WHERE id = %s", (uid,)).fetchone()[0]
    ids = [x[0] for x in conn.execute("SELECT id FROM kg_notes WHERE document_id = %s", (doc,))]
    assert ids and worker.delete(conn, uid) == len(ids)
    for table, col in (("kg_nodes", "id"), ("kg_edges", "src"), ("kg_note_parts", "note_id"), ("kg_vectors", "item_id")):
        assert conn.execute(f"SELECT count(*) FROM {table} WHERE {col} = ANY(%s)", (ids,)).fetchone()[0] == 0
    assert not conn.execute("SELECT 1 FROM documents WHERE id = %s", (doc,)).fetchone()
    assert not conn.execute("SELECT 1 FROM kg_uploads WHERE id = %s", (uid,)).fetchone()


def test_provider_down_is_retried_never_rejected(conn, fakes, monkeypatch):
    class ServiceUnavailableError(Exception):
        pass

    def down(messages, max_tokens=16000):
        raise ServiceUnavailableError("503")
    monkeypatch.setattr(model, "complete", down)
    _, r = _upload(conn, "graphs.md", fresh(3))
    assert r["status"] == "failed_retrying" and "try again" in r["message"]


def test_seed_export_leaves_uploads_out_and_reset_removes_them(conn, fakes, tmp_path):
    from load_pg import export_seed, load_seed
    fakes["answer"] = [{"covers": [{"skill": "separate_chaining", "w": 0.8}]}]
    _upload(conn, "hashing-3.md", fresh(4))
    up = [r[0] for r in conn.execute("SELECT id FROM kg_nodes WHERE origin = 'upload'")]
    assert up
    export_seed(conn, tmp_path)
    exported = "".join(p.read_text(encoding="utf-8") for p in tmp_path.rglob("*.json"))
    assert not any(i in exported for i in up)
    load_seed(conn, SEED / "kg", reset=True)
    assert conn.execute("SELECT count(*) FROM kg_nodes WHERE origin = 'upload'").fetchone()[0] == 0
    assert conn.execute("SELECT count(*) FROM kg_uploads").fetchone()[0] == 0
    assert conn.execute("SELECT count(*) FROM documents WHERE bucket = 'admin_upload'").fetchone()[0] == 0
