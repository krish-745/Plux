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


def test_off_record_note_search_does_not_log_the_question(monkeypatch):
    from kb import ground

    monkeypatch.setenv("RETRIEVAL", "kb")
    logged = []
    monkeypatch.setattr(ground, "_store_event", lambda *args: logged.append(args))
    assert retrieval_port.passages(CS, "zzqx flurbington", 3, off_record=True) == []
    assert not logged
    assert retrieval_port.passages(CS, "zzqx flurbington", 3) == []
    assert len(logged) == 1


def test_off_record_turn_without_a_vector_is_not_a_degraded_retrieval(monkeypatch):
    from prototype.api import degraded

    monkeypatch.setenv("RETRIEVAL", "kb")
    seen = []
    monkeypatch.setattr(degraded, "note", lambda kind, reason, n=1: seen.append((kind, reason)))
    retrieval_port.passages(CS, "binary search tree insertion", 3, off_record=True)
    assert ("retrieval", "no_vectors") not in seen
    retrieval_port.passages(CS, "binary search tree insertion", 3)  # on record with no vector: still noted
    assert ("retrieval", "no_vectors") in seen


def test_world_cup_resource_is_excluded_from_cs_retrieval(monkeypatch):
    monkeypatch.setenv("RETRIEVAL", "kb")
    resource_id = "r_346f842e2437"
    assert _one("SELECT id FROM kg_nodes WHERE id = %s", resource_id) is None
    question = "who won the cricket world cup"
    passages = retrieval_port.passages(CS, question, 3, qvec=False)
    assert resource_id not in {row["id"] for row in passages}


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


# ---------------- 2026-11-30: floors per model, one embedding per turn, econ, the practice-page explain ----------------

def test_floors_belong_to_a_model_and_an_unmeasured_model_gets_none(monkeypatch, tmp_path):
    monkeypatch.delenv("NOTE_COS_FLOOR", raising=False)
    monkeypatch.delenv("LINK_COS_FLOOR", raising=False)
    f = tmp_path / "floors.json"
    f.write_text('{"_about": "x", "m@256": {"note": 0.4, "link": 0.6}}')
    monkeypatch.setattr(retrieval_port, "FLOORS_FILE", f)
    assert retrieval_port.floors("m@256") == (0.4, 0.6)
    assert retrieval_port.floors("other@1024") is None  # never measured: the word rule, not another model's numbers
    monkeypatch.setenv("NOTE_COS_FLOOR", "0.3")
    monkeypatch.setenv("LINK_COS_FLOOR", "0.5")
    assert retrieval_port.floors("other@1024") == (0.3, 0.5)


def test_the_shipped_floors_file_names_the_default_embedding_model():
    """The floors for the model .env.example ships, under the name kb stores (no provider route; 6.4, 1 Dec)."""
    import json
    import re

    table = json.loads(retrieval_port.FLOORS_FILE.read_text())
    env = (retrieval_port.FLOORS_FILE.parents[1] / ".env.example").read_text()
    model = re.search(r"^EMBEDDING_MODEL=(\S+)", env, re.MULTILINE).group(1)
    dims = re.search(r"^EMBEDDING_DIMENSIONS=(\d+)", env, re.MULTILINE).group(1)
    row = table[f"{model.rsplit('/', 1)[-1]}@{dims}"]
    assert 0 < row["note"] < 1 and 0 < row["link"] < 1 and "evals.retrieval_port" in row["measured"]


def test_memory_and_kb_name_the_embedding_model_the_same_way(monkeypatch):
    """R3 (1 Dec): one name for one model, so the turn's vector is reused for note search and both find the floors."""
    from kb import vectors as kbv

    from prototype.api import vectors
    from prototype.api.config import get_door_settings, get_memory_settings

    monkeypatch.setenv("EMBEDDING_MODEL", "openrouter/openai/text-embedding-3-large")
    monkeypatch.setenv("EMBEDDING_DIMENSIONS", "768")
    monkeypatch.setenv("LLM_FAKE", "")
    for f in (get_door_settings, get_memory_settings):
        getattr(f, "cache_clear", lambda: None)()
    assert vectors.model_key() == kbv.model_key() == "text-embedding-3-large@768"


