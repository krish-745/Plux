from prototype.api.engine2 import shadow
from prototype.api.tests.conftest import client  # noqa: F401


def test_shadow_verdict_written_and_live_rule_unchanged(client, monkeypatch, caplog):
    monkeypatch.setenv("ENGINE2_SHADOW", "1")
    sid = "S026"
    normal_hook = shadow.record_submit

    def submit():
        client.post("/api/admin/reset").raise_for_status()
        topic = client.get(f"/api/students/{sid}/today").json()["step"]["topic"]
        questions = client.get(f"/api/students/{sid}/blocks/{topic}").json()["questions"]
        answers = [{"item_id": q["item_id"], "response": [0] if q["format"] == "msq" else 0, "seconds": 30}
                   for q in questions if q["gradable"]]
        assert answers
        return client.post(f"/api/students/{sid}/blocks/{topic}/answers", json={"answers": answers})

    monkeypatch.setattr(shadow, "record_submit", lambda *args: None)
    baseline = submit()
    assert baseline.status_code == 200

    monkeypatch.setattr(shadow, "record_submit", normal_hook)
    assert submit().content == baseline.content
    with shadow.connect() as conn:
        rules = conn.execute(
            """SELECT DISTINCT rule FROM p2_shadow_verdicts WHERE student_id = %s""", (sid,),
        ).fetchall()
    assert set(rules) == {("v1",), ("v2",)}

    def bad_hook(*args):
        raise RuntimeError("synthetic shadow failure")

    monkeypatch.setattr(shadow, "record_submit", bad_hook)
    assert submit().content == baseline.content
    assert "shadow submit failed" in caplog.text


def test_shadow_hook_off_by_default(client, monkeypatch):
    monkeypatch.delenv("ENGINE2_SHADOW", raising=False)
    called = []
    monkeypatch.setattr(shadow, "record_submit", lambda *args: called.append(1))
    client.post("/api/admin/reset").raise_for_status()
    sid = "S026"
    topic = client.get(f"/api/students/{sid}/today").json()["step"]["topic"]
    questions = client.get(f"/api/students/{sid}/blocks/{topic}").json()["questions"]
    answers = [{"item_id": q["item_id"], "response": [0] if q["format"] == "msq" else 0, "seconds": 30}
               for q in questions if q["gradable"]]
    assert client.post(f"/api/students/{sid}/blocks/{topic}/answers", json={"answers": answers}).status_code == 200
    assert called == []
