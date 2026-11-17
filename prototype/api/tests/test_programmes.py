"""Mechanical students are planned against the Mechanical curriculum; CSE and others keep the CSE catalogue."""


def _codes(client, sid):
    sem = client.get(f"/api/students/{sid}/plan/semester").json()
    return [c["code"] for s in sem["semesters"] for c in s["courses"]]


def test_mechanical_students_get_their_own_curriculum_and_cse_students_keep_theirs(client):
    client.post("/api/admin/reset")
    students = client.get("/api/students").json()
    me = [s["id"] for s in students if "Mechanical" in s["programme"]]
    cse = [s["id"] for s in students if "Computer Science" in s["programme"]][:3]
    assert me
    for sid in me:
        codes = _codes(client, sid)
        assert codes and sum(c.startswith("ME") for c in codes) >= len(codes) // 2, (sid, codes[:6])
        assert client.get(f"/api/students/{sid}/plan/week").json()["blocks"], sid
    for sid in cse:
        assert not [c for c in _codes(client, sid) if c.startswith("ME")], sid


def test_a_reading_heavy_week_drops_reading_only_blocks_until_it_is_active_enough():
    from prototype.api.programmes import keep_active

    read = {"micro": "r", "items": [{"minutes": 30, "passive": True}]}
    act = {"micro": "a", "items": [{"minutes": 40, "passive": False}, {"minutes": 10, "passive": True}]}
    out = keep_active({"blocks": [act, read], "minutes": 80, "no_material": []})
    assert [b["micro"] for b in out["blocks"]] == ["a"] and out["no_material"] == ["r"] and out["minutes"] == 50
