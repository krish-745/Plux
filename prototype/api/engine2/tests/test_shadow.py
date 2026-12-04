import pytest

from prototype.api.engine2 import shadow
from prototype.api.tests.conftest import client  # noqa: F401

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

    monkeypatch.delenv("ENGINE2_SHADOW", raising=False)  # on by default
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


def test_shadow_hook_off_with_zero(client, monkeypatch):
    monkeypatch.setenv("ENGINE2_SHADOW", "0")
    called = []
    monkeypatch.setattr(shadow, "record_submit", lambda *args: called.append(1))
    assert _submit(client).status_code == 200
    shadow.flush()
    assert called == []


def test_the_request_does_not_wait_for_the_shadow_run(client, monkeypatch):
    import threading

    gate = threading.Event()
    done = []
    monkeypatch.delenv("ENGINE2_SHADOW", raising=False)
    monkeypatch.setattr(shadow, "record_submit", lambda *args: (gate.wait(10), done.append(1)))
    assert _submit(client).status_code == 200  # returned while the worker is still blocked
    assert done == []
    gate.set()
    shadow.flush()
    assert done == [1]


def test_the_topic_prior_matches_the_full_prior_table(client):
    from prototype.api.engine import world

    w = world()
    profile = w.profile(SID)
    full = w.store.priors(profile)
    for topic in sorted(full)[:40]:
        assert shadow._topic_prior(w.store, profile, topic) == full[topic], topic


def test_a_second_engine_reuses_the_graph_tables(shadow_db):
    from prototype.api.engine2 import store

    first = store.KG(shadow_db)
    units = first.units()
    second = store.KG(shadow_db)
    assert second.units() is units and second._memo is first._memo
