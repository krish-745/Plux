"""kb.retrieve, kind A (kg-retrieval-plan step 3), on the whole seed loaded into the test database kb_test
(tests/conftest.py; skipped when the server is down). Ported from prototype 1.1's tests of the same functions:
1. every function returns real rows for one skill in each graph;
2. every source resolves to a document and page or a URL (or is flagged, never guessed);
3. founder results never hold an id from another graph;
4. me results never hold a cs id.
"""
import json
from pathlib import Path

import pytest

psycopg = pytest.importorskip("psycopg")
from kb import db, retrieve, sources  # noqa: E402
from kb.db import migrate  # noqa: E402

SEED = Path(__file__).resolve().parents[2] / "seed_data" / "kg"
GRAPHS = ("cs", "me", "econ", "founder", "design")


@pytest.fixture(scope="module", autouse=True)
def _graphs(test_dsn):
    import sys
    sys.path.insert(0, str(SEED.parents[1] / "kg"))
    from load_pg import load_seed
    c = psycopg.connect(test_dsn)
    c.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    migrate(c)
    load_seed(c, SEED)
    c.autocommit = True
    db.use(c)
    yield
    db.use(None)
    c.close()


def _q(sql, *args):
    with db.cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchall()


def _skill_in(graph, with_edge, src_kind="%"):
    """A skill of this graph that has the given edge type pointing at it (tests or covers), from a node of src_kind."""
    return _q("""SELECT s.id FROM kg_skills s JOIN kg_nodes n ON n.id = s.id AND n.graph = %s
                 WHERE EXISTS (SELECT 1 FROM kg_edges e JOIN kg_nodes src ON src.id = e.src AND src.kind LIKE %s
                               WHERE e.dst = s.id AND e.type = %s) ORDER BY s.id LIMIT 1""",
              graph, src_kind, with_edge)[0]["id"]


def _graph_of(ids):
    return {r["id"]: r["graph"] for r in _q("SELECT id, graph FROM kg_nodes WHERE id = ANY(%s)", list(ids))}


# ---- 1. every function returns real rows for one skill in each graph ----

@pytest.mark.parametrize("graph", ["cs", "me"])
def test_questions_and_materials_return_real_rows_for_cs_and_me(graph):
    skill = _q("""SELECT DISTINCT s.id FROM kg_skills s
                 JOIN kg_nodes n ON n.id = s.id AND n.graph = %s
                 JOIN kg_edges e ON e.dst = s.id AND e.type = 'tests'
                 JOIN kg_nodes src ON src.id = e.src AND src.kind = 'question' AND src.graph = ANY(%s)
                 JOIN kg_questions q ON q.id = src.id AND q.kind = 'question' AND NOT q.needs_figure
                 WHERE q.difficulty IS NULL OR q.difficulty BETWEEN 0 AND 10
                 ORDER BY s.id LIMIT 1""",
                 graph, list(retrieve.visible(graph)))[0]["id"]
    qs = retrieve.questions_for(graph, skill, (0, 10), limit=5)
    assert qs and all(q["sources"] and q["graph"] in retrieve.visible(graph) for q in qs)
    assert retrieve.skill_materials(graph, _skill_in(graph, "covers", "note"))["notes"]
    assert retrieve.skill_courses(graph, skill)
    assert retrieve.prereqs(graph, _q("SELECT src FROM kg_edges e JOIN kg_nodes n ON n.id = e.src AND n.graph = %s "
                                      "WHERE e.type = 'requires' LIMIT 1", graph)[0]["src"])


@pytest.mark.parametrize("graph", ["founder", "design"])
def test_materials_and_goal_skills_return_real_rows_for_founder_and_design(graph):
    goal = _q("SELECT id FROM kg_nodes WHERE kind = 'goal' AND graph = %s", graph)[0]["id"]
    gs = retrieve.goal_skills(graph, goal)
    assert gs and all(g["weight"] >= 0 for g in gs)
    mats = [retrieve.skill_materials(graph, g["id"]) for g in gs]
    assert any(m["resources"] for m in mats)


def test_goal_skills_for_a_cs_goal():
    assert retrieve.goal_skills("cs", "goal_ai_engineer")


