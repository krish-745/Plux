"""The Arena page's routes: every score is made by code, runs are recorded, and the tape's levels come from them."""

from prototype.api import arena, db, grading, kg_read

SID = "S026"
URL = f"/api/students/{SID}/arena"


def _clear():
    with db.connect() as conn:
        conn.execute("DELETE FROM p1_arena_runs WHERE student_id=%s", (SID,))


def _seed(run_id):
    with db.cursor() as cur:
        cur.execute("SELECT detail FROM p1_arena_runs WHERE id=%s", (run_id,))
        return cur.fetchone()["detail"]["seed"]


def test_home_starts_empty_and_unknown_student_is_404(client):
    _clear()
    home = client.get(URL).raise_for_status().json()
    assert home["played"] == [] and home["levels"] == {} and home["ghost"] is None
    assert home["solo"] == {"alone": 0, "tried": 0}
    assert client.get("/api/students/NOPE/arena").status_code == 404


def test_sprint_is_server_keyed_forward_only_and_leaves_a_ghost(client):
    _clear()
    start = client.post(f"{URL}/sprint").raise_for_status().json()
    run = start["run_id"]
    assert start["n"] == 80 and start["seconds"] == 480 and start["ghost"] is None
    assert all("right" not in it for it in start["items"])  # the key never leaves the server
    items = arena.sprint_items(_seed(run))
    assert [it["options"] for it in items][:3] == [it["options"] for it in start["items"][:3]]

    def post(i, choice):
        return client.post(f"{URL}/sprint/{run}/answer", json={"i": i, "choice": choice})

    assert post(0, items[0]["right"]).json()["t"] == "right"
    assert post(1, (items[1]["right"] + 1) % 4).json()["t"] == "wrong"
    assert post(2, None).json()["t"] == "skip"
    assert post(2, 0).status_code == 409  # forward only
    assert post(9, 0).status_code == 409  # no skipping ahead
    done = client.post(f"{URL}/sprint/{run}/finish").raise_for_status().json()
    assert (done["score"], done["right"], done["wrong"], done["reached"]) == (0, 1, 1, 3)
    assert done["ticks"][:4] == ["right", "wrong", "skip", "blank"] and len(done["ticks"]) == 80
    assert client.post(f"{URL}/sprint/{run}/finish").status_code == 409
    assert post(3, 0).status_code == 409

    home = client.get(URL).raise_for_status().json()
    assert home["played"][-1]["room"] == "sprint" and home["played"][-1]["state"] == "counted"
    assert home["ghost"]["score"] == 0
    assert home["levels"]["Mental maths"]["level"] == 0 and "Speed" in home["levels"]

    again = client.post(f"{URL}/sprint").raise_for_status().json()
    assert again["ghost"]["score"] == 0 and again["run_id"] != run


def test_sprint_refuses_answers_after_the_clock(client, monkeypatch):
    _clear()
    now = [5000.0]
    monkeypatch.setattr(arena, "_now", lambda: now[0])
    run = client.post(f"{URL}/sprint").raise_for_status().json()["run_id"]
    now[0] += 481
    assert client.post(f"{URL}/sprint/{run}/answer", json={"i": 0, "choice": 0}).status_code == 200
    now[0] += 10
    assert client.post(f"{URL}/sprint/{run}/answer", json={"i": 1, "choice": 0}).status_code == 409


GOOD = ("First, is the limit per user or per API key? I assume per key. I would use a token bucket in Redis, refilled "
        "every second, so a burst is fine. A sliding window is more exact, but it costs a log per key. I'd pick the "
        "bucket because it is cheaper. If Redis goes down we fail open, and two requests at the same time use an atomic script.")


def test_talk_room_is_scored_by_a_fixed_recipe(client):
    _clear()
    body = {"turns": [{"who": "them", "text": "Design a rate limiter."}, {"who": "you", "text": GOOD}]}
    out = client.post(f"{URL}/talk/tech/score", json=body).raise_for_status().json()
    assert client.post(f"{URL}/talk/tech/score", json=body).json()["criteria"] == out["criteria"]  # same words, same report
    by = {c["k"]: c for c in out["criteria"]}
    assert set(by) == {"Problem solving", "Trade-offs", "Clarity", "Edge cases"}
    assert by["Problem solving"]["level"] == 4 and by["Edge cases"]["level"] == 3  # no clocks or many servers in it
    assert all(c["quote"] and c["quote"] in GOOD for c in out["criteria"])
    thin = client.post(f"{URL}/talk/tech/score", json={"turns": [{"who": "you", "text": "I would just use a counter somewhere."}]}).json()
    assert min(c["level"] for c in thin["criteria"]) >= 1 and sum(1 for c in thin["criteria"] if c["fix"]) == 1
    silent = client.post(f"{URL}/talk/tech/score", json={"turns": []}).json()
    assert {c["level"] for c in silent["criteria"]} == {0}
    assert client.post(f"{URL}/talk/nope/score", json=body).status_code == 404
    # talk is practice: a Strong row is held at Solid on the tape
    client.post(f"{URL}/talk/tech/score", json=body)
    levels = client.get(URL).json()["levels"]
    assert levels["Problem solving"]["level"] == 3 and levels["Problem solving"]["room"] == "tech"


