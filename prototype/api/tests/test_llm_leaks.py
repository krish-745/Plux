"""The audit's leaks (1 Dec, §5): what reaches the provider, and failures that used to pass without a trace.

Most tests need no database (a stand-in replaces litellm.completion). The ones that read the graph, the students or
p1_degraded take the `client` fixture, like every contract test."""

from __future__ import annotations

import json
import threading
import time
from types import SimpleNamespace

import pytest

from prototype.api import degraded
from prototype.api.modeldoor import redact
from prototype.api.tests.test_door import Recorder, response, settings, store  # noqa: F401  (fixtures)

# test strings built from parts, so the anonymity check never sees a real-looking address or roll number in the repo
EMAIL = "asha.r" + "@" + "example.org"
PHONE = "98765" + " " + "43210"
ROLL = "21" + "CS" + "10042"
KEY = "sk-" + "abcd" * 6


@pytest.fixture(autouse=True)
def _fresh_counts():
    degraded.reset_memory()
    yield
    degraded.reset_memory()


# ---------------------------------------------------------------- the filter itself

def test_redact_removes_contact_details_roll_numbers_names_and_keys():
    s = f"I'm {ROLL}, my name is Asha Rao, mail {EMAIL} or call +91 {PHONE}; key {KEY}"
    out, hits = redact.text(s)
    for leak in (EMAIL, PHONE, ROLL, KEY, "Asha Rao"):
        assert leak not in out
    assert hits == {"email": 1, "phone": 1, "roll number": 1, "key": 1, "name": 1}
    assert "my name is [name removed]" in out


@pytest.mark.parametrize("keep", [
    "CSX06", "MEX23", "q_csx06_ese2025_7618c3_1", "n_CSX06_a1b2c3_d4e5f6a7", "2026-12-01", "12Dec2026",
    "CGPA 7.8, 40 hours a week, semester 5 of 8", "goal_software_engineer", "text-embedding-3-large@768",
    "Dijkstra's algorithm in O(E log V)", "B.Tech Computer Science and Engineering, year 3", "1764587000",
])
def test_redact_leaves_our_own_data_alone(keep):
    assert redact.text(keep) == (keep, {})


def test_redact_leaves_every_graph_id_and_name_alone(client):
    """No false positives on our own data: a changed fact would make the sentence check reject good replies."""
    from prototype.api import db

    changed = []
    with db.cursor() as cur:
        for sql in ("SELECT id AS x FROM kg_nodes", "SELECT name AS x FROM kg_courses", "SELECT name AS x FROM kg_topics",
                    "SELECT name AS x FROM kg_skills", "SELECT unnest(aliases) AS x FROM kg_skills"):
            cur.execute(sql)
            changed += [r["x"] for r in cur.fetchall() if r["x"] and redact.text(r["x"])[0] != r["x"]]
    assert changed == [], changed[:20]


def test_redact_leaves_the_student_cards_alone(client):
    from prototype.api.engine import world

    w = world()
    changed = [sid for sid in w.student_ids
               if redact.text(json.dumps(w.store.profile(sid).model_dump(mode="json"), default=str))[1]]
    assert changed == []


# ---------------------------------------------------------------- the door: nothing personal reaches the provider

def _sent(rec: Recorder) -> str:
    return json.dumps([c.get("messages") for c in rec.calls], default=str)


def test_no_contact_detail_reaches_the_provider_on_any_path(settings, store, monkeypatch):  # noqa: F811
    from prototype.api.modeldoor.door import ModelDoor

    from dataclasses import replace

    rec = Recorder()
    door = ModelDoor(replace(settings, llm_daily_cap=100), store, completion_fn=rec)  # the fixture's cap is 3
    memory = f"Memory: the student's email is {EMAIL}."
    msgs = [{"role": "system", "content": [{"type": "text", "text": "You are the Professor. " + memory}]},
            {"role": "user", "content": f"earlier I said call me on {PHONE}"},
            {"role": "assistant", "content": "Noted."},
            {"role": "user", "content": f"my roll is {ROLL}, what's next?"}]
    door.complete_text(call_type="explain", system=memory, user=f"call {PHONE}", use_cache=False)
    door.complete_json(call_type="reply", system="s", user=f"mail {EMAIL}", schema={"type": "object"}, name="x",
                       use_cache=False)
    door.complete_messages(call_type="chat_summarize", messages=msgs, use_cache=False)
    door.complete_tools(call_type="turn", messages=msgs, tools=[], use_cache=False)
    sc = door.stream_messages(call_type="side_question", messages=msgs, use_cache=False)
    list(sc)
    sent = _sent(rec)
    assert len(rec.calls) == 5
    for leak in (EMAIL, PHONE, ROLL):
        assert leak not in sent
    assert "[email removed]" in sent and "[phone removed]" in sent and "[roll number removed]" in sent
    logged = json.dumps(store.recent_calls(10), default=str)  # the lab shows what was sent, not what was typed
    for leak in (EMAIL, PHONE, ROLL):
        assert leak not in logged
    assert {"email", "phone", "roll number"} <= {d["reason"] for d in degraded.summary() if d["kind"] == "redacted"}


