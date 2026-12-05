"""'Add to plan' records a topic through the plan's change path, and /packs names this student's own topics and goal."""

from prototype.api import db
from prototype.api.engine import world
from prototype.api.explain import goal_name

SID = "S026"
URL = f"/api/students/{SID}"


def _clear_opens():
    with db.connect() as conn:
        conn.execute("DELETE FROM p1_pack_opens WHERE student_id=%s", (SID,))


def test_add_to_plan_unknown_topic_is_422(client):
    assert client.post(f"{URL}/plan/add", json={"topic": "no such topic"}).status_code == 422
    assert client.post("/api/students/NOPE/plan/add", json={"topic": "x"}).status_code == 404


def test_add_to_plan_declares_the_topic_and_logs_a_change(client):
    w = world()
    have = list(w.profile(SID).interests)
    topic = next(t for t in w.kg.micro if t not in have)
    before = client.get(f"{URL}/plan-log").raise_for_status().json()
    out = client.post(f"{URL}/plan/add", json={"topic": topic}).raise_for_status().json()
    assert out["topic"] == topic and out["already"] is False
    assert topic in w.profile(SID).interests
    again = client.post(f"{URL}/plan/add", json={"topic": topic}).raise_for_status().json()
    assert again["already"] is True and again["changed"] is False  # no second version for the same topic
    if out["changed"]:  # the week moved: it has a change-log row like any other tap
        after = client.get(f"{URL}/plan-log").raise_for_status().json()
        assert len(str(after)) > len(str(before))


def test_packs_are_named_from_the_student_and_opening_is_guarded(client):
    _clear_opens()
    w = world()
    goal = goal_name(w.profile(SID).goal_id)
    state = client.get(f"{URL}/packs").raise_for_status().json()
    assert [p["tier"] for p in state["packs"]] == ["bronze", "silver", "gold"]
    assert state == client.get(f"{URL}/packs").json()  # deterministic
    for p in state["packs"]:
        assert p["contents"][-1].endswith("chalk") and "opened_day" in p
    assert goal in " ".join(state["packs"][1]["contents"])
    if not all(p["ready"] for p in state["packs"][:1]):
        assert client.post(f"{URL}/packs/bronze/open").status_code == 409
    assert client.post(f"{URL}/packs/diamond/open").status_code == 404