def test_an_uncalibrated_model_uses_the_word_rule(monkeypatch):
    monkeypatch.setenv("RETRIEVAL", "kb")
    monkeypatch.setattr(retrieval_port, "_cosines", lambda ids, qv: ({i: 0.0 for i in ids}, "new@64"))
    monkeypatch.setattr(retrieval_port, "floors", lambda model: None)
    assert retrieval_port.passages(CS, "flip flop latch clock", 3)  # cosine 0 everywhere, but no floor applies
    assert retrieval_port.passages(CS, "zzqx flurbington", 3) == []  # and the word rule still refuses off-topic


def test_the_turn_vector_reaches_kb_only_when_the_model_keys_match(monkeypatch):
    from kb import vectors as kbv

    from prototype.api import vectors

    monkeypatch.setenv("RETRIEVAL", "kb")
    monkeypatch.setattr(kbv, "model_key", lambda *a: "m@4")
    monkeypatch.setattr(vectors, "model_key", lambda: "m@4")
    qv = retrieval_port.kb_qv([0.1, 0.2, 0.3, 0.4])
    assert qv[0] == "m@4" and qv[1].startswith("[")
    seen = {}

    def spy(graphs, text, **kw):
        seen.update(kw)
        return []

    monkeypatch.setattr(retrieve._kb, "passages", spy)
    retrieval_port.passages(CS, "flip flop latch clock", 3, qvec=[0.1, 0.2, 0.3, 0.4])
    assert seen["qv"] == qv  # kb reuses it: no second embedding call
    monkeypatch.setattr(vectors, "model_key", lambda: "other@4")
    assert retrieval_port.kb_qv([0.1, 0.2, 0.3, 0.4]) is None  # another model: kb embeds the question itself
    assert retrieval_port.kb_qv(None) is None


def test_ground_embeds_itself_unless_the_caller_says_words_only(monkeypatch):
    """T120-ALIGN: a turn vector from another model is not a reason for word match; ground() embeds the question
    (qv None). Only an explicit False (the turn's embedding timed out) or off the record means words only."""
    from kb import vectors as kbv

    from prototype.api import vectors

    monkeypatch.setenv("RETRIEVAL", "kb")
    monkeypatch.setattr(kbv, "model_key", lambda *a: "m@4")
    monkeypatch.setattr(vectors, "model_key", lambda: "other@4")
    seen = []
    monkeypatch.setattr(retrieval_port, "_kb_passages",
                        lambda graphs, text, k, budget, prefer, qv, *, off_record: seen.append((qv, off_record)) or [])
    for qvec, off in (([0.1, 0.2, 0.3, 0.4], False), (None, False), (False, False), ([0.1, 0.2, 0.3, 0.4], True)):
        retrieval_port.passages(CS, "flip flop latch clock", 3, qvec=qvec, off_record=off)
    assert seen == [(None, False), (None, False), (False, False), (False, True)]


def test_graph_and_notes_share_the_turn_vector(client, monkeypatch):
    from concurrent.futures import Future

    from kb import vectors as kbv

    from prototype.api import engine, professor, vectors

    w = engine.world()
    sid = client.get("/api/students").json()[0]["id"]
    message = "explain flip flop latch clock"
    vector = [0.1, 0.2, 0.3, 0.4]
    monkeypatch.setattr(kbv, "model_key", lambda *a: "m@4")
    monkeypatch.setattr(vectors, "model_key", lambda: "m@4")
    calls = []

    def embed(sid, text):
        calls.append(("embed", text))
        return vector, "hybrid"

    def no_kb_embedding(*args):
        calls.append(("unexpected_embed", args))
        raise AssertionError("the turn already has a vector")

    def find_skill(graphs, text, qv=None):
        calls.append(("graph", qv))
        return None

    def passages(graphs, text, *, skills, k, qv):
        calls.append(("notes", qv))
        assert k == 10
        return []

    future = Future()
    future.set_result(embed(sid, message))
    t = professor.Turn(sid=sid, session="s", text=message, qfut=future, facts={"asked_topic": message})
    qv = retrieval_port.kb_qv(vector)
    monkeypatch.setattr(professor, "find_topic", lambda *a: None)
    monkeypatch.setattr(retrieve._kb, "find_skill", find_skill)
    monkeypatch.setattr(retrieve._kb, "find_nodes", lambda *a, **kw: {"words": [], "vec": [], "hits": []})
    monkeypatch.setattr(retrieve._kb, "passages", passages)
    monkeypatch.setattr(kbv, "query_vector", no_kb_embedding)
    monkeypatch.setattr(retrieval_port, "_off_topic", lambda *a: False)

    professor._asked_topic(w, t)
    retrieval_port.passages(CS, message, 3, qvec=professor.turn_qvec(t))
    assert calls == [("embed", message), ("graph", qv), ("notes", qv)]


