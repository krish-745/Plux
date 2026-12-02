from dataclasses import replace

from prototype.api.engine2 import shadow
from prototype.api.tests.conftest import client  # noqa: F401

from .test_replay import answer_events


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
