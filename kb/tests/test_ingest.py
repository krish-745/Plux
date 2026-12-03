"""Live uploads, phase A regressions and phase B with a database (docs/architecture/live-ingest-test-plan.md).

The whole seed plus its vectors is loaded once into the test database (tests/conftest.py; KB_TEST_DB names it). Every
test starts with no uploads and an empty model cache. The provider is faked at its boundary (litellm.completion and
litellm.embedding): a piece "about" a skill names that skill's id in its text, and the fake embedder returns that
skill's own vector; the fake tagger tags each piece alone with the skill it names. After every upload the invariants of
section B9 are checked.
"""
import io
import json
import re
import sys
import threading
import types
from pathlib import Path

import numpy as np
import pytest

psycopg = pytest.importorskip("psycopg")
from kb import db, retrieve, sources, vectors  # noqa: E402
from kb.ingest import locate, model, read, worker, write  # noqa: E402

SEED = Path(__file__).resolve().parents[2] / "seed_data"
MODEL_KEY = "text-embedding-3-large@768"
CS, COMMON, FOUNDER, DESIGN, ME = "separate_chaining", "merge_sort", "fnd_the_mom_test", "des_type_scale", \
    "abrasive_jet_awj_machining"
FAR = "far_away_from_every_skill"
PROTECTED_SAMPLE = 200


# ---------- the database: seed + vectors once; clean upload state per test ----------

SEED_KG = None  # a copy of seed_data/kg taken once per run: another session may be rewriting the real one


@pytest.fixture(scope="module")
def conn(test_dsn, tmp_path_factory):
    import shutil

    from kb.db import migrate
    global SEED_KG
    sys.path.insert(0, str(SEED.parent / "kg"))
    from load_pg import load_seed
    SEED_KG = tmp_path_factory.mktemp("seed") / "kg"
    shutil.copytree(SEED / "kg", SEED_KG)
    c = psycopg.connect(test_dsn)
    c.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    migrate(c)
    load_seed(c, SEED_KG)
    vectors.load(c, MODEL_KEY)
    # B9 precondition: no stale seed row, so step 10 embeds only the new notes
    stale = vectors.missing(c, MODEL_KEY)
    if stale:
        vectors.embed_missing(c, MODEL_KEY, lambda texts: [_unit(768, hash(t) % 768) for t in texts])
    yield c
    c.close()


def _unit(n, i):
    v = [0.0] * n
    v[i] = 1.0
    return v


VEC = {}


def skill_vec(c, skill):
    if skill not in VEC:
        row = c.execute("SELECT embedding::text FROM kg_vectors WHERE model = %s AND item_id = %s", (MODEL_KEY, skill)).fetchone()
        VEC[skill] = [float(x) for x in row[0].strip("[]").split(",")]
    return VEC[skill]


@pytest.fixture(autouse=True)
def clean(request):
    if "conn" not in request.fixturenames:
        yield
        return
    c = request.getfixturevalue("conn")

    def wipe():
        c.rollback()
        c.execute("DELETE FROM kg_nodes WHERE origin = 'upload'")
        c.execute("DELETE FROM kg_uploads")
        c.execute("DELETE FROM kg_llm_cache")
        c.execute("""DELETE FROM documents d WHERE bucket = 'admin_upload'
                     AND NOT EXISTS (SELECT 1 FROM kg_question_sources WHERE document_id = d.id)""")
        c.commit()
    wipe()
    yield
    wipe()


# ---------- the fake provider ----------

class HTTPError(Exception):
    def __init__(self, status):
        super().__init__(f"HTTP {status}")
        self.status_code = status
        self.response = types.SimpleNamespace(headers={})


@pytest.fixture
def fake(conn, monkeypatch):
    import litellm
    known = {CS, COMMON, FOUNDER, DESIGN, ME}
    st = {"chat": [], "embed": [], "ocr": [], "chat_error": None, "embed_error": None, "ocr_error": None,
          "default": CS, "tag": None, "embed_override": None}

    def named(t):
        if FAR in t:
            return FAR
        return next((s for s in sorted(known) if s in t), st["default"])

    def embedding(**kw):
        st["embed"].append(kw)
        if st["embed_error"]:
            raise st["embed_error"]
        if st["embed_override"]:
            return types.SimpleNamespace(data=[{"embedding": v} for v in st["embed_override"](kw["input"])], usage=None)
        out = [_unit(768, 3) if named(t) == FAR else skill_vec(conn, named(t)) for t in kw["input"]]
        return types.SimpleNamespace(data=[{"embedding": v} for v in out], usage=None)

    def completion(**kw):
        content = kw["messages"][-1]["content"]
        if isinstance(content, list):  # a page image
            st["ocr"].append(kw)
            err = st["ocr_error"]
            if err and err(kw):
                raise HTTPError(503)
            return _chat(f"# Page\n{CS} page text {len(st['ocr'])}")
        st["chat"].append(kw)
        if st["chat_error"]:
            raise st["chat_error"]
        user = kw["messages"][1]["content"]
        chunks = re.findall(r"=== chunk sha=(\w+) pid=(\w+) [^\n]*\n(.*?)(?=\n\n=== chunk|\Z)", user, re.S)
        if st["tag"]:
            return _chat(st["tag"](chunks, kw))
        return _chat("\n".join(json.dumps({"sha": s, "pids": [p], "title": f"Part {p}", "junk": False, "missing": None,
                                           "covers": [{"skill": named(t), "w": 0.8}] if named(t) != FAR else []})
                               for s, p, t in chunks))

    monkeypatch.setattr(litellm, "completion", completion)
    monkeypatch.setattr(litellm, "embedding", embedding)
    monkeypatch.setattr(model, "sleep", lambda s: None)
    monkeypatch.setenv("LLM_MODEL", "fake/model")
    monkeypatch.setenv("EMBEDDING_MODEL", "openai/text-embedding-3-large")
    monkeypatch.setenv("EMBEDDING_DIMENSIONS", "768")
    return st