def test_econ_is_a_graph_on_common_and_an_economics_programme_reads_it():
    assert "econ" in retrieve.GRAPHS and retrieve.visible("econ") == ("econ", "common")
    assert retrieve.programme_graph("BS in Economics") == "econ"
    assert retrieve.programme_graph("Electronics and Communication") == "cs"  # not a bare "EC"
    assert retrieve.programme_graph("Mechanical") == "me"


def test_econ_passages_stay_in_econ_and_common(monkeypatch):
    monkeypatch.setenv("RETRIEVAL", "kb")
    if _one("SELECT 1 AS x FROM kg_nodes WHERE graph = 'econ' LIMIT 1") is None:
        pytest.skip("econ graph not loaded")
    ps = retrieval_port.passages({"programme": "BS in Economics", "goal_id": None}, "supply and demand elasticity", 3)
    assert ps and all(p["graph"] in ("econ", "common") for p in ps)


def test_the_practice_page_explain_searches_through_the_port(client, monkeypatch):
    """A main-line turn on Practise that names the open topic (a dock thread; board threads go to aside(), which already
    searches through the port): the notes come from retrieval_port, floored and cited by page, with the turn's
    vector, and the Kind A lookup only when nothing clears the floor."""
    from prototype.api import engine, professor

    w = engine.world()
    tid = next(t for t in w.kg.micro if len(t.replace("_", " ")) >= 6)
    sid = client.get("/api/students").json()[0]["id"]
    calls = []
    marker = {"id": "n_marker", "text": "MARKER note text", "note_id": "n_marker", "graph": "cs", "pages": [3],
              "rank": 1.0, "sources": [{"kind": "note", "label": "CSX01 notes · p. 3", "url": None, "recorded": True}]}

    def spy(student, text, k=5, budget_tokens=None, qvec=None, prefer=None):
        calls.append({"k": k, "qvec": qvec})
        return [marker]

    monkeypatch.setattr(retrieval_port, "passages", spy)
    t = professor.Turn(sid=sid, session="s", text=f"explain {tid.replace('_', ' ')}", screen="practise", topic=tid,
                       intent="explain_topic", qvec=[0.5, 0.5])
    professor.handle(w, t)
    assert calls == [{"k": 3, "qvec": [0.5, 0.5]}]
    assert t.facts["notes"] == ["MARKER note text"] and t.sources == marker["sources"]

    monkeypatch.setattr(retrieval_port, "passages", lambda *a, **k: [])  # nothing clears the floor: Kind A stands in
    t = professor.Turn(sid=sid, session="s", text=f"explain {tid.replace('_', ' ')}", screen="practise", topic=tid,
                       intent="explain_topic")
    professor.handle(w, t)
    assert "MARKER note text" not in t.facts.get("notes", [])


# ---------------- RERANK=llm: off by default, checked by code, kb's order on any failure ----------------

