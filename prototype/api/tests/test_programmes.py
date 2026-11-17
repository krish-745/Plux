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
    out = keep_active({"blocks": [act, read], "minutes": 80, "deferred": []})
    assert [b["micro"] for b in out["blocks"]] == ["a"] and out["deferred"] == ["r"] and out["minutes"] == 50


def test_a_timed_mock_test_unlocks_after_practice_and_records_only_honest_exam_evidence(client):
    from prototype.api.engine import world

    client.post("/api/admin/reset")
    locked = client.get("/api/students/S028/mock").json()
    assert not locked["ready"] and not locked["questions"] and "unlocks" in locked["why"]
    wk_item = client.get("/api/students/S028/plan/week").json()["blocks"][0]["items"][0]["id"]
    assert client.post("/api/students/S028/mock/answers", json={"answers": [{"item_id": wk_item, "response": "1"}]}).status_code == 409
    world().simulate_week("S028", "good", seed=1)
    m = client.get("/api/students/S028/mock").json()
    assert m["ready"] and 3 <= len(m["questions"]) <= 8 and m["minutes"] == 20, m.get("why")
    qs = m["questions"]
    from prototype.api.tests.test_onboarding import _right

    answers = [{"item_id": q["item_id"], "response": _right(q["item_id"]), "seconds": 40} for q in qs[:-1]]
    answers.append({"item_id": qs[-1]["item_id"], "response": None})  # skipped: no evidence either way
    before = len(world().store.events("S028"))
    out = client.post("/api/students/S028/mock/answers", json={"answers": answers, "seconds": 300}).json()
    assert out["of"] == len(qs) - 1 and out["skipped"] == 1 and out["within_time"] and out["right"] == out["of"]
    new = world().store.events("S028")[before:]
    assert len(new) == out["of"] and all(e.signal_type == "final_exam" for e in new)
    assert isinstance(out["proven_now"], list)
    assert client.post("/api/students/S028/mock/answers", json={"answers": [{"item_id": "nope"}]}).status_code == 400


def test_a_mock_finished_over_time_counts_at_practice_weight(client):
    from prototype.api.engine import world

    client.post("/api/admin/reset")
    world().simulate_week("S028", "good", seed=1)
    q = client.get("/api/students/S028/mock").json()["questions"][0]
    before = len(world().store.events("S028"))
    from prototype.api.tests.test_onboarding import _right

    ans = [{"item_id": q["item_id"], "response": _right(q["item_id"])}]
    out = client.post("/api/students/S028/mock/answers", json={"answers": ans, "seconds": 3600}).json()
    assert not out["within_time"]
    assert all(e.signal_type != "final_exam" for e in world().store.events("S028")[before:])