def _chat(text):
    return types.SimpleNamespace(choices=[types.SimpleNamespace(message=types.SimpleNamespace(content=text))],
                                 usage=types.SimpleNamespace(prompt_tokens=10, completion_tokens=5))


def doc_md(*parts, seed=0):
    """A markdown file, one page per part; each page is about the skill id it names, with words unique to `seed` so
    two test files never look alike to the duplicate check."""
    import random
    r = random.Random(seed)
    vocab = "alpha beta gamma delta kappa sigma omega theta lambda zeta rho tau phi chi psi eta nu xi pi mu".split()
    return "".join(f"<!-- page {i} -->\n# {r.choice(vocab)} {r.choice(vocab)} {r.randint(0, 10**9):x} notes\n{p} "
                   + " ".join(r.choice(vocab) + str(r.randint(0, 99)) for _ in range(80)) + "\n"
                   for i, p in enumerate(parts, 1)).encode()


def upload(conn, body, name="notes.md"):
    uid = worker.submit(conn, name, body)
    return uid, worker.process(conn, uid)


# ---------- B9: invariants after every upload ----------

def snapshot(conn):
    return {
        "nodes": conn.execute("SELECT md5(string_agg(id || kind || coalesce(origin, '') || graph, ',' ORDER BY id)) "
                              "FROM (SELECT * FROM kg_nodes WHERE origin IS DISTINCT FROM 'upload' ORDER BY id LIMIT %s) x",
                              (PROTECTED_SAMPLE * 10,)).fetchone()[0],
        "edges": conn.execute("SELECT count(*), md5(string_agg(src || dst || type || coalesce(w::text, ''), ',' ORDER BY id)) "
                              "FROM kg_edges WHERE src NOT IN (SELECT id FROM kg_nodes WHERE origin = 'upload')").fetchone(),
        "notes": conn.execute("SELECT md5(string_agg(id || md5(coalesce(note_text, '')), ',' ORDER BY id)) FROM kg_notes "
                              "WHERE id NOT IN (SELECT id FROM kg_nodes WHERE origin = 'upload')").fetchone()[0],
        "vectors": conn.execute("SELECT count(*), md5(string_agg(item_id || text_sha, ',' ORDER BY item_id)) FROM kg_vectors "
                                "WHERE item_id NOT IN (SELECT id FROM kg_nodes WHERE origin = 'upload')").fetchone(),
    }


def check_invariants(conn, uid, before, planted=()):
    conn.rollback()
    row = conn.execute("SELECT status, message, report, document_id, next_attempt_at > now() FROM kg_uploads WHERE id = %s",
                       (uid,)).fetchone()
    assert row, "the upload row exists"
    status, message, report, doc, later = row
    assert status in ("done", "partial", "rejected", "failed", "failed_retrying", "queued") and message
    assert snapshot(conn) == before, "rows outside this upload changed"
    notes = [r[0] for r in conn.execute("SELECT id FROM kg_notes WHERE document_id = %s", (doc,))] if doc else []
    if status in ("done", "partial"):
        assert notes
        for nid in notes:
            origin, graph = conn.execute("SELECT origin, graph FROM kg_nodes WHERE id = %s", (nid,)).fetchone()
            assert origin == "upload"
            covers = conn.execute("""SELECT e.dst, k.kind, k.graph FROM kg_edges e JOIN kg_nodes k ON k.id = e.dst
                                     WHERE e.src = %s AND e.type = 'covers'""", (nid,)).fetchall()
            assert covers and all(kind == "skill" for _, kind, _ in covers)
            for _, _, g in covers:
                assert g == graph or (g == "common" and graph in ("cs", "me", "econ", "common"))
            pages, txt = conn.execute("SELECT pages, note_text FROM kg_notes WHERE id = %s", (nid,)).fetchone()
            assert pages and txt
            for (part,) in conn.execute("SELECT part_text FROM kg_note_parts WHERE note_id = %s", (nid,)):
                assert part in txt
            for p in planted:
                assert p not in txt
        bucket, title = conn.execute("SELECT bucket, title FROM documents WHERE id = %s", (doc,)).fetchone()
        assert bucket == "admin_upload" and title.startswith("upload ")
        if not (report.get("steps", {}).get("embed") or {}).get("failed"):
            for nid in notes:
                text_ = conn.execute("SELECT row_text FROM kg_search_rows WHERE item_id = %s", (nid,)).fetchone()[0]
                have = conn.execute("SELECT text_sha FROM kg_vectors WHERE model = %s AND item_id = %s",
                                    (MODEL_KEY, nid)).fetchone()
                assert have and have[0] == vectors.sha(text_[:vectors.MAX_CHARS])
        saved = report["steps"]["save"]
        assert saved["notes"] == len(notes)
        assert str(saved["notes"]) in message
    else:
        assert not notes
    if status == "failed_retrying":
        assert later
    for p in planted:
        assert p not in message
    return status, message, report


# ---------- the whole path ----------

