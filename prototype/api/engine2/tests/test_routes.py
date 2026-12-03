from contextlib import contextmanager
from dataclasses import replace
from types import SimpleNamespace

import pytest
from psycopg import sql
from psycopg.rows import dict_row

from prototype.api.engine2 import events_v2, shadow, store
from prototype.api.tests.conftest import client  # noqa: F401

from .conftest import isolated_db
from .test_replay import answer_events
from .test_shadow import _p2_counts


@pytest.mark.parametrize("flag", [None, "0"])
@pytest.mark.parametrize("migrated", [False, True])
@pytest.mark.parametrize("path", ["shadow", "S026/state", "S026/next", "S026/levels", "S026/evidence"])
def test_flag_off_lab_gets_leave_p2_unchanged(client, monkeypatch, flag, migrated, path):
    if flag is None:
        monkeypatch.delenv("ENGINE2_SHADOW", raising=False)
    else:
        monkeypatch.setenv("ENGINE2_SHADOW", flag)

    connect = shadow.connect
    with isolated_db() as conn:
        schema = sql.Identifier(conn.execute("SELECT current_schema()").fetchone()[0])
        # A cold schema must not fall back to any Engine2 tables in public.
        search_path = sql.SQL("SET search_path TO {}, public" if migrated else "SET search_path TO {}").format(schema)
        conn.execute(search_path)
        if migrated:
            store.migrate(conn)
            conn.execute(events_v2.SCHEMA)

        def scoped_connect():
            scoped = connect()
            scoped.execute(search_path)
            return scoped

        @contextmanager
        def cursor():
            with scoped_connect() as scoped, scoped.cursor(row_factory=dict_row) as cur:
                yield cur

        monkeypatch.setattr(shadow, "connect", scoped_connect)
        monkeypatch.setattr(events_v2, "db", SimpleNamespace(cursor=cursor))
        monkeypatch.setattr(events_v2, "_ready", False)
        before = _p2_counts(conn)
        assert not any(before.values())
        response = client.get(f"/api/admin/engine2/{path}").raise_for_status().json()
        assert _p2_counts(conn) == before, path
        assert not events_v2._ready
        if path == "S026/levels":
            assert response["student"] == "S026"
            assert response["units"]
            assert all(unit["levels"]["beginner"]["passes"] == 0 for unit in response["units"])
            return
        key = {
            "shadow": "rows",
            "S026/state": "units",
            "S026/next": "item_ids",
            "S026/evidence": "rows",
        }[path]
        assert response[key] == []


def test_previous_student_paths_are_gone(client):
    for view in ("levels", "evidence", "state", "next"):
        assert client.get(f"/api/engine2/S026/{view}").status_code == 404


def test_state_route_exact_shape(client):
    sid = "S026"
    with shadow.connect() as conn:
        engine = shadow.open_engine(conn)
        event = replace(answer_events(conn)[0], student_id=sid, event_id="state-shape-test")
        engine.on_event(event)
    response = client.get(f"/api/admin/engine2/{sid}/state")
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"units", "calibration"}
    assert body["units"]
    assert all(set(u) == {"id", "name", "level", "proof_word", "mastery", "last_evidence_at"} for u in body["units"])
    assert client.get("/api/admin/engine2/unknown/state").status_code == 404


def test_next_route_exact_shape(client):
    response = client.get("/api/admin/engine2/S026/next")
    assert response.status_code == 200
    payload = response.json()
    assert set(payload) == {"unit", "item_ids", "reason"}
    assert isinstance(payload["item_ids"], list) and len(payload["item_ids"]) <= 1
    assert response.content == client.get("/api/admin/engine2/S026/next").content
    assert client.get("/api/admin/engine2/unknown/next").status_code == 404


def test_shadow_route_exact_shape(client):
    with shadow.connect() as conn:
        shadow.open_engine(conn)
        conn.execute(
            """INSERT INTO p2_shadow_verdicts (student_id, unit_id, at, rule, proven, detail)
               VALUES ('test-student', 'test-unit', '2099-01-01T00:00:00Z', 'v1', false, '{"event_id":42}'),
                      ('test-student', 'test-unit', '2099-01-01T00:00:00Z', 'v2', true, '{"event_id":42}')
               ON CONFLICT DO NOTHING"""
        )
    response = client.get("/api/admin/engine2/shadow?limit=1")
    assert response.status_code == 200
    assert response.json() == {"rows": [{"sid": "test-student", "event_id": 42, "v1": False, "v2": True,
                                         "agree": False}], "agree_rate": 0.0, "false_proven_rate": 1.0}