def test_practice_desk_grades_by_key_and_never_moves_a_level(client):
    _clear()
    desk = client.get(f"{URL}/practice/trees").raise_for_status().json()
    qs = desk["questions"]
    assert qs and all(q["options"] and "answer" not in q for q in qs)
    q = qs[0]
    key = kg_read.key_for(kg_read.question_id(q["item_id"]))[0]
    right = next(i for i in range(len(q["options"])) if grading.grade(key, i))
    wrong = next(i for i in range(len(q["options"])) if i != right)
    ok = client.post(f"{URL}/practice/trees/check", json={"item_id": q["item_id"], "response": right}).raise_for_status().json()
    no = client.post(f"{URL}/practice/trees/check", json={"item_id": q["item_id"], "response": wrong}).json()
    shown = client.post(f"{URL}/practice/trees/check", json={"item_id": q["item_id"], "shown": True}).json()
    assert ok["correct"] is True and ok["answer_index"] == right and no["correct"] is False
    assert shown["correct"] is None and shown["answer_index"] == right
    fin = client.post(f"{URL}/practice/trees/finish", json={"tries": [
        {"item_id": q["item_id"], "response": right, "hints": 0},
        {"item_id": qs[-1]["item_id"], "response": None, "shown": True, "hints": 3}]}).raise_for_status().json()
    assert fin["alone"] == 1 and fin["tried"] == 2 and fin["solo"] == {"alone": 1, "tried": 2}
    home = client.get(URL).json()
    assert home["levels"] == {} and home["played"][-1]["state"] == "practice"
    assert client.get(f"{URL}/practice/nope").status_code == 404


def test_the_plan_desk_draws_from_the_students_own_plan(client, monkeypatch):
    """6 Dec: the plan desk follows the plan (today's step, then this week's topics), not a fixed topic list."""
    _clear()
    plan = arena._plan_skills(SID)
    home = client.get(URL).raise_for_status().json()
    assert home["plan"]["n"] == len(plan) and len(home["plan"]["topics"]) == min(3, len(plan))
    desk = client.get(f"{URL}/practice/plan").raise_for_status().json()
    assert desk["title"] == "Practice: your plan"
    from prototype.api.explain import topic_name
    assert desk["questions"] and {q["skill"] for q in desk["questions"]} <= {topic_name(t) for t in plan}
    q = desk["questions"][0]
    assert client.post(f"{URL}/practice/plan/check", json={"item_id": q["item_id"], "shown": True}).status_code == 200
    fin = client.post(f"{URL}/practice/plan/finish", json={"tries": [{"item_id": q["item_id"], "shown": True}]}).raise_for_status().json()
    assert fin["tried"] == 1 and client.get(URL).json()["played"][-1]["room"] == "plan"
    # a student with no plan gets an empty plan line, never a 500
    monkeypatch.setattr(arena, "_plan_skills", lambda sid, limit=12: [])
    assert client.get(URL).raise_for_status().json()["plan"] == {"topics": [], "n": 0}


def test_past_paper_is_marked_by_code_and_recorded_as_practice(client):
    _clear()
    paper = client.get(f"{URL}/paper/osmid").raise_for_status().json()
    assert paper["minutes"] == 25 and paper["ready"] and paper["questions"]
    q = paper["questions"][0]
    key = kg_read.key_for(kg_read.question_id(q["item_id"]))[0]
    right = next(i for i in range(len(q["options"])) if grading.grade(key, i))
    out = client.post(f"{URL}/paper/osmid/submit", json={"seconds": 600, "answers": [
        {"item_id": q["item_id"], "response": right}]}).raise_for_status().json()
    assert out["right"] == 1 and out["results"][0]["answer_index"] == right
    home = client.get(URL).json()
    assert home["levels"]["Problem solving"]["level"] == 3  # capped: a paper here counts as practice
    assert home["played"][-1]["room"] == "osmid" and home["played"][-1]["state"] == "practice"


def test_the_oa_mock_run_is_recorded_as_counted(client):
    _clear()
    arena.record_mock(SID, right=4, of=5, seconds=600, minutes=20)
    home = client.get(URL).json()
    assert home["played"][-1]["state"] == "counted" and home["played"][-1]["headline"].startswith("4 of 5")
    assert home["levels"]["Problem solving"]["level"] == 3 and home["levels"]["Speed"]["level"] == 4
    _clear()