def test_an_upload_becomes_searchable_notes(conn, fake):
    before = snapshot(conn)
    uid, r = upload(conn, doc_md(f"Hash chains {CS}", f"More on chaining {CS}", seed=1))
    status, message, report = check_invariants(conn, uid, before)
    assert status == "done" and "Collision resolution" in message
    assert report["steps"]["match"]["by"] == "vectors" and report["steps"]["tag"]["calls"] == 1
    notes = [r[0] for r in conn.execute("SELECT n.id FROM kg_notes n JOIN kg_uploads u ON u.document_id = n.document_id "
                                        "WHERE u.id = %s", (uid,))]
    assert conn.execute("SELECT count(*) FROM kg_search_rows WHERE item_id = ANY(%s)", (notes,)).fetchone()[0] == 2


def test_status_sequence(conn, fake, monkeypatch):
    seen = []
    real = worker._status
    monkeypatch.setattr(worker, "_status", lambda c, u, s, **k: (seen.append(s), real(c, u, s, **k)))
    upload(conn, doc_md(f"x {CS}", seed=2))
    assert seen == ["reading", "matching", "tagging", "saving", "embedding", "done"]


def test_the_same_file_again_is_rejected_without_calls(conn, fake):
    body = doc_md(f"x {CS}", seed=3)
    upload(conn, body)
    before, n = snapshot(conn), len(fake["chat"]) + len(fake["embed"])
    uid, r = upload(conn, body, "copy.md")
    check_invariants(conn, uid, before)
    assert r["status"] == "rejected" and "already" in r["message"] and len(fake["chat"]) + len(fake["embed"]) == n
    assert conn.execute("SELECT data FROM kg_uploads WHERE id = %s", (uid,)).fetchone()[0] is None


def test_off_topic_is_rejected_before_the_model(conn, fake):
    before = snapshot(conn)
    uid, r = upload(conn, doc_md(f"Biryani {FAR}", seed=4))
    check_invariants(conn, uid, before)
    assert r["status"] == "rejected" and "subject we teach" in r["message"] and fake["chat"] == []


def test_seed_text_pasted_is_already_in_the_graph(conn, fake):
    nid, t = conn.execute("SELECT id, note_text FROM kg_notes WHERE length(note_text) > 1500 ORDER BY id LIMIT 1").fetchone()
    before = snapshot(conn)
    uid, r = upload(conn, ("<!-- page 1 -->\n" + t).encode())
    check_invariants(conn, uid, before)
    assert r["status"] == "rejected" and r["message"] == worker.MESSAGES["already_have"] and fake["chat"] == []


def test_nothing_matches_reports_missing_topics(conn, fake):
    fake["tag"] = lambda chunks, kw: "\n".join(json.dumps({"sha": s, "pids": [p], "title": "T", "covers": [],
                                                           "missing": "tomato growing"}) for s, p, _ in chunks)
    before = snapshot(conn)
    uid, r = upload(conn, doc_md(f"x {CS}", f"y {CS}", seed=5))
    check_invariants(conn, uid, before)
    assert r["status"] == "rejected" and "tomato growing" in r["message"]
    assert conn.execute("SELECT topic, pages FROM kg_upload_missing WHERE upload_id = %s", (uid,)).fetchall() == \
        [("tomato growing", [1, 2])]


def test_graphs_founder_design_common(conn, fake):
    for skill, graph in ((FOUNDER, "founder"), (DESIGN, "design"), (COMMON, "common")):
        before = snapshot(conn)
        uid, r = upload(conn, doc_md(f"about {skill}", seed=hash(skill) % 1000))
        check_invariants(conn, uid, before)
        assert r["status"] == "done", r
        assert conn.execute("SELECT graph, graphs FROM kg_uploads WHERE id = %s", (uid,)).fetchone() == (graph, [graph])


def test_planted_personal_details_never_stored(conn, fake):
    planted = ["Fakename", "2201CS99", "fake.person@example.com"]
    body = (b"<!-- page 1 -->\n# Heaps\nName: Fakename Fakesurname\nRoll No: 2201CS99\nMail fake.person@example.com\n"
            + f"A binary heap keeps the smallest key at the root {CS}.\n".encode() + doc_md(f"y {CS}", seed=6)[16:])
    before = snapshot(conn)
    uid, r = upload(conn, body, "Fakename_2201CS99_notes.md")
    check_invariants(conn, uid, before, planted)
    doc = conn.execute("SELECT document_id FROM kg_uploads WHERE id = %s", (uid,)).fetchone()[0]
    assert "Fakename" not in conn.execute("SELECT title FROM documents WHERE id = %s", (doc,)).fetchone()[0]
    nid = conn.execute("SELECT id FROM kg_notes WHERE document_id = %s LIMIT 1", (doc,)).fetchone()[0]
    db.use(conn)
    try:
        assert "Fakename" not in json.dumps(sources.sources_of([nid]))
    finally:
        db.use(None)
    assert "smallest key at the root" in conn.execute("SELECT string_agg(note_text, ' ') FROM kg_notes WHERE document_id = %s",
                                                      (doc,)).fetchone()[0]


def test_retrieval_finds_new_notes_and_keeps_graphs_apart(conn, fake):
    uid, _ = upload(conn, doc_md(f"Collision chains in hashing {CS}", seed=7))
    nid = conn.execute("SELECT n.id FROM kg_notes n JOIN kg_uploads u ON u.document_id = n.document_id WHERE u.id = %s",
                       (uid,)).fetchone()[0]
    db.use(conn)
    try:
        hits = retrieve.passages("cs", "Collision chains in hashing", skills=[CS], k=10)
        assert nid in [h["id"] for h in hits]
        assert nid not in [h["id"] for h in retrieve.passages("founder", "Collision chains in hashing", k=10)]
    finally:
        db.use(None)


