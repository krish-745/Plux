from contextlib import contextmanager
from types import SimpleNamespace

import pytest
from psycopg import sql
from psycopg.rows import dict_row

from prototype.api.engine2 import events_v2, shadow, store
from prototype.api.tests.conftest import client  # noqa: F401

from .conftest import isolated_db

SID = "S026"


def _submit(client):
    client.post("/api/admin/reset").raise_for_status()
    topic = client.get(f"/api/students/{SID}/today").json()["step"]["topic"]
    questions = client.get(f"/api/students/{SID}/blocks/{topic}").json()["questions"]
    answers = [{"item_id": q["item_id"], "response": [0] if q["format"] == "msq" else 0, "seconds": 30}
               for q in questions if q["gradable"]]
    assert answers
    return client.post(f"/api/students/{SID}/blocks/{topic}/answers", json={"answers": answers})


def test_shadow_verdict_written_and_live_rule_unchanged(client, monkeypatch, caplog):
    monkeypatch.setenv("ENGINE2_SHADOW", "0")
    baseline = _submit(client)
    assert baseline.status_code == 200

    monkeypatch.setenv("ENGINE2_SHADOW", "1")
    assert _submit(client).content == baseline.content
    shadow.flush()
    with shadow.connect() as conn:
        rules = conn.execute(
            """SELECT DISTINCT rule FROM p2_shadow_verdicts WHERE student_id = %s""", (SID,),
        ).fetchall()
    assert set(rules) == {("v1",), ("v2",)}

    def bad_hook(*args):
        raise RuntimeError("synthetic shadow failure")

    monkeypatch.setattr(shadow, "record_submit", bad_hook)
    assert _submit(client).content == baseline.content
    shadow.flush()
    assert "shadow submit failed" in caplog.text


@pytest.mark.parametrize("flag", [None, "0"])
def test_shadow_hook_off(client, monkeypatch, flag):
    if flag is None:
        monkeypatch.delenv("ENGINE2_SHADOW", raising=False)
    else:
        monkeypatch.setenv("ENGINE2_SHADOW", flag)
    called = []
    monkeypatch.setattr(shadow, "record_submit_async", lambda *args: called.append(1))
    assert _submit(client).status_code == 200
    assert called == []


def test_the_request_does_not_wait_for_the_shadow_run(client, monkeypatch):
    import threading

    gate = threading.Event()
    done = []
    monkeypatch.setenv("ENGINE2_SHADOW", "1")
    monkeypatch.setattr(shadow, "record_submit", lambda *args: (gate.wait(10), done.append(1)))
    assert _submit(client).status_code == 200  # returned while the worker is still blocked
    assert done == []
    gate.set()
    shadow.flush()
    assert done == [1]


def _p2_counts(conn):
    tables = conn.execute("SELECT tablename FROM pg_tables WHERE schemaname = current_schema() "
                          "AND left(tablename, 3) = 'p2_' ORDER BY tablename").fetchall()
    return {name: conn.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(name))).fetchone()[0]
            for (name,) in tables}


def test_queued_shadow_cannot_consume_evidence_after_reset(client, monkeypatch):
    pending = []
    record_submit = shadow.record_submit
    monkeypatch.setattr(shadow, "record_submit", lambda *args: pending.append(args))
    monkeypatch.setenv("ENGINE2_SHADOW", "1")
    _submit(client).raise_for_status()
    shadow.flush()
    assert len(pending) == 1

    monkeypatch.setenv("ENGINE2_SHADOW", "0")
    _submit(client).raise_for_status()  # reset and repeat the same answers with reused live event IDs
    monkeypatch.setattr(shadow, "connect", lambda: pytest.fail("stale job tried to write shadow rows"))
    record_submit(*pending[0])


@pytest.mark.parametrize("flag", ["0", "1"])
def test_shadow_submit_table_counts(client, monkeypatch, flag):
    # Put only the two Engine2 connections in the isolated schema. The live HTTP handler still uses its usual DB.
    original_connect = shadow.connect
    with isolated_db() as conn:
        schema = sql.Identifier(conn.execute("SELECT current_schema()").fetchone()[0])
        store.migrate(conn)
        conn.execute(events_v2.SCHEMA)
        assert all(count == 0 for count in _p2_counts(conn).values())

        def connect():
            scoped = original_connect()
            scoped.execute(sql.SQL("SET search_path TO {}, public").format(schema))
            return scoped

        @contextmanager
        def cursor():
            with connect() as scoped, scoped.cursor(row_factory=dict_row) as cur:
                yield cur

        monkeypatch.setattr(shadow, "connect", connect)
        monkeypatch.setattr(events_v2, "db", SimpleNamespace(cursor=cursor))
        monkeypatch.setattr(events_v2, "_ready", False)
        monkeypatch.setenv("ENGINE2_SHADOW", flag)
        response = _submit(client)
        shadow.flush()
        response.raise_for_status()
        counts = _p2_counts(conn)
        print(f"ENGINE2_SHADOW={flag} {counts}")
        assert counts.pop("p2_attempt_events") == len(response.json()["results"]) > 0
        if flag == "0":
            assert all(count == 0 for count in counts.values())
        else:
            assert counts["p2_answer_log"] > 0
            assert counts["p2_shadow_verdicts"] > 0


def test_the_topic_prior_matches_the_full_prior_table(client):
    from prototype.api.engine import world

    w = world()
    profile = w.profile(SID)
    full = w.store.priors(profile)
    for topic in sorted(full)[:40]:
        assert shadow._topic_prior(w.store, profile, topic) == full[topic], topic


def test_a_second_engine_reuses_the_graph_tables(shadow_db):
    first = store.KG(shadow_db)
    units = first.units()
    second = store.KG(shadow_db)
    assert second.units() is units and second._memo is first._memo