def test_embeddings_are_redacted_too(settings, store, monkeypatch):  # noqa: F811
    import litellm

    from prototype.api.modeldoor.door import ModelDoor

    seen = []

    def fake_embedding(**kw):
        seen.extend(kw["input"])
        return SimpleNamespace(data=[{"embedding": [0.1, 0.2, 0.3]} for _ in kw["input"]], usage=None)

    monkeypatch.setattr(litellm, "embedding", fake_embedding)
    monkeypatch.setenv("EMBEDDING_MODEL", "openrouter/test/embed")
    monkeypatch.setenv("EMBEDDING_DIMENSIONS", "3")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")  # T008: with no key the door makes no call at all
    from prototype.api import config
    if hasattr(config.get_memory_settings, "cache_clear"):
        config.get_memory_settings.cache_clear()
    door = ModelDoor(settings, store)
    door.embed([f"reach me at {EMAIL}"])
    assert seen and EMAIL not in seen[0]


# ---------------------------------------------------------------- failures that used to be silent

def test_degraded_counts_are_written_once_per_interval(client):
    from prototype.api import db

    for _ in range(100):
        degraded.note("retrieval", "test_burst")
    assert degraded.flush() == 1
    with db.cursor() as cur:
        cur.execute("SELECT n FROM p1_degraded WHERE reason = 'test_burst'")
        assert [r["n"] for r in cur.fetchall()] == [100]
        cur.execute("DELETE FROM p1_degraded WHERE reason = 'test_burst'")


def test_a_kb_search_failure_is_recorded(client, monkeypatch):
    from prototype.api import retrieval_port
    from prototype.api.engine import world

    def boom(*a, **k):
        raise RuntimeError("kb down")

    monkeypatch.setattr(retrieval_port, "_kb_passages", boom)
    retrieval_port.passages(world().profile("S028"), "what is a deadlock", 3)
    assert ("retrieval", "kb_error:RuntimeError") in {(d["kind"], d["reason"]) for d in degraded.summary()}


def test_a_search_without_a_floor_is_recorded(client, monkeypatch):
    from prototype.api import retrieval_port
    from prototype.api.engine import world

    monkeypatch.setattr(retrieval_port, "floors", lambda model: None)
    monkeypatch.setattr(retrieval_port, "_cosines", lambda ids, qv: ({}, "some-model@768"))  # (ids, query vector) since ae6fbd88
    retrieval_port.passages(world().profile("S028"), "what is recursion", 3)
    assert ("retrieval", "no_floor:some-model@768") in {(d["kind"], d["reason"]) for d in degraded.summary()}


def test_a_job_that_fails_for_good_is_recorded(client):
    from prototype.api import db, jobs

    @jobs.handler("test_always_fails")
    def _bad(key, payload):
        raise ValueError("nope")

    jobs.enqueue("test_always_fails", "k1")
    for _ in range(len(jobs.RETRY_DELAYS_S) + 1):
        jobs.run_pending(ignore_delay=True)
    assert ("job", "failed:test_always_fails") in {(d["kind"], d["reason"]) for d in degraded.summary()}
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_jobs WHERE kind = 'test_always_fails'")
    jobs.HANDLERS.pop("test_always_fails", None)


def test_dropped_memory_candidates_are_recorded(client, monkeypatch):
    from prototype.api import context, memory_store

    monkeypatch.setattr(memory_store, "from_summary", lambda *a: (_ for _ in ()).throw(RuntimeError("x")))
    context.on_memory_candidates({"student_id": "S028", "id": "t"}, [], [])
    assert ("memory", "candidates_dropped:RuntimeError") in {(d["kind"], d["reason"]) for d in degraded.summary()}


def test_model_slots_fall_back_to_a_local_limit_when_the_database_is_down(monkeypatch):
    from prototype.api.modeldoor import slots

    monkeypatch.setenv("LLM_CONCURRENCY", "1")
    monkeypatch.setenv("LLM_QUEUE_WAIT_MS", "200")
    monkeypatch.setattr(slots, "_conn", lambda: (_ for _ in ()).throw(OSError("db down")))
    slots._reset_local()
    held, release = threading.Event(), threading.Event()

    def hold():
        with slots.slot():
            held.set()
            release.wait(5)

    t = threading.Thread(target=hold)
    t.start()
    held.wait(5)
    try:
        with pytest.raises(slots.Busy):  # before: no limit at all while the database was down
            with slots.slot():
                pass
    finally:
        release.set()
        t.join()
    assert ("slots", "local_limit:OSError") in {(d["kind"], d["reason"]) for d in degraded.summary()}