# ---------- A1: ownership ----------

def test_save_sets_the_owner_in_the_same_transaction(conn, fake, test_dsn):
    uid = worker.submit(conn, "a.md", b"x")
    kept = [{"title": "t", "text": "unique text a1", "pages": [1], "graph": "cs", "parts": [],
             "covers": [{"skill": CS, "w": 0.8}]}]
    doc, ids = write.save(conn, uid, "a1" * 32, 1, None, kept)
    other = psycopg.connect(test_dsn)
    assert other.execute("SELECT document_id::text, graphs FROM kg_uploads WHERE id = %s", (uid,)).fetchone() == (doc, ["cs"])
    other.close()
    assert worker.delete(conn, uid) == 1 and not conn.execute("SELECT 1 FROM kg_nodes WHERE id = %s", (ids[0],)).fetchone()


def test_delete_then_save_saves_nothing(conn, fake):
    uid = worker.submit(conn, "a.md", b"y")
    worker.delete(conn, uid)
    with pytest.raises(write.UploadGone):
        write.save(conn, uid, "b1" * 32, 1, None, [{"title": "t", "text": "x", "pages": [1], "graph": "cs", "parts": [],
                                                    "covers": [{"skill": CS, "w": 0.8}]}])
    conn.rollback()
    assert not conn.execute("SELECT 1 FROM documents WHERE sha256 = %s", ("b1" * 32,)).fetchone()


# ---------- A2: nothing after save rejects or fails it ----------

def test_an_error_after_save_still_ends_done(conn, fake, monkeypatch):
    monkeypatch.setattr(write, "goals_helped", lambda c, s: 1 / 0)
    before = snapshot(conn)
    uid, r = upload(conn, doc_md(f"x {CS}", seed=8))
    assert r["status"] == "done" and conn.execute("SELECT count(*) FROM kg_nodes WHERE origin = 'upload'").fetchone()[0] == 1
    assert snapshot(conn) == before


def test_embedding_failure_after_save_keeps_the_notes(conn, fake, monkeypatch):
    monkeypatch.setattr(vectors, "embed_missing", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("db hiccup")))
    before = snapshot(conn)
    uid, r = upload(conn, doc_md(f"x {CS}", seed=9))
    status, _, report = check_invariants(conn, uid, before)
    assert status == "done" and report["steps"]["embed"] == {"failed": True}


def test_a_worker_killed_after_saving_is_finished_not_rejected(conn, fake, monkeypatch):
    real = worker._finish_saved
    monkeypatch.setattr(worker, "_finish_saved", lambda *a: (_ for _ in ()).throw(SystemExit("killed")))
    uid = worker.submit(conn, "k.md", doc_md(f"x {CS}", seed=10))
    with pytest.raises(SystemExit):
        worker.process(conn, uid)
    monkeypatch.setattr(worker, "_finish_saved", real)
    conn.rollback()
    conn.execute("UPDATE kg_uploads SET status = 'embedding', updated_at = now() - interval '31 minutes' WHERE id = %s", (uid,))
    conn.execute("DELETE FROM kg_vectors WHERE item_id IN (SELECT id FROM kg_nodes WHERE origin = 'upload')")
    conn.commit()
    before = snapshot(conn)
    worker.run_pending(conn)
    status, _, _ = check_invariants(conn, uid, before)
    assert status == "done"


# ---------- A3: bad embeddings ----------

@pytest.mark.parametrize("override", [
    lambda texts: [[0.0] * 768 for _ in texts],              # all zeros
    lambda texts: [[1.0] * 512 for _ in texts],              # wrong size
    lambda texts: [[1.0] * 768 for _ in texts][:-1] or [],   # wrong count
])
def test_bad_piece_embeddings_fail_never_nan(conn, fake, override):
    fake["embed_override"] = override
    before = snapshot(conn)
    uid, r = upload(conn, doc_md(f"x {CS}", f"y {CS}", seed=11))
    check_invariants(conn, uid, before)
    assert r["status"] == "failed" and "BadEmbedding" in r["report"]["error"] and fake["chat"] == []


def test_a_zero_index_row_is_skipped(conn, fake):
    emb, sha = conn.execute("SELECT embedding::text, text_sha FROM kg_vectors WHERE model = %s AND item_id = %s",
                            (MODEL_KEY, COMMON)).fetchone()
    conn.execute("UPDATE kg_vectors SET embedding = array_fill(0, ARRAY[768])::halfvec, text_sha = 'zero' "
                 "WHERE model = %s AND item_id = %s", (MODEL_KEY, COMMON))
    conn.commit()
    try:
        idx = locate.skill_index(conn, MODEL_KEY)
        assert COMMON not in idx["ids"] and not np.isnan(idx["mat"]).any()
    finally:  # put the row back exactly, or a later upload's step 10 would re-embed it (B9 would catch that)
        conn.execute("UPDATE kg_vectors SET embedding = %s::halfvec, text_sha = %s WHERE model = %s AND item_id = %s",
                     (emb, sha, MODEL_KEY, COMMON))
        conn.commit()


# ---------- A4: caches see edits ----------

