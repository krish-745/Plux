"""Resource recommendations wired into CoreLoop, the HTTP routes and real Postgres.

MemoryStore + MemoryCatalogue run the whole path without a database. The Postgres tests read the kg_* tables
(read only) through PgCatalogue, in their own throwaway schema, and skip when no database is reachable.
"""

import os
import uuid
from datetime import UTC, datetime, timedelta

import pytest

psycopg = pytest.importorskip("psycopg")

from experiments.core_loop_final import resources as res  # noqa: E402
from experiments.core_loop_final.catalogue import MemoryCatalogue, PgCatalogue, prerequisites  # noqa: E402
from experiments.core_loop_final.core import AnswerEvent, Item, SkillState  # noqa: E402
from experiments.core_loop_final.engine import CoreLoop  # noqa: E402
from experiments.core_loop_final.resources import Resource, ResourceEvent  # noqa: E402
from experiments.core_loop_final.store import MemoryStore, PgStore, connect  # noqa: E402

URL = os.environ.get("CORE_LOOP_TEST_DB") or os.environ.get("DATABASE_URL") or "postgresql://funda:funda@127.0.0.1:5434/funda"
T0 = datetime(2026, 12, 1, 9, tzinfo=UTC)
SKILL = "s"
LEARNER = "L"


def bank():
    return [Item(f"p{i}", SKILL, f"f{i % 4}", "numeric", None, 1 + i % 10) for i in range(12)]


def resources():
    return [
        Resource("n1", SKILL, "Note one", None, "institute", "note", 0.5, None, section="pp. 1-3"),
        Resource("v1", SKILL, "Video one", "https://example.org/v1", "external", "video", 1.0, 4.0),
        Resource("t1", SKILL, "Long teach", "https://example.org/t1", "external", "teach", 0.8, 30.0),
    ]


def loop_with_catalogue(store=None, **kw):
    loop = CoreLoop(store or MemoryStore(), catalogue=MemoryCatalogue(resources()), **kw)
    loop.register_items(bank())
    return loop


def miss(loop, n, at=T0):
    out = None
    for i in range(n):
        out = loop.record_answer(AnswerEvent(f"m{i}", LEARNER, SKILL, f"p{i}", at + timedelta(minutes=i),
                                             "practice", False, False, active_ms=20000))
    return out


# ---------------------------------------------------------------------------------------- memory end to end
def test_new_learner_gets_primer_resources_with_titles():
    loop = loop_with_catalogue()
    recs = loop.recommend(LEARNER, SKILL, T0)
    assert recs and all(r["trigger"] == res.PRIMER for r in recs)
    assert recs[0]["title"] and recs[0]["for_skill"] == SKILL
    assert recs[0]["resource_id"] == "n1"  # institute note first


def test_two_misses_in_three_gives_scaffold():
    loop = loop_with_catalogue()
    out = miss(loop, 2)
    assert out["resources"] and out["resources"][0]["trigger"] == res.SCAFFOLD
    assert loop.recommend(LEARNER, SKILL, T0 + timedelta(hours=1))[0]["trigger"] == res.SCAFFOLD


def test_dismissed_resource_is_not_shown_again():
    loop = loop_with_catalogue()
    first = loop.recommend(LEARNER, SKILL, T0)[0]
    assert loop.log_resource_action(ResourceEvent("d1", LEARNER, SKILL, first["resource_id"], first["trigger"],
                                                  "dismissed", T0))
    later = loop.recommend(LEARNER, SKILL, T0 + timedelta(days=1))
    assert first["resource_id"] not in [r["resource_id"] for r in later]


def test_locked_during_confirm_even_on_request():
    store = MemoryStore()
    loop = loop_with_catalogue(store)
    for pending in ("confirm", "review_confirm"):
        store.save_skill(SkillState(LEARNER, SKILL, status="practising", pending=pending, seen={"p0": 1}), None)
        assert loop.recommend(LEARNER, SKILL, T0) == []
        assert loop.recommend(LEARNER, SKILL, T0, on_request=True) == []


def test_proven_skips_unless_on_request():
    store = MemoryStore()
    loop = loop_with_catalogue(store)
    store.save_skill(SkillState(LEARNER, SKILL, status="proven", seen={"p0": 1}), None)
    assert loop.recommend(LEARNER, SKILL, T0) == []
    asked = loop.recommend(LEARNER, SKILL, T0, on_request=True)
    assert asked and asked[0]["trigger"] == res.ON_REQUEST


def test_shown_logging_is_idempotent_within_a_day():
    store = MemoryStore()
    loop = loop_with_catalogue(store)
    loop.recommend(LEARNER, SKILL, T0)
    once = len(store.resource_events(LEARNER))
    assert once > 0
    loop.recommend(LEARNER, SKILL, T0 + timedelta(hours=2))  # same day
    assert len(store.resource_events(LEARNER)) == once
    loop.recommend(LEARNER, SKILL, T0 + timedelta(days=1))  # next day: shown again
    assert len(store.resource_events(LEARNER)) == 2 * once


def test_record_answer_includes_resources_key():
    loop = loop_with_catalogue()
    out = loop.record_answer(AnswerEvent("a1", LEARNER, SKILL, "p0", T0, "practice", True, True, active_ms=20000))
    assert isinstance(out["resources"], list)
    dup = loop.record_answer(AnswerEvent("a1", LEARNER, SKILL, "p0", T0, "practice", True, True, active_ms=20000))
    assert dup["duplicate"] is True and isinstance(dup["resources"], list)