def test_shared_quick_checks_are_visible_in_all_common_graph_scopes():
    expected = {f"g_quick_noncs_c01_normal_shear_stress_{variant:02d}" for variant in range(1, 7)}
    for graph in ("me", "econ", "cs"):
        rows = retrieve.questions_for(graph, "normal_shear_stress", limit=100, with_sources=False)
        assert {row["id"]: row["graph"] for row in rows if row["id"] in expected} == dict.fromkeys(expected, "common")


def test_shared_goal_only_returns_skills_visible_to_the_requested_graph():
    goal = "test_shared_goal"
    with db.cursor() as cur, cur.connection.transaction(force_rollback=True):
        cur.execute("INSERT INTO kg_nodes (id, kind, graph) VALUES (%s, 'goal', 'common')", (goal,))
        cur.execute("INSERT INTO kg_goals (id, name) VALUES (%s, 'Shared goal')", (goal,))
        cur.execute(
            """INSERT INTO kg_edges (src, dst, type, w)
               SELECT %s, min(id), 'needs', 1 FROM kg_nodes
               WHERE kind = 'skill' AND graph IN ('cs', 'common', 'econ') GROUP BY graph""",
            (goal,),
        )

        assert {r["graph"] for r in retrieve.goal_skills("cs", goal)} == {"cs", "common"}
        assert {r["graph"] for r in retrieve.goal_skills("econ", goal)} == {"econ", "common"}
        assert {r["graph"] for r in retrieve.goal_skills("common", goal)} == {"common"}


def test_graph_has_no_default():
    with pytest.raises(TypeError):
        retrieve.questions_for(skill="dfs")  # type: ignore[call-arg]
    with pytest.raises(ValueError):
        retrieve.questions_for("nope", "dfs")


# ---- 2. every source resolves to a document and page or a URL, or is flagged ----

def test_every_source_resolves_or_is_flagged_and_labels_stay_anonymous():
    import re

    titles = [re.compile(r"(?<![a-z0-9])" + re.escape(r["title"].lower()) + r"(?![a-z0-9])")
              for r in _q("SELECT DISTINCT title FROM documents WHERE length(title) >= 15")]
    for graph in ("common", *GRAPHS):
        for kind in ("question", "note", "resource"):
            ids = [r["id"] for r in _q("SELECT id FROM kg_nodes WHERE graph = %s AND kind = %s ORDER BY id LIMIT 150", graph, kind)]
            for i, s in sources.sources_of(ids).items():
                required = {"kind", "label", "course_code", "exam", "year", "number", "pages", "url", "licence",
                            "graph", "recorded", "from", "doc_sha"}
                optional = {"nc", "attribution"} if kind == "resource" else set()
                assert required <= s.keys() <= required | optional, s
                if "nc" in s:
                    assert isinstance(s["nc"], bool)
                if "attribution" in s:
                    assert isinstance(s["attribution"], str) and s["attribution"].strip()
                assert s["graph"] == graph
                if not s["recorded"]:
                    assert s["label"].startswith(sources.NOT_RECORDED) or "not recorded" in s["label"], s
                    continue
                if s["kind"] in ("pyq", "tutorial", "assignment"):
                    assert s["number"] and s["doc_sha"], s
                elif s["kind"] == "note":
                    assert s["pages"] and s["doc_sha"], s
                elif s["kind"] == "derived":
                    assert s["from"] and any(k["recorded"] for k in s["from"]), s
                    assert sources.AI_NOTE in s["label"]
                else:
                    assert s["url"] or s["doc_sha"] or s["course_code"], s
                assert not any(t.search(s["label"].lower()) for t in titles), s["label"]


def test_an_unknown_id_is_not_recorded_never_guessed():
    s = sources.source_of("q_does_not_exist")
    assert s["recorded"] is False and s["label"] == sources.NOT_RECORDED and s["from"] == []