def test_the_skill_cache_sees_reembedding_and_tree_edits(conn, fake):
    idx = locate.skill_index(conn, MODEL_KEY)
    key1 = locate._matrix["key"]
    assert key1[1] == conn.execute("SELECT current_database()").fetchone()[0]
    conn.execute("UPDATE kg_vectors SET text_sha = text_sha || 'x' WHERE model = %s AND item_id = %s", (MODEL_KEY, CS))
    conn.commit()
    locate.skill_index(conn, MODEL_KEY)
    assert locate._matrix["key"] != key1
    topic = idx["topic"][CS]
    other = conn.execute("SELECT id FROM kg_topics WHERE id <> %s AND id IN (SELECT id FROM kg_nodes WHERE graph = 'cs') "
                         "ORDER BY id LIMIT 1", (topic,)).fetchone()[0]
    conn.execute("UPDATE kg_edges SET dst = %s WHERE src = %s AND dst = %s AND type = 'part_of'", (other, CS, topic))
    conn.commit()
    try:
        assert locate.skill_index(conn, MODEL_KEY)["topic"][CS] == other
    finally:
        conn.execute("UPDATE kg_edges SET dst = %s WHERE src = %s AND dst = %s AND type = 'part_of'", (topic, CS, other))
        conn.execute("UPDATE kg_vectors SET text_sha = left(text_sha, -1) WHERE model = %s AND item_id = %s", (MODEL_KEY, CS))
        conn.commit()


def test_the_note_cache_sees_a_note_edited_in_place(conn, fake):
    nid, t = conn.execute("SELECT id, note_text FROM kg_notes WHERE length(note_text) > 800 ORDER BY id LIMIT 1").fetchone()
    share, holder = locate.contained(conn, t)
    assert share > 0.99
    same = [r[0] for r in conn.execute("SELECT id FROM kg_notes WHERE note_text = %s", (t,))]  # duplicates of it too
    conn.execute("UPDATE kg_notes SET note_text = 'replaced ' || id WHERE id = ANY(%s)", (same,))
    conn.commit()
    try:
        after = locate.contained(conn, t)
        assert after[1] != holder and after[0] < share
    finally:
        conn.execute("UPDATE kg_notes SET note_text = %s WHERE id = ANY(%s)", (t, same))
        conn.commit()


# ---------- A5: word fallback ----------

def test_word_fallback_without_skill_vectors_makes_no_embedding_call(conn, fake, monkeypatch):
    monkeypatch.setenv("EMBEDDING_DIMENSIONS", "512")  # a model key with no vectors at all
    monkeypatch.setattr(vectors, "embed_missing", lambda *a, **k: 0)
    uid, r = upload(conn, b"<!-- page 1 -->\n# Hash tables\nSeparate chaining resolves collisions in a hash table with "
                          b"linked lists; the load factor sets the expected chain length.\n")
    assert r["report"]["steps"]["match"]["by"] == "words" and fake["embed"] == []
    lst = fake["chat"][0]["messages"][1]["content"]
    assert "### None" not in lst and "### \n" not in lst


# ---------- A6: dropped batches ----------

def _big_md(pages, per_page_parts=3, words=310, seed=0):
    """Pages of 3 parts of 310 short words: split_page cuts each page into 3 pieces, so 40 pages give 120 pieces (3
    batches), under read.MAX_CHARS."""
    import random
    r = random.Random(seed)
    out = []
    for i in range(1, pages + 1):
        body = "".join(f"\n# Topic {r.randint(0, 10**9):x} notes\n{CS} " + " ".join(f"{r.choice('abcdefghij')}{r.randint(0, 9)}" for _ in range(words))
                       for k in range(per_page_parts))
        out.append(f"<!-- page {i} -->{body}\n")
    return "".join(out).encode()


def test_a_dropped_middle_batch_makes_partial_and_the_report_matches_rows(conn, fake):
    def tag_(chunks, kw):
        if any(p == "n41" for _, p, _ in chunks):
            return "not json"
        return "\n".join(json.dumps({"sha": s, "pids": [p], "title": "T", "covers": [{"skill": CS, "w": 0.8}]})
                         for s, p, _ in chunks)
    fake["tag"] = tag_
    before = snapshot(conn)
    uid, r = upload(conn, _big_md(40, seed=12))
    status, message, report = check_invariants(conn, uid, before)
    assert status == "partial" and "couldn't be processed" in message
    assert report["steps"]["tag"]["dropped_pieces"] == 40


def test_a_dropped_batch_and_nothing_else_usable_fails(conn, fake):
    fake["tag"] = lambda chunks, kw: "not json" if any(p == "n1" for _, p, _ in chunks) else "\n".join(
        json.dumps({"sha": s, "pids": [p], "title": "T", "covers": [], "junk": True}) for s, p, _ in chunks)
    before = snapshot(conn)
    uid, r = upload(conn, _big_md(20, seed=13))
    check_invariants(conn, uid, before)
    assert r["status"] == "failed"


# ---------- A8: the cache race ----------

def test_two_workers_storing_the_same_key_get_the_same_answer(conn, test_dsn):
    out = []

    def worker_(value):
        c = psycopg.connect(test_dsn)
        out.append(model.put(c, "race", "v1", "same input", {"text": value}))
        c.close()
    ts = [threading.Thread(target=worker_, args=(v,)) for v in ("first", "second")]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert out[0] == out[1]


# ---------- A9: the queue ----------