def test_a_down_database_is_not_retried_on_every_call(monkeypatch):
    from prototype.api.modeldoor import slots

    calls = []

    def down():
        calls.append(1)
        raise OSError("db down")

    monkeypatch.setenv("LLM_CONCURRENCY", "4")
    monkeypatch.setattr(slots, "_conn", down)
    slots._reset_local()
    for _ in range(5):
        with slots.slot():
            pass
    assert len(calls) == 1  # one 3 s connect attempt, then the local limit until the retry window passes


def test_a_dropped_parameter_is_recorded(settings, store, monkeypatch):  # noqa: F811
    import litellm

    from prototype.api.modeldoor.door import ModelDoor

    from prototype.api.modeldoor import door as door_mod

    monkeypatch.setattr(litellm, "get_supported_openai_params", lambda **kw: ["max_tokens", "messages", "tools"])
    door_mod._checked.clear()
    door = ModelDoor(settings, store, completion_fn=Recorder())
    door.complete_text(call_type="route", system="s", user="u", use_cache=False)  # effort 'low' is sent
    assert ("params", f"dropped:reasoning_effort:{settings.llm_model}") in \
        {(d["kind"], d["reason"]) for d in degraded.summary()}


def test_an_unknown_cost_is_counted(settings, store):  # noqa: F811
    from prototype.api.modeldoor.door import ModelDoor

    rec = Recorder(response(cost=None))
    rec.replies[0]._hidden_params = {}
    door = ModelDoor(settings, store, completion_fn=rec)
    r = door.complete_text(call_type="route", system="s", user="u", use_cache=False)
    assert r.ok and r.cost_usd is None  # never a made-up price
    assert ("cost", f"unknown:{settings.llm_model}") in {(d["kind"], d["reason"]) for d in degraded.summary()}


def _memory_settings_fresh():
    from prototype.api import config
    if hasattr(config.get_memory_settings, "cache_clear"):
        config.get_memory_settings.cache_clear()


def test_an_embedding_of_the_wrong_size_is_refused(settings, store, monkeypatch):  # noqa: F811
    import litellm

    from prototype.api.modeldoor.door import ModelDoor

    monkeypatch.setattr(litellm, "embedding", lambda **kw: SimpleNamespace(
        data=[{"embedding": [0.1] * 10} for _ in kw["input"]], usage=None))
    monkeypatch.setenv("EMBEDDING_MODEL", "openrouter/test/embed")
    monkeypatch.setenv("EMBEDDING_DIMENSIONS", "64")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")  # T008: with no key the door makes no call at all
    _memory_settings_fresh()
    assert ModelDoor(settings, store).embed(["anything"]) is None  # never stored under @64
    assert ("embedding", "wrong_size:10!=64") in {(d["kind"], d["reason"]) for d in degraded.summary()}
    _memory_settings_fresh()


def test_kb_embeddings_go_through_the_model_door(monkeypatch):
    from kb import vectors

    from prototype.api import llm, retrieve
    from prototype.api.modeldoor.door import EmbedResult

    asked = []

    def door_embed(texts, **kw):
        asked.append((texts, kw))
        return EmbedResult([[0.5, 0.5] for _ in texts], "m@2") if texts != ["fail"] else None

    fake_llm = SimpleNamespace(ds=SimpleNamespace(llm_fake=False), door=SimpleNamespace(embed=door_embed))
    monkeypatch.setattr(llm, "get_llm", lambda: fake_llm)
    rows = retrieve.door_embedder("kb_rows", 60.0, vectors.MAX_CHARS)
    assert rows(["a long graph row"]) == [[0.5, 0.5]]
    assert asked[-1][1]["max_chars"] == vectors.MAX_CHARS  # not the door's 2,000-character default
    with pytest.raises(RuntimeError):  # nothing comes back: kb must store nothing
        rows(["fail"])
    monkeypatch.setattr(vectors, "door_embed", retrieve.door_embedder("kb_query", 1.0, 2000))
    vectors._query_vector.cache_clear()
    assert vectors._query_vector("m@2", "what is a deadlock")
    assert asked[-1][0] == ["what is a deadlock"] and asked[-1][1]["call_type"] == "kb_query"
    vectors._query_vector.cache_clear()


def test_no_door_means_kb_calls_litellm_itself_and_says_so(monkeypatch):
    from prototype.api import llm, retrieve

    monkeypatch.setattr(llm, "get_llm", lambda: None)
    assert retrieve.door_embedder("kb_rows", 60.0, 24000) is None


def test_the_status_page_shows_what_was_degraded(client):
    degraded.note("retrieval", "status_check")
    out = client.get("/api/admin/status").json()
    assert any(d["reason"] == "status_check" for d in out["degraded"])