def test_label_shapes():
    assert sources.pages_text([12, 13, 14]) == "pp. 12–14"
    assert sources.pages_text([5]) == "p. 5"
    assert sources.pages_text([3, 9]) == "pp. 3, 9"
    pyq = next(r["id"] for r in _q("SELECT q.id FROM kg_questions q JOIN kg_question_sources s ON s.question_id = q.id "
                                   "WHERE q.source = 'pyq' AND s.exam = 'ESE' AND s.year IS NOT NULL LIMIT 1"))
    assert sources.source_of(pyq)["label"].startswith("ESE 20")


# ---- 3 and 4. isolation ----

def _all_ids(rows):
    ids = set()
    for r in rows:
        if "id" in r:
            ids.add(r["id"])
        for k in ("notes", "resources"):
            ids |= {x["id"] for x in r.get(k, [])}
    return ids


def test_founder_never_sees_another_graph():
    cs_skill = _skill_in("cs", "tests")
    assert retrieve.questions_for("founder", cs_skill) == []
    assert retrieve.skill_materials("founder", cs_skill)["notes"] == []
    assert retrieve.prereqs("founder", cs_skill) == []
    assert retrieve.find_nodes("founder", "data structures algorithms binary tree") == [] or \
        {r["graph"] for r in retrieve.find_nodes("founder", "data structures algorithms binary tree")} == {"founder"}
    goal = "goal_founder"
    rows = retrieve.goal_skills("founder", goal)
    mats = [retrieve.skill_materials("founder", r["id"]) for r in rows]
    ids = {r["id"] for r in rows} | _all_ids(mats)
    assert ids and set(_graph_of(ids).values()) == {"founder"}
    assert retrieve.goal_skills("founder", "goal_ai_engineer") == []


def test_me_never_sees_cs():
    cs_only = _q("""SELECT s.id FROM kg_skills s JOIN kg_nodes n ON n.id = s.id AND n.graph = 'cs'
                    WHERE EXISTS (SELECT 1 FROM kg_edges e WHERE e.dst = s.id AND e.type = 'tests') LIMIT 5""")
    for r in cs_only:
        assert retrieve.questions_for("me", r["id"]) == []
        assert retrieve.skill_materials("me", r["id"])["notes"] == []
    me_skill = _skill_in("me", "tests")
    seen = set()
    for q in retrieve.questions_for("me", me_skill, limit=20):
        seen.add(q["id"])
    seen |= _all_ids([retrieve.skill_materials("me", me_skill)])
    seen |= {r["id"] for r in retrieve.prereqs("me", me_skill, 5)}
    seen |= {r["id"] for r in retrieve.find_nodes("me", "data structure tree graph", 10)}
    assert set(_graph_of(seen).values()) <= {"me", "common"}
    # a common skill read through `me` returns common's questions
    common_skill = _skill_in("common", "tests")
    qs = retrieve.questions_for("me", common_skill, limit=5)
    assert qs and {q["graph"] for q in qs} == {"common"}


# ---- step 4: page-level citations from note parts ----

def test_cite_pages_names_the_matching_part():
    note = "test_page_citation"
    first, last = "Granite forms beneath the surface.", "Basalt forms from cooling lava."
    with db.cursor() as cur, cur.connection.transaction(force_rollback=True):
        document = cur.execute(
            "INSERT INTO documents (sha256, bucket) VALUES (%s, 'test') RETURNING id", ("f" * 64,)
        ).fetchone()["id"]
        cur.execute("INSERT INTO kg_nodes (id, kind, graph) VALUES (%s, 'note', 'cs')", (note,))
        cur.execute(
            "INSERT INTO kg_notes (id, name, document_id, pages, note_text) VALUES (%s, %s, %s, %s, %s)",
            (note, "Example note", document, [2, 3], f"{first}\n\n{last}"),
        )
        cur.executemany(
            "INSERT INTO kg_note_parts (note_id, ord, pages, part_text) VALUES (%s, %s, %s, %s)",
            [(note, 0, [2], first), (note, 1, [3], last)],
        )
        assert retrieve.cite_pages(note, question="granite", answer=last) == [3]
        assert retrieve.cite_pages(note, question="granite") == [2]
        assert retrieve.cite_pages(note, question="zzqx") == [2, 3]


def test_every_part_page_is_a_page_of_its_note():
    bad = _q("""SELECT p.note_id FROM kg_note_parts p JOIN kg_notes n ON n.id = p.note_id
                WHERE NOT p.pages <@ n.pages LIMIT 3""")
    assert not bad