def test_queue_order_limit_and_due_time(conn, fake):
    a = worker.submit(conn, "a.md", doc_md(f"a {CS}", seed=20))
    b = worker.submit(conn, "b.md", doc_md(f"b {CS}", seed=21))
    c = worker.submit(conn, "c.md", doc_md(f"c {CS}", seed=22))
    conn.execute("UPDATE kg_uploads SET next_attempt_at = now() + interval '1 hour' WHERE id = %s", (c,))
    conn.commit()
    assert worker.run_pending(conn, limit=1) == 1
    st = dict(conn.execute("SELECT id::text, status FROM kg_uploads"))
    assert st[a] == "done" and st[b] == "queued"
    assert worker.run_pending(conn) == 1 and worker.run_pending(conn) == 0
    assert dict(conn.execute("SELECT id::text, status FROM kg_uploads"))[c] == "queued"


def test_provider_outage_backs_off_then_fails_after_five(conn, fake):
    fake["chat_error"] = HTTPError(503)
    uid = worker.submit(conn, "o.md", doc_md(f"x {CS}", seed=23))
    waits = []
    for _ in range(5):
        conn.execute("UPDATE kg_uploads SET next_attempt_at = now() WHERE id = %s", (uid,))
        conn.commit()
        worker.run_pending(conn)
        st, mins = conn.execute("SELECT status, round(extract(epoch FROM next_attempt_at - updated_at) / 60) FROM kg_uploads "
                                "WHERE id = %s", (uid,)).fetchone()
        waits.append((st, int(mins)))
    assert waits == [("failed_retrying", 1), ("failed_retrying", 2), ("failed_retrying", 4), ("failed_retrying", 8),
                     ("failed", 0)] or waits[-1][0] == "failed"
    assert [w for _, w in waits[:4]] == [1, 2, 4, 8]


def test_stale_rows_are_taken_again_live_ones_not(conn, fake):
    old = worker.submit(conn, "old.md", doc_md(f"x {CS}", seed=24))
    new = worker.submit(conn, "new.md", doc_md(f"y {CS}", seed=25))
    used = worker.submit(conn, "used.md", doc_md(f"z {CS}", seed=26))
    conn.execute("UPDATE kg_uploads SET status = 'tagging', updated_at = now() - interval '31 minutes' WHERE id IN (%s, %s)",
                 (old, used))
    conn.execute("UPDATE kg_uploads SET attempts = 5 WHERE id = %s", (used,))
    conn.execute("UPDATE kg_uploads SET status = 'tagging', updated_at = now() - interval '29 minutes' WHERE id = %s", (new,))
    conn.commit()
    worker.run_pending(conn)
    st = dict(conn.execute("SELECT id::text, status FROM kg_uploads"))
    assert st[old] == "done" and st[new] == "tagging" and st[used] == "failed"


def test_a_row_without_bytes_fails_cleanly(conn, fake):
    uid = worker.submit(conn, "x.md", doc_md(f"x {CS}", seed=27))
    conn.execute("UPDATE kg_uploads SET data = NULL WHERE id = %s", (uid,))
    conn.commit()
    r = worker.process(conn, uid)
    assert r["status"] == "failed" and r["message"] == worker.MESSAGES["gone"]
    assert worker.process(conn, "00000000-0000-0000-0000-000000000000")["status"] == "gone"


def test_heartbeats_keep_a_slow_job_live(conn, fake, monkeypatch, test_dsn):
    uid = worker.submit(conn, "slow.md", doc_md(f"x {CS}", seed=28))
    seen = []

    def slow_tag(chunks, kw):  # while the model "works", the row's clock is moved back; the next heartbeat moves it on
        c = psycopg.connect(test_dsn)
        c.execute("UPDATE kg_uploads SET updated_at = now() - interval '29 minutes' WHERE id = %s", (uid,))
        c.commit()
        seen.append(worker.requeue_stale(c))
        c.close()
        return "\n".join(json.dumps({"sha": s, "pids": [p], "title": "T", "covers": [{"skill": CS, "w": 0.8}]})
                         for s, p, _ in chunks)
    fake["tag"] = slow_tag
    assert worker.process(conn, uid)["status"] == "done" and seen == [0]


# ---------- A11 and A16: reprocess and the tag cache ----------

def test_reprocess_gives_the_same_notes_without_chat_calls(conn, fake):
    uid, _ = upload(conn, doc_md(f"x {CS}", f"y {CS}", seed=30))
    notes1 = sorted(r[0] for r in conn.execute("SELECT id FROM kg_nodes WHERE origin = 'upload'"))
    chats, embeds = len(fake["chat"]), len(fake["embed"])
    r = worker.reprocess(conn, uid)
    assert r["status"] == "done" and len(fake["chat"]) == chats and len(fake["embed"]) > embeds
    assert sorted(r[0] for r in conn.execute("SELECT id FROM kg_nodes WHERE origin = 'upload'")) == notes1
    assert conn.execute("SELECT attempts FROM kg_uploads WHERE id = %s", (uid,)).fetchone()[0] == 1