def test_a_room_only_answers_for_the_questions_it_served(client):
    _clear()
    item = "quiz_q_made_up__trees_properties"
    assert client.post(f"{URL}/practice/trees/check", json={"item_id": item, "response": 0}).status_code == 409  # nothing served yet
    paper = client.get(f"{URL}/paper/osmid").raise_for_status().json()["questions"][0]["item_id"]
    desk = client.get(f"{URL}/practice/trees").raise_for_status().json()["questions"]
    assert paper not in {q["item_id"] for q in desk}
    # a question from another room is no oracle: no key, no verdict, nothing recorded
    assert client.post(f"{URL}/practice/trees/check", json={"item_id": paper, "response": 0}).status_code == 403
    assert client.post(f"{URL}/practice/trees/check", json={"item_id": paper, "shown": True}).status_code == 403
    assert client.post(f"{URL}/practice/trees/finish", json={"tries": [{"item_id": paper, "response": 0}]}).status_code == 403
    assert client.post(f"{URL}/paper/osmid/submit", json={"answers": [{"item_id": desk[0]["item_id"], "response": 0}]}).status_code == 403
    assert client.get(URL).json()["played"] == []
    # finishing closes the set: the same desk can't be recorded twice
    q = desk[0]["item_id"]
    client.post(f"{URL}/practice/trees/finish", json={"tries": [{"item_id": q, "response": 0}]}).raise_for_status()
    assert client.post(f"{URL}/practice/trees/finish", json={"tries": [{"item_id": q, "response": 0}]}).status_code == 409


def test_the_mock_run_follows_what_was_graded(client):
    """record_mock is what main.mock_submit calls with the graded result: over time is practice, a blank caps Speed."""
    _clear()
    arena.record_mock(SID, right=4, of=5, answered=4, seconds=300, minutes=20, within=True)
    arena.record_mock(SID, right=5, of=5, answered=5, seconds=3600, minutes=20, within=False)
    arena.record_mock(SID, right=0, of=3, answered=0, seconds=10, minutes=20, within=True)
    home = client.get(URL).json()
    first, over, blank = home["played"]
    assert (first["state"], over["state"], blank["state"]) == ("counted", "practice", "counted") and over["headline"].endswith("so practice.")
    levels = home["levels"]  # newest run first: the blank, fast submit scored Speed 0, not 4
    assert levels["Speed"]["level"] == 0 and levels["Problem solving"]["level"] == 0


def test_rooms_follow_the_track_and_the_frontend_catalogue():
    import re

    from prototype.api.config import ROOT

    names = {t: [r["name"] for r in arena.rooms(t)] for t in ("backend", "quant", "founder")}
    assert "Online assessment mock" in names["backend"] and "Technical round" in names["backend"]
    assert {"Mental maths sprint", "Quant online test"} <= set(names["quant"])
    assert {"Seed pitch", "Project viva"} <= set(names["founder"])
    assert arena.rooms(None) == [] and arena.rooms(arena.GOALS["GOAL_QUANT"])[0]["minutes"] > 0
    # the same titles and minutes as the frontend's room catalogue, so the two can't drift apart silently
    data = (ROOT / "frontend" / "src" / "riffs" / "arena" / "v2" / "data.ts").read_text(encoding="utf-8")
    for rid, (title, minutes, _) in arena.ROOMS.items():
        assert re.search(rf"{rid}: {{ id: '{rid}', title: '{re.escape(title)}',.*?mins: {minutes},", data), rid


def test_each_room_names_its_cards_as_the_frontend_does():
    import re

    from prototype.api import card_ids
    from prototype.api.config import ROOT

    data = (ROOT / "frontend" / "src" / "riffs" / "arena" / "v2" / "data.ts").read_text(encoding="utf-8")
    block = re.search(r"ROOM_SKILLS[^=]*= \{(.*?)\n\}", data, re.S).group(1)
    front = {k: re.findall(r"'([a-z0-9_]+)'", v) for k, v in re.findall(r"(\w+): \[([^\]]*)\]", block)}
    known = {c["id"] for c in card_ids.cards()}
    for rid in arena.ROOMS:
        assert set(arena.ROOM_SKILLS[rid]) <= known, rid  # every id is a real card
        if rid in front:
            assert list(arena.ROOM_SKILLS[rid]) == front[rid], rid


def test_why_names_the_first_card_not_yet_proven():
    states = {"arrays": "proven", "graphs": "practising"}
    assert arena._why(["arrays", "graphs", "timed_sets"], states) == "Graphs · practising"
    assert arena._why(["timed_sets"], {}) == "Timed sets · not started"
    assert arena._why(["arrays"], states) == "Arrays · proven"
    assert arena._why(["no_such_card"], {}) is None


def test_the_home_rooms_carry_skills_why_and_upcoming(client):
    sid = client.get("/api/students").json()[0]["id"]
    home = client.get(f"/api/students/{sid}/arena").json()
    for room in home["rooms"]:
        assert room["skills"] and room["why"] and " · " in room["why"]
        up = room["upcoming"]
        assert up is None or (up["date"] and up["days"] >= 0 and up["course_id"])
