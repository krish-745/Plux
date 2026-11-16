"""S5: "Was this change right? Yes / Not this", stored with the plan version, read by the admin journey."""

from __future__ import annotations


def test_a_tap_is_stored_with_the_version_and_counted(client):
    client.post("/api/admin/reset")
    client.post("/api/sim/S028/week", json={"quality": "weak"})
    client.post("/api/sim/S028/week", json={"quality": "strong"})
    hist = client.get("/api/students/S028/history").json()
    changes = [h for h in hist if not h["initial"]]
    assert len(changes) >= 2
    v, other = changes[0]["version"], changes[1]["version"]
    assert changes[0]["feedback"] is None

    r = client.post(f"/api/students/S028/changes/{v}/feedback", json={"verdict": "not_this", "reason": "too much"})
    assert r.status_code == 200 and r.json()["feedback"] == {"verdict": "not_this", "reason": "too much"}
    assert client.get(f"/api/students/S028/changes/{v}").json()["feedback"]["verdict"] == "not_this"

    client.post(f"/api/students/S028/changes/{v}/feedback", json={"verdict": "not_this"})  # a second tap updates
    client.post(f"/api/students/S028/changes/{other}/feedback", json={"verdict": "yes"})
    admin = client.get("/api/admin/feedback", params={"student_id": "S028"}).json()
    assert {(x["version"], x["verdict"]) for x in admin["rows"]} == {(v, "not_this"), (other, "yes")}
    assert admin["summary"]["yes"] == 1 and admin["summary"]["not_this"] == 1
    assert admin["summary"]["changes_accepted"] == 0.5


def test_bad_taps_are_refused(client):
    assert client.post("/api/students/S028/changes/9999/feedback", json={"verdict": "yes"}).status_code == 404
    assert client.post("/api/students/S028/changes/1/feedback", json={"verdict": "yes"}).status_code == 422
    assert client.post("/api/students/S028/changes/2/feedback", json={"verdict": "maybe"}).status_code == 422
    assert client.post("/api/students/NOPE/changes/2/feedback", json={"verdict": "yes"}).status_code == 404


def test_a_reset_empties_the_feedback(client):
    client.post("/api/admin/reset")
    assert client.get("/api/admin/feedback").json()["rows"] == []