# ---- step 6: vectors and hybrid search, with a fake embedder (no model call) ----

def fake_embed(texts):
    """Bag of words hashed into 64 numbers: texts that share words point the same way."""
    import hashlib
    import math
    out = []
    for t in texts:
        v = [0.0] * 64
        for w in retrieve._WORD.findall(t.lower()):
            v[int(hashlib.md5(w.encode()).hexdigest(), 16) % 64] += 1.0
        n = math.sqrt(sum(x * x for x in v)) or 1.0
        out.append([x / n for x in v])
    return out


@pytest.fixture(scope="module")
def vecs(test_dsn):
    from kb import vectors
    import os
    old = os.environ.get("EMBEDDING_MODEL"), os.environ.get("EMBEDDING_DIMENSIONS")
    os.environ["EMBEDDING_MODEL"], os.environ["EMBEDDING_DIMENSIONS"] = "fake", "64"
    vectors._query_embed = fake_embed
    batches = []
    with psycopg.connect(test_dsn) as c:
        first = vectors.ensure(c, embed=lambda t: batches.append(len(t)) or fake_embed(t), stop=lambda: len(batches) >= 2)
    yield {"first": first, "model": vectors.model_key(), "dsn": test_dsn}
    vectors._query_embed = None
    for k, v in zip(("EMBEDDING_MODEL", "EMBEDDING_DIMENSIONS"), old):
        os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


def test_embedding_resumes_after_a_stop(vecs):
    from kb import vectors
    assert vecs["model"] == "fake@64" and vecs["first"]["embedded"] == 128  # stopped after two batches of 64
    with psycopg.connect(vecs["dsn"]) as c:
        left = len(vectors.missing(c, "fake@64"))
        assert vectors.embed_missing(c, "fake@64", fake_embed, batch=500) == left  # carries on, doesn't start over
        assert vectors.missing(c, "fake@64") == []


def test_a_renamed_skill_is_stale(vecs):
    from kb import vectors
    sk = _q("SELECT id FROM kg_skills ORDER BY id LIMIT 1")[0]["id"]
    with psycopg.connect(vecs["dsn"]) as c:
        c.execute("UPDATE kg_skills SET name = name || ' renamed' WHERE id = %s", (sk,))
        assert sk in {i for i, _, _ in vectors.missing(c, "fake@64")}
        c.rollback()


def test_vectors_seed_round_trip(vecs, tmp_path):
    from kb import vectors
    before = _q("SELECT item_id, embedding::text AS e FROM kg_vectors WHERE model = 'fake@64' ORDER BY 1 LIMIT 50")
    with psycopg.connect(vecs["dsn"]) as c:
        n = vectors.export(c, "fake@64", tmp_path / "v")
        c.execute("DELETE FROM kg_vectors WHERE model = 'fake@64'")
        assert vectors.load(c, "fake@64", tmp_path / "v") == n
        assert json.loads((tmp_path / "v" / "meta.json").read_text())["dimensions"] == 64
        json.loads((tmp_path / "v" / "part-000.json").read_text())  # plain JSON (PS section 6)
    assert _q("SELECT item_id, embedding::text AS e FROM kg_vectors WHERE model = 'fake@64' ORDER BY 1 LIMIT 50") == before


def test_model_key_ignores_the_provider_route():
    from kb import vectors
    keys = {vectors.model_key(m, 768) for m in ("openrouter/openai/text-embedding-3-large", "openai/text-embedding-3-large",
                                                "text-embedding-3-large")}
    assert keys == {"text-embedding-3-large@768"}


def test_embedding_defaults_to_768_when_dimensions_are_unset_or_empty(monkeypatch):
    import sys
    from types import SimpleNamespace
    from kb import vectors

    model = "openrouter/openai/text-embedding-3-large"
    monkeypatch.delenv("EMBEDDING_DIMENSIONS", raising=False)
    assert vectors.model_key(model) == "text-embedding-3-large@768"

    monkeypatch.setenv("EMBEDDING_DIMENSIONS", "")
    assert vectors.model_key(model) == "text-embedding-3-large@768"
    assert vectors.model_key("") == ""

    captured = {}
    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(
        embedding=lambda **kwargs: captured.update(kwargs) or SimpleNamespace(data=[{"embedding": [0.1]}])
    ))
    vectors.litellm_embed(model)(["hello"])
    assert captured["dimensions"] == 768