def test_a_batch_that_passed_on_retry_is_replayed_and_a_dropped_one_is_not(conn, fake):
    n = {"calls": 0}

    def tag_(chunks, kw):
        n["calls"] += 1
        if len(kw["messages"]) == 2:  # every first request is answered badly; retries well
            return "not json"
        return "\n".join(json.dumps({"sha": s, "pids": [p], "title": "T", "covers": [{"skill": CS, "w": 0.8}]})
                         for s, p, _ in chunks)
    fake["tag"] = tag_
    uid, r = upload(conn, doc_md(f"x {CS}", seed=31))
    assert r["status"] == "done" and n["calls"] == 2
    worker.reprocess(conn, uid)
    assert n["calls"] == 2  # the final answer was stored under the first request's key
    fake["tag"] = lambda chunks, kw: (n.__setitem__("calls", n["calls"] + 1), "not json")[1]
    uid2, r = upload(conn, doc_md(f"y {CS}", seed=32))
    assert r["status"] == "failed" and n["calls"] == 4
    worker.reprocess(conn, uid2)
    assert n["calls"] == 6  # nothing stored for a dropped batch: asked again


# ---------- A13: pages before a failed page are kept ----------

def _pdf(sizes):
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument.new()
    for w in sizes:
        doc.new_page(w, 792)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_a_failed_page_keeps_the_others_and_the_retry_reads_only_it(conn, fake):
    widths = [600, 610, 620, 630, 640]  # different sizes, so five different page images
    fake["ocr_error"] = lambda kw: "fail" in fake and len(fake["ocr"]) and _width(kw) == 620
    fake["fail"] = True
    uid = worker.submit(conn, "p.pdf", _pdf(widths))
    r = worker.process(conn, uid)
    assert r["status"] == "failed_retrying"
    assert conn.execute("SELECT count(*) FROM kg_llm_cache WHERE kind = 'ocr'").fetchone()[0] == 4
    fake.pop("fail")
    calls = len(fake["ocr"])
    conn.execute("UPDATE kg_uploads SET next_attempt_at = now() WHERE id = %s", (uid,))
    conn.commit()
    worker.run_pending(conn)
    assert len(fake["ocr"]) == calls + 1


def _width(kw):
    import base64
    from PIL import Image
    url = kw["messages"][-1]["content"][1]["image_url"]["url"]
    return round(Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))).size[0] / 2)


# ---------- A14: the same file at the same moment ----------

def test_a_locked_file_is_deferred_not_waited_for(conn, fake, test_dsn):
    body = doc_md(f"x {CS}", seed=33)
    uid = worker.submit(conn, "l.md", body)
    holder = psycopg.connect(test_dsn)
    holder.execute("SELECT pg_advisory_lock(hashtext(%s))", (locate.file_sha(body),))
    try:
        assert worker.run_pending(conn) == 1
        st, attempts, later = conn.execute("SELECT status, attempts, next_attempt_at > now() FROM kg_uploads WHERE id = %s",
                                           (uid,)).fetchone()
        assert (st, attempts, later) == ("queued", 0, True) and fake["chat"] == []
    finally:
        holder.close()


# ---------- A17: config errors ----------

def test_a_wrong_key_fails_with_the_admin_message(conn, fake):
    fake["chat_error"] = HTTPError(401)
    uid, r = upload(conn, doc_md(f"x {CS}", seed=34))
    assert r["status"] == "failed" and r["message"] == worker.MESSAGES["config"] and len(fake["chat"]) == 1


def test_an_embedding_outage_at_matching_is_retried(conn, fake):
    fake["embed_error"] = HTTPError(503)
    uid, r = upload(conn, doc_md(f"x {CS}", seed=35))
    assert r["status"] == "failed_retrying" and len(fake["embed"]) == 3


# ---------- A10: per-graph reset ----------

def test_reset_of_one_graph_removes_the_whole_upload(conn, fake):
    from load_pg import load_seed
    uid, r = upload(conn, doc_md(f"a {CS}", f"b {COMMON}", seed=40))
    assert sorted(conn.execute("SELECT graphs FROM kg_uploads WHERE id = %s", (uid,)).fetchone()[0]) == ["common", "cs"]
    load_seed(conn, SEED_KG, reset=True, only=["cs"])
    vectors.load(conn, MODEL_KEY)  # a reset reloads the graph, not its vectors
    assert conn.execute("SELECT count(*) FROM kg_nodes WHERE origin = 'upload'").fetchone()[0] == 0
    assert not conn.execute("SELECT 1 FROM kg_uploads WHERE id = %s", (uid,)).fetchone()


def test_reset_keeps_a_document_a_question_cites(conn, fake):
    from load_pg import load_seed
    uid, _ = upload(conn, doc_md(f"a {CS}", seed=41))
    doc = conn.execute("SELECT document_id FROM kg_uploads WHERE id = %s", (uid,)).fetchone()[0]
    q = conn.execute("SELECT s.question_id FROM kg_question_sources s JOIN kg_nodes n ON n.id = s.question_id "
                     "WHERE n.graph = 'me' LIMIT 1").fetchone()[0]
    old = conn.execute("SELECT document_id FROM kg_question_sources WHERE question_id = %s", (q,)).fetchone()[0]
    conn.execute("UPDATE kg_question_sources SET document_id = %s WHERE question_id = %s", (doc, q))
    conn.commit()
    try:
        load_seed(conn, SEED_KG, reset=True, only=["cs"])
        vectors.load(conn, MODEL_KEY)
        assert doc and conn.execute("SELECT 1 FROM documents WHERE id = %s", (doc,)).fetchone()
    finally:
        conn.execute("UPDATE kg_question_sources SET document_id = %s WHERE question_id = %s", (old, q))
        conn.commit()


# ---------- B7 / B8: save, undo, migrations, export ----------