class _FakeRerankLLM:
    def __init__(self, answer=None, boom=False):
        import types

        self.ds = types.SimpleNamespace(llm_fake=False)
        self.answer, self.boom, self.calls, self.fallbacks = answer, boom, [], []

    def json(self, kind, *, system, user, schema, name):
        import json

        self.calls.append(json.loads(user))
        if self.boom:
            raise TimeoutError("slow provider")
        return json.dumps({"order": self.answer})

    def note_fallback(self, kind, why):
        self.fallbacks.append((kind, why))


def _rows(n, link_at=()):
    return [{"id": f"r{i}", "kind": "resource" if i in link_at else "note", "text": f"text {i}", "pages": [],
             "name": f"name {i}", "rank": 1.0, "graph": "cs", "sources": []} for i in range(n)]


def test_rerank_repairs_the_models_order(monkeypatch):
    from prototype.api import llm

    fake = _FakeRerankLLM(["C3", "C99", "C3", "C1"])
    monkeypatch.setattr(llm, "get_llm", lambda: fake)
    rows = _rows(12)
    out = retrieval_port.rerank("q", rows, {})
    assert [r["id"] for r in out][:3] == ["r2", "r0", "r1"]  # unknown and repeated ids dropped, the rest in kb order
    assert sorted(r["id"] for r in out) == sorted(r["id"] for r in rows)  # never adds or loses a passage
    assert len(fake.calls[0]["passages"]) == retrieval_port.RERANK_MAX  # only the head is sent
    assert all(len(p["text"]) <= retrieval_port.RERANK_SNIPPET for p in fake.calls[0]["passages"])
    assert all(p["id"].startswith("C") for p in fake.calls[0]["passages"])  # short ids, not the graph's


def test_rerank_failure_keeps_kb_order(monkeypatch):
    from prototype.api import llm

    fake = _FakeRerankLLM(boom=True)
    monkeypatch.setattr(llm, "get_llm", lambda: fake)
    rows = _rows(5)
    assert retrieval_port.rerank("q", rows, {}) == rows and fake.fallbacks == [("rerank", "TimeoutError")]
    fake = _FakeRerankLLM([])
    monkeypatch.setattr(llm, "get_llm", lambda: fake)
    assert retrieval_port.rerank("q", rows, {}) == rows and fake.fallbacks == [("rerank", "no valid ids")]


def test_rerank_is_off_by_default_and_keeps_notes_first(monkeypatch):
    from prototype.api import llm

    monkeypatch.setenv("RETRIEVAL", "kb")
    monkeypatch.delenv("RERANK", raising=False)
    fake = _FakeRerankLLM(["C1", "C2", "C3", "C4", "C5", "C6"])
    monkeypatch.setattr(llm, "get_llm", lambda: fake)
    rows = _rows(6, link_at=(0, 1))
    monkeypatch.setattr(retrieve._kb, "passages", lambda *a, **k: [dict(r) for r in rows])
    monkeypatch.setattr(retrieval_port, "_cosines", lambda ids, qv: None)
    monkeypatch.setattr(retrieval_port, "_off_topic", lambda graphs, text: False)
    retrieval_port.passages(CS, "anything at all", 3)
    assert fake.calls == []  # flag off: no model call
    monkeypatch.setenv("RERANK", "llm")
    ps = retrieval_port.passages(CS, "anything at all", 3)
    assert len(fake.calls) == 1 and [p["id"] for p in ps] == ["r2", "r3", "r4"]  # the model put links first; notes win


def test_compose_leaves_the_measured_floors_alone():
    """compose.yaml once defaulted the floors to 0.33 / 0.48, which beat retrieval_floors.json inside the container
    while the eval (run on the host) used the file. An override may be passed, never a number by default."""
    import re

    compose = (retrieval_port.FLOORS_FILE.parents[1] / "compose.yaml").read_text()
    for var in ("NOTE_COS_FLOOR", "LINK_COS_FLOOR"):
        m = re.search(rf"^\s+{var}:\s*\$\{{{var}:-(.*?)\}}\s*$", compose, re.MULTILINE)
        assert m and m.group(1) == "", f"{var} must pass through empty"
    assert re.search(r"^\s+RERANK:\s*\$\{RERANK:-off\}", compose, re.MULTILINE)