def test_log_resource_action_rejects_shown():
    loop = loop_with_catalogue()
    with pytest.raises(ValueError):
        loop.log_resource_action(ResourceEvent("x", LEARNER, SKILL, "n1", res.PRIMER, "shown", T0))


def test_prereq_fn_and_explicit_prerequisites_are_passed_through():
    store = MemoryStore()
    calls = []
    loop = CoreLoop(store, catalogue=MemoryCatalogue(resources() + [
        Resource("pn", "pre", "Prereq note", None, "institute", "note", 0.5, None)]),
        prereq_fn=lambda s: calls.append(s) or ["pre"])
    loop.recommend(LEARNER, SKILL, T0)
    assert calls == [SKILL]
    explicit = loop.recommend(LEARNER, SKILL, T0, prerequisites=[])
    assert all(r["for_skill"] == SKILL for r in explicit)


# ---------------------------------------------------------------------------------------- no catalogue
def test_no_catalogue_returns_nothing_and_record_answer_still_works():
    loop = CoreLoop(MemoryStore())
    loop.register_items(bank())
    assert loop.recommend(LEARNER, SKILL, T0) == []
    out = miss(loop, 2)
    assert out["resources"] == [] and out["status"] == "practising"


# ---------------------------------------------------------------------------------------- real Postgres
@pytest.fixture
def pg():
    try:
        conn = connect(URL)
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"no Postgres at {URL.split('@')[-1]}: {exc}")
    schema = f"clres_{uuid.uuid4().hex[:10]}"
    conn.execute(f"CREATE SCHEMA {schema}")
    conn.execute(f"SET search_path TO {schema}, public")  # kg_* live in public; our tables go in the schema
    conn.commit()
    store = PgStore(conn)
    store.migrate()
    try:
        yield conn, store
    finally:
        conn.rollback()
        conn.execute(f"DROP SCHEMA {schema} CASCADE")
        conn.commit()
        conn.close()


def pick_skill_with_note(conn):
    """A skill with an institute note and an external resource with a url (read only)."""
    from psycopg.rows import tuple_row

    try:
        with conn.cursor(row_factory=tuple_row) as cur:
            cur.execute("""
                SELECT m.skill FROM kg_skill_material m
                WHERE m.type = 'covers' AND EXISTS (SELECT 1 FROM kg_notes n WHERE n.id = m.item)
                  AND EXISTS (SELECT 1 FROM kg_skill_material m2 JOIN kg_resources r ON r.id = m2.item
                              WHERE m2.type = 'covers' AND m2.skill = m.skill AND r.url IS NOT NULL)
                ORDER BY m.skill LIMIT 1""")
            row = cur.fetchone()
    except psycopg.Error as exc:
        pytest.skip(f"kg tables not readable: {exc}")
    if row is None:
        pytest.skip("no skill with both a note and an external resource")
    return row[0]


def test_pg_catalogue_recommends_real_resources(pg):
    conn, store = pg
    skill = pick_skill_with_note(conn)
    got = PgCatalogue(conn).for_skills([skill])[skill]
    assert got and any(r.source == "institute" for r in got)
    loop = CoreLoop(store, catalogue=PgCatalogue(conn), prereq_fn=lambda s: prerequisites(conn, s))
    recs = loop.recommend("pg-learner", skill, T0)
    assert recs and all(r["title"] for r in recs)
    assert store.resource_events("pg-learner", [skill])  # the shown events were written
    assert isinstance(prerequisites(conn, skill), list)


# ---------------------------------------------------------------------------------------- HTTP
@pytest.fixture
def client(monkeypatch):
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from experiments.core_loop_final.router import router

    try:
        conn = connect(URL)
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"no Postgres: {exc}")
    schema = f"clrres_{uuid.uuid4().hex[:10]}"
    conn.execute(f"CREATE SCHEMA {schema}")
    conn.execute(f"SET search_path TO {schema}, public")
    conn.commit()
    PgStore(conn).migrate()
    sep = "&" if "?" in URL else "?"
    monkeypatch.setenv("DATABASE_URL", f"{URL}{sep}options=-csearch_path%3D{schema}%2Cpublic")
    app = FastAPI()
    app.include_router(router)
    try:
        yield TestClient(app), conn
    finally:
        conn.rollback()
        conn.execute(f"DROP SCHEMA {schema} CASCADE")
        conn.commit()
        conn.close()


def test_router_resources_and_resource_event(client):
    api, conn = client
    skill = pick_skill_with_note(conn)
    base = "/api/core-loop"
    recs = api.get(f"{base}/R/resources", params={"skill_id": skill}).json()
    assert recs and recs[0]["title"] and recs[0]["trigger"] == res.PRIMER

    nxt = api.get(f"{base}/R/next", params={"skill_id": skill}).json()
    assert "resources" in nxt and nxt["resources"]

    body = {"learner_id": "R", "skill_id": skill, "resource_id": recs[0]["resource_id"],
            "trigger": res.PRIMER, "action": "dismissed", "event_id": "http-dismiss-1"}
    first = api.post(f"{base}/resource-event", json=body)
    assert first.status_code == 200 and first.json()["logged"] is True
    assert api.post(f"{base}/resource-event", json=body).json()["logged"] is False

    shown_ids = [r["resource_id"] for r in api.get(f"{base}/R/resources", params={"skill_id": skill}).json()]
    assert recs[0]["resource_id"] not in shown_ids

    assert api.post(f"{base}/resource-event", json=dict(body, action="shown")).status_code == 422
    assert api.post(f"{base}/resource-event", json=dict(body, trigger="bogus", event_id="x")).status_code == 422