def test_save_is_all_or_nothing(conn, fake):
    uid = worker.submit(conn, "f.md", b"f")
    bad = {"title": "x", "text": "some text", "pages": [1], "graph": "founder", "parts": [],
           "covers": [{"skill": CS, "w": 0.5}]}  # a founder note may not link to a cs skill (010)
    good = {**bad, "text": "other text", "graph": "cs"}
    n = conn.execute("SELECT count(*) FROM kg_nodes").fetchone()[0]
    with pytest.raises(Exception):
        write.save(conn, uid, "f" * 64, 1, None, [good, bad])
    conn.rollback()
    assert conn.execute("SELECT count(*) FROM kg_nodes").fetchone()[0] == n
    assert not conn.execute("SELECT 1 FROM documents WHERE sha256 = %s", ("f" * 64,)).fetchone()
    assert conn.execute("SELECT document_id FROM kg_uploads WHERE id = %s", (uid,)).fetchone()[0] is None


def test_an_area_as_top_course_has_no_course_code(conn, fake):
    uid, r = upload(conn, doc_md(f"about {FOUNDER}", seed=42))
    assert conn.execute("SELECT d.course_code FROM documents d JOIN kg_uploads u ON u.document_id = d.id WHERE u.id = %s",
                        (uid,)).fetchone()[0] is None


def test_undo_variants(conn, fake):
    uid, _ = upload(conn, doc_md(f"x {CS}", f"y {CS}", seed=43))
    doc = conn.execute("SELECT document_id FROM kg_uploads WHERE id = %s", (uid,)).fetchone()[0]
    ids = [r[0] for r in conn.execute("SELECT id FROM kg_notes WHERE document_id = %s", (doc,))]
    assert len(ids) == 2
    assert worker.delete(conn, uid) == 2
    for table, col in (("kg_nodes", "id"), ("kg_edges", "src"), ("kg_note_parts", "note_id"), ("kg_vectors", "item_id")):
        assert conn.execute(f"SELECT count(*) FROM {table} WHERE {col} = ANY(%s)", (ids,)).fetchone()[0] == 0
    assert not conn.execute("SELECT 1 FROM documents WHERE id = %s", (doc,)).fetchone()
    assert worker.delete(conn, uid) is None  # twice / unknown
    rid, r = upload(conn, doc_md(f"r {FAR}", seed=44))
    assert r["status"] == "rejected" and worker.delete(conn, rid) == 0


def test_migration_rules(conn):
    from kb.db import migrate
    uid = worker.submit(conn, "m.md", b"m")
    row = conn.execute("SELECT status, attempts, graphs, next_attempt_at <= now() FROM kg_uploads WHERE id = %s",
                       (uid,)).fetchone()
    assert row == ("queued", 0, [], True)
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("UPDATE kg_uploads SET status = 'weird' WHERE id = %s", (uid,))
    conn.rollback()
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("INSERT INTO kg_nodes (id, kind, origin, graph) VALUES ('zz', 'note', 'elsewhere', 'cs')")
    conn.rollback()
    conn.execute("INSERT INTO kg_upload_missing (upload_id, topic) VALUES (%s, 't')", (uid,))
    conn.execute("DELETE FROM kg_uploads WHERE id = %s", (uid,))
    assert conn.execute("SELECT count(*) FROM kg_upload_missing WHERE upload_id = %s", (uid,)).fetchone()[0] == 0
    conn.commit()
    migrate(conn)
    migrate(conn)


def test_migrations_run_twice_with_uploads_present(conn, fake):
    from kb.db import migrate
    upload(conn, doc_md(f"x {CS}", seed=45))
    migrate(conn)
    migrate(conn)


def test_export_after_uploads_is_identical(conn, fake, tmp_path):
    from load_pg import export_seed
    export_seed(conn, tmp_path / "before")
    upload(conn, doc_md(f"x {CS}", f"y {COMMON}", seed=46))
    export_seed(conn, tmp_path / "after")
    for f in sorted((tmp_path / "before").rglob("*.json")):
        assert f.read_bytes() == (tmp_path / "after" / f.relative_to(tmp_path / "before")).read_bytes(), f


# ---------- B1: submit and the command line ----------

def test_submit_stores_the_bytes_and_refuses_huge_files(conn, monkeypatch):
    uid = worker.submit(conn, "s.md", b"abc")
    assert conn.execute("SELECT data, sha256, attempts FROM kg_uploads WHERE id = %s", (uid,)).fetchone() == \
        (b"abc", locate.file_sha(b"abc"), 0)
    monkeypatch.setattr(worker, "MAX_BYTES", 10)
    with pytest.raises(worker.TooLarge):
        worker.submit(conn, "big.md", b"x" * 11)


def test_cli_exit_codes(conn, fake, monkeypatch, tmp_path, capsys, test_dsn):
    monkeypatch.setenv("DATABASE_URL", test_dsn)
    f = tmp_path / "a.md"
    f.write_bytes(doc_md(f"x {CS}", seed=47))
    assert worker.main(["add", str(f)]) == 0
    assert worker.main(["add"]) == 2
    assert worker.main(["add", str(tmp_path / "missing.md")]) == 2
    assert worker.main(["run"]) == 0
    uid = conn.execute("SELECT id::text FROM kg_uploads LIMIT 1").fetchone()[0]
    conn.commit()  # the CLI migrates on start: an open transaction here would block its ALTER TABLE
    assert worker.main(["delete", uid]) == 0
    assert worker.main(["delete", "00000000-0000-0000-0000-000000000000"]) == 1
    assert worker.main(["delete", "not-a-uuid"]) == 2
    assert worker.main(["bogus"]) == 2