def test_note_parts_embed_resume_go_stale_and_round_trip(vecs, tmp_path):
    """Part vectors (migration 014) follow the item rules: the start-up stop leaves them for later, a second pass
    embeds only what's left, an edited part goes stale, and the part seed loads back the same rows."""
    from kb import vectors
    assert vecs["first"]["parts_embedded"] == 0  # stop() had already fired on the items
    with psycopg.connect(vecs["dsn"]) as c:
        left = len(vectors.missing_parts(c, "fake@64"))
        assert left and vectors.embed_missing_parts(c, "fake@64", fake_embed, batch=500) == left
        assert vectors.missing_parts(c, "fake@64") == []
        note, ord_ = c.execute("SELECT note_id, ord FROM kg_note_parts ORDER BY 1, 2 LIMIT 1").fetchone()
        c.execute("UPDATE kg_note_parts SET part_text = part_text || ' edited' WHERE note_id = %s AND ord = %s",
                  (note, ord_))
        assert (note, ord_) in {(n, o) for n, o, _, _ in vectors.missing_parts(c, "fake@64")}
        c.rollback()
        before = c.execute("SELECT note_id, ord, embedding::text FROM kg_part_vectors WHERE model = 'fake@64' "
                           "ORDER BY 1, 2 LIMIT 50").fetchall()
        n = vectors.export_parts(c, "fake@64", tmp_path / "p")
        c.execute("DELETE FROM kg_part_vectors WHERE model = 'fake@64'")
        assert vectors.load_parts(c, "fake@64", tmp_path / "p") == n
        assert c.execute("SELECT note_id, ord, embedding::text FROM kg_part_vectors WHERE model = 'fake@64' "
                         "ORDER BY 1, 2 LIMIT 50").fetchall() == before


def test_a_note_is_found_by_the_part_that_answers(vecs):
    """The part list ranks a note by its best part: a question worded like a later part of a long note finds it first,
    and passages() fuses that list (no new embedding call: the same question vector)."""
    from kb import vectors
    with psycopg.connect(vecs["dsn"]) as c:
        vectors.embed_missing_parts(c, "fake@64", fake_embed, batch=500)
    row = _q("""SELECT p.note_id, p.part_text, n.graph FROM kg_note_parts p JOIN kg_nodes n ON n.id = p.note_id
                WHERE p.ord > 0 AND n.graph = 'cs' AND length(p.part_text) > 400 ORDER BY p.note_id, p.ord LIMIT 1""")[0]
    qv = retrieve.question_vector(row["part_text"][:600])
    with db.cursor() as cur:
        assert retrieve._part_note_ids(cur, qv, ["cs", "common"])[0] == row["note_id"]
    assert row["note_id"] in [p["id"] for p in retrieve.passages("cs", row["part_text"][:600], skills=[], k=10, qv=qv)]


def test_find_nodes_fuses_both_lists(vecs):
    rows = retrieve.find_nodes("cs", "binary search tree insertion and deletion", 10)
    assert rows and {r["kind"] for r in rows} <= {"skill", "topic", "course", "area"} and all(r["level"] in (1, 2, 3) for r in rows)
    assert [r["rank"] for r in rows] == sorted((r["rank"] for r in rows), reverse=True)
    assert retrieve.rrf([["a", "b"], ["b", "c"]], k=60)[0][0] == "b"  # in both lists beats first in one


def test_passages_cite_pages_and_stay_in_their_graph(vecs):
    ps = retrieve.passages("cs", "why does my pointer code crash", k=5)
    assert ps and all(p["sources"] and p["graph"] in ("cs", "common") for p in ps)
    for p in ps:
        if p["kind"] == "note":
            whole = _q("SELECT pages FROM kg_notes WHERE id = %s", p["id"])[0]["pages"]
            assert p["pages"] and set(p["pages"]) <= set(whole)
    assert set(_graph_of({p["id"] for p in retrieve.passages("me", "stress strain beam bending", k=8)}).values()) <= {"me", "common"}
    assert set(_graph_of({p["id"] for p in retrieve.passages("founder", "how do I find product market fit", k=8)}).values()) <= {"founder"}


def test_empty_scope_falls_back_to_the_whole_graph(vecs):
    ps = retrieve.passages("cs", "linked list", skills=[], k=3)
    assert ps and not any(p["in_scope"] for p in ps)


def test_no_model_means_word_match_only():
    import os
    from kb import vectors
    saved = os.environ.pop("EMBEDDING_MODEL", None)
    try:
        assert vectors.model_key() == "" and retrieve.question_vector("anything") is None
        assert retrieve.passages("cs", "linked list insertion", k=3)
    finally:
        if saved is not None:
            os.environ["EMBEDDING_MODEL"] = saved


# ---- Search over all three levels (find_nodes, resolve, skills_under; ported from tech-1's 2.5 89391be tests) ----

@pytest.fixture
def words_only(monkeypatch):  # these pin tech-1's keyword ranking; the module-scoped vecs fixture may have set a model
    monkeypatch.delenv("EMBEDDING_MODEL", raising=False)


def _is_l2(node):  # a topic directly under a course or a Skill Map area
    return bool(_q("""SELECT 1 FROM kg_edges e JOIN kg_nodes t ON t.id = e.src AND t.kind = 'topic'
                      JOIN kg_nodes p ON p.id = e.dst AND p.kind IN ('course', 'area')
                      WHERE e.src = %s AND e.type = 'part_of'""", node))


def test_find_nodes_puts_the_named_level_first(words_only):
    assert [(r["level"], r["id"]) for r in retrieve.find_nodes("cs", "sorting", 1)] == [(2, "sorting")]
    assert [(r["level"], r["id"]) for r in retrieve.find_nodes("cs", "insertion sort", 1)] == [(3, "insertion_sort")]
    assert [(r["level"], r["id"]) for r in retrieve.find_nodes("cs", "Algorithm", 1)] == [(1, "CSX06")]


def test_find_nodes_levels_are_real_levels_and_middle_groups_never_show(words_only):
    rows = retrieve.find_nodes("cs", "sorts sorting graph algorithms search trees", 40)
    assert rows and {r["level"] for r in rows} <= {1, 2, 3}
    assert all(_is_l2(r["id"]) for r in rows if r["level"] == 2)
    assert all(_q("SELECT 1 FROM kg_skills WHERE id = %s", r["id"]) for r in rows if r["level"] == 3)
    assert all(_q("""SELECT 1 FROM kg_edges e JOIN kg_nodes t ON t.id = e.src AND t.kind = 'topic'
                     WHERE e.dst = %s AND e.type = 'part_of'""", r["id"]) for r in rows if r["level"] == 1)


def test_find_nodes_stays_in_its_graph_and_merges_with_tags(words_only):
    assert all(r["graph"] == "founder" for r in retrieve.find_nodes("founder", "sorting binary tree pricing", 20))
    both = retrieve.find_nodes(["cs", "founder"], "pricing", 10)
    assert {"cs", "founder"} >= {r["graph"] for r in both} and len({r["id"] for r in both}) == len(both)
    assert [r["rank"] for r in both] == sorted((r["rank"] for r in both), reverse=True)
    assert retrieve.find_nodes("cs", "") == [] and retrieve.find_nodes("cs", "?!") == []


def test_resolve_turns_a_topic_or_course_into_its_skills(words_only):
    t = retrieve.resolve(["cs"], "sorting")
    under = set(retrieve.skills_under(["cs"], "sorting"))
    assert (t["level"], t["id"]) == (2, "sorting") and "insertion_sort" in under
    assert t["skills"] and set(t["skills"]) <= under and len(t["skills"]) == len(set(t["skills"]))
    assert retrieve.resolve(["cs"], "insertion sort")["skills"][0] == "insertion_sort"
    assert retrieve.skills_under(["cs"], "insertion_sort") == ["insertion_sort"]
    c = retrieve.resolve(["cs"], "Algorithm", 500)
    assert c["level"] == 1 and c["skills"] and set(c["skills"]) <= set(retrieve.skills_under(["cs"], c["id"]))
    assert retrieve.find_skill(["cs"], "sorting") in under  # a topic's name gives one of its own skills
    assert retrieve.resolve(["cs"], "zzzqqq") is None and retrieve.skills_under(["founder"], "sorting") == []


def test_search_rows_match_the_agreed_text():
    rows = {r["item_id"]: r for r in _q("""SELECT * FROM kg_search_rows WHERE item_id IN ('CSX06', 'sorting',
                                            'insertion_sort')""")}
    assert rows["CSX06"]["level"] == 1 and rows["CSX06"]["kind"] == "course"  # a course is an L1 row
    assert rows["sorting"]["level"] == 2 and rows["sorting"]["row_text"].startswith(rows["sorting"]["name"] + ": ")
    s = rows["insertion_sort"]
    assert s["level"] == 3 and s["row_text"].startswith(s["ctx"] + " · ") and s["name"] in s["row_text"]
    # three levels (4.1 ad05f34): a topic holding skills is always an L2, so no skill row loses its L2 names
    # Materialise level 2 once so seed-wide checks don't expand the search view per edge.
    assert not _q("""WITH visible_topics AS MATERIALIZED (
                         SELECT item_id FROM kg_search_rows WHERE level = 2
                     )
                     SELECT 1 FROM kg_edges e JOIN kg_nodes s ON s.id = e.src AND s.kind = 'skill'
                     JOIN kg_nodes t ON t.id = e.dst AND t.kind = 'topic'
                     WHERE e.type = 'part_of' AND NOT EXISTS (SELECT 1 FROM visible_topics r
                                                              WHERE r.item_id = t.id) LIMIT 1""")
    two = _q("""SELECT e.src AS skill, array_agg(r.name) AS l2s FROM kg_edges e
                JOIN kg_search_rows r ON r.item_id = e.dst AND r.level = 2
                JOIN kg_nodes n ON n.id = e.src AND n.kind = 'skill'
                WHERE e.type = 'part_of' GROUP BY e.src HAVING count(*) > 1 ORDER BY e.src LIMIT 1""")
    if two:  # a skill under two L2s carries both names
        ctx = _q("SELECT ctx FROM kg_search_rows WHERE item_id = %s", two[0]["skill"])[0]["ctx"]
        assert all(n in ctx for n in two[0]["l2s"])


def test_use_cursor_routes_reads_through_an_app_cursor():
    calls = []
    real = db.cursor

    from contextlib import contextmanager

    @contextmanager
    def app_cursor():
        calls.append(1)
        db.use_cursor(None)  # the app's factory would hold its own connection; here it borrows kb's
        try:
            with real() as cur:
                yield cur
        finally:
            db.use_cursor(app_cursor)

    db.use_cursor(app_cursor)
    try:
        assert retrieve.skills_under(["cs"], "insertion_sort") == ["insertion_sort"] and calls
    finally:
        db.use_cursor(None)


def test_shared_goal_only_returns_skills_visible_to_the_requested_graph():
    goal = "test_shared_goal"
    with db.cursor() as cur, cur.connection.transaction(force_rollback=True):
        cur.execute("INSERT INTO kg_nodes (id, kind, graph) VALUES (%s, 'goal', 'common')", (goal,))
        cur.execute("INSERT INTO kg_goals (id, name) VALUES (%s, 'Shared goal')", (goal,))
        cur.execute(
            """INSERT INTO kg_edges (src, dst, type, w)
               SELECT %s, min(id), 'needs', 1 FROM kg_nodes
               WHERE kind = 'skill' AND graph IN ('cs', 'common', 'econ') GROUP BY graph""",
            (goal,),
        )

        assert {r["graph"] for r in retrieve.goal_skills("cs", goal)} == {"cs", "common"}
        assert {r["graph"] for r in retrieve.goal_skills("econ", goal)} == {"econ", "common"}
        assert {r["graph"] for r in retrieve.goal_skills("common", goal)} == {"common"}
