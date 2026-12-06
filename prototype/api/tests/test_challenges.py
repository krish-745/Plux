"""Challenge contracts on the live API and its private Postgres fixture."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest
from psycopg.types.json import Jsonb

from prototype.api import challenges, db, kg_read
from prototype.api.engine import world
from prototype.api.engine2 import events_v2
from prototype.api.tests.test_rewards_api import SID, _snapshot

OTHER = "S028"
URL = f"/api/students/{SID}/challenges"
FLAGS = ("P1_DAILY_CHALLENGE", "P1_STOP_LINE", "P1_GHOST_RUN",
         "P1_CONFIDENCE_BET", "P1_CONFIDENCE_ENGINE", "P1_STOP_HALF")


@pytest.fixture(autouse=True)
def isolated_challenges(client, monkeypatch):
    for flag in FLAGS:
        monkeypatch.delenv(flag, raising=False)
    with db.cursor() as cur:
        cur.execute("TRUNCATE p1_challenge_days, p1_challenge_ghosts")
    for sid in (SID, OTHER):
        world().set_clock(sid, 0)
    before = _snapshot()
    attempts = {sid: events_v2.rows(sid) for sid in (SID, OTHER)}
    yield
    assert _snapshot() == before
    assert {sid: events_v2.rows(sid) for sid in (SID, OTHER)} == attempts
    with db.cursor() as cur:
        cur.execute("TRUNCATE p1_challenge_days, p1_challenge_ghosts")
    for sid in (SID, OTHER):
        world().set_clock(sid, 0)


def enable(monkeypatch, *flags):
    for flag in flags:
        monkeypatch.setenv(flag, "1")


def get_deck(client, sid=SID):
    response = client.get(f"/api/students/{sid}/challenges/daily")
    assert response.status_code == 200, response.text
    body = response.json()
    assert 3 <= len(body["cards"]) <= 5, body
    return body


def correct_answer(card, sure=True):
    qid = card["question_id"]
    key, _ = kg_read.key_for(qid)
    value = key.correct
    if key.format == "mcq":
        value = next(iter(value))
    elif key.format == "msq":
        value = sorted(value)
    else:
        value = str(value)
    return {"question_id": qid, "response": value, "sure": sure}


def test_defaults_disable_each_route_without_creating_history(client):
    probes = [
        ("GET", "/daily", None, "daily_challenge"),
        ("POST", "/daily/answers", {"day": 0, "question_id": "unused", "response": 0}, "daily_challenge"),
        ("POST", "/daily/stop", {}, "stop_line"),
        ("POST", "/ghost/start", {}, "ghost_run"),
        ("POST", "/ghost/finish", {"run_id": "0" * 32, "answers": []}, "ghost_run"),
        ("GET", "/confidence", None, "confidence_bet"),
    ]
    for method, path, payload, feature in probes:
        response = client.request(method, URL + path, json=payload)
        assert response.status_code == 403, response.text
        assert response.json()["detail"] == {"reason": "disabled", "feature": feature}
    with db.cursor() as cur:
        for table in ("p1_challenge_days", "p1_challenge_ghosts"):
            cur.execute(f"SELECT count(*) AS n FROM {table}")
            assert cur.fetchone()["n"] == 0


def test_deck_is_stable_and_stays_in_goal(client, monkeypatch):
    enable(monkeypatch, "P1_DAILY_CHALLENGE")
    first = get_deck(client)
    world().set_clock(SID, 0.75)
    assert get_deck(client) == first
    w = world()
    goal = w.kg.goals[w.profile(SID).goal_id]
    assert all(card["topic"] in goal.targets for card in first["cards"])
    assert all(not {"answer", "solution", "key"} & card.keys() for card in first["cards"])
    assert len({card["question_id"] for card in first["cards"]}) == len(first["cards"])
    assert get_deck(client, OTHER)["cards"] != first["cards"]
    world().set_clock(SID, 1.1)
    assert get_deck(client)["cards"] != first["cards"]


def test_ghost_and_stop_can_be_enabled_without_daily_deck(client, monkeypatch):
    enable(monkeypatch, "P1_GHOST_RUN", "P1_STOP_LINE")
    assert client.get(URL + "/daily").json()["detail"]["reason"] == "disabled"
    run = client.post(URL + "/ghost/start", json={"day": 0})
    assert run.status_code == 200, run.text
    assert client.post(URL + "/daily/stop", json={"day": 0}).json()["status"] == "stopped"
    result = client.post(URL + "/ghost/finish", json={
        "run_id": run.json()["run_id"], "answers": [correct_answer(card) for card in run.json()["cards"]],
    })
    assert result.status_code == 409 and result.json()["detail"]["reason"] == "stopped"


def test_insufficient_material_stays_within_goal(client, monkeypatch):
    enable(monkeypatch, "P1_DAILY_CHALLENGE", "P1_GHOST_RUN")
    monkeypatch.setattr(world().kg, "resources_for", lambda _: [])
    deck = client.get(URL + "/daily").json()
    assert deck == {"day": 0, "status": "insufficient_cards", "reason": "too_few_graded_questions", "cards": [],
                    "progress": {"answered": 0, "correct": 0, "total": 0}, "results": []}
    assert client.get("/api/students/NOPE/challenges/daily").status_code == 404
    ghost = client.post(URL + "/ghost/start", json={"day": 0})
    assert ghost.status_code == 409 and ghost.json()["detail"]["reason"] == "insufficient_cards"


def test_stop_preserves_results_and_holds_until_the_next_student_day(client, monkeypatch):
    enable(monkeypatch, "P1_DAILY_CHALLENGE", "P1_STOP_LINE", "P1_GHOST_RUN")
    deck = get_deck(client)
    path = URL + "/daily/answers"
    answer = {"day": deck["day"], **correct_answer(deck["cards"][0])}
    before = _snapshot()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: client.post(path, json=answer), range(2)))
    assert all(r.status_code == 200 and r.json()["result"]["correct"] for r in results)
    blocked = client.post(path, json={**answer, "question_id": "foreign-card"})
    assert blocked.status_code == 409
    stop = URL + "/daily/stop"
    assert client.post(stop, json={"day": deck["day"]}).status_code == 200
    stopped = client.get(URL + "/daily").json()
    assert stopped["status"] == "stopped" and stopped["cards"] == []
    assert stopped["progress"] == {"answered": 1, "correct": 1, "total": len(deck["cards"])}
    assert client.post(stop, json={"day": deck["day"]}).json() == stopped
    assert client.post(path, json=answer).status_code == 409
    assert client.post(URL + "/ghost/start", json={"day": deck["day"]}).status_code == 409
    assert _snapshot() == before
    world().set_clock(SID, 1)
    assert get_deck(client)["progress"]["answered"] == 0
    assert client.post(path, json=answer).json()["detail"]["reason"] == "day_changed"


def test_daily_answer_persists_optional_hint_flag(client, monkeypatch):
    enable(monkeypatch, "P1_DAILY_CHALLENGE")
    deck = get_deck(client)
    answer = {"day": deck["day"], "hinted": True, **correct_answer(deck["cards"][0])}
    response = client.post(URL + "/daily/answers", json=answer)
    assert response.status_code == 200, response.text
    assert response.json()["result"]["hinted"] is True
    with db.cursor() as cur:
        cur.execute("SELECT results FROM p1_challenge_days WHERE student_id=%s AND day=0", (SID,))
        results = cur.fetchone()["results"]
    assert results[answer["question_id"]]["hinted"] is True


def test_ghost_uses_server_time_and_only_prior_matching_completed_runs(client, monkeypatch):
    enable(monkeypatch, "P1_DAILY_CHALLENGE", "P1_GHOST_RUN")
    now = datetime(2026, 12, 3, tzinfo=timezone.utc)
    monkeypatch.setattr(challenges, "_now", lambda: now)

    def start(sid=SID):
        response = client.post(f"/api/students/{sid}/challenges/ghost/start", json={"day": 0})
        assert response.status_code == 200, response.text
        return response.json()

    def finish(run, seconds, sid=SID, *, answers=None):
        nonlocal now
        now += timedelta(seconds=seconds)
        payload = {"run_id": run["run_id"], "answers": answers or [correct_answer(c) for c in run["cards"]]}
        path = f"/api/students/{sid}/challenges/ghost/finish"
        response = client.post(path, json=payload)
        assert response.status_code == 200, response.text
        assert client.post(path, json=payload).json() == response.json()
        return response.json()

    first = start()
    assert start() == first
    assert first["best_seconds"] is None
    failed = client.post(URL + "/ghost/finish", json={"run_id": first["run_id"], "answers": [
        correct_answer(first["cards"][0])] * len(first["cards"])})
    assert failed.status_code == 409
    first_result = finish(first, 65)
    assert first_result["elapsed_seconds"] == 65
    assert first_result["best_seconds"] is None and first_result["beat_ghost"] is False
    # Seed another student's *identical* completed set so a query missing student scope fails.
    with db.cursor() as cur:
        cur.execute(
            "INSERT INTO p1_challenge_ghosts (student_id,day,run_id,cards,card_set,started_at,result) "
            "SELECT %s,day,run_id,cards,card_set,started_at,%s FROM p1_challenge_ghosts WHERE student_id=%s",
            (OTHER, Jsonb({"qualified": True, "elapsed_seconds": 1}), SID),
        )
        cur.execute(
            "UPDATE p1_challenge_ghosts SET run_id='aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa' WHERE student_id=%s", (OTHER,),
        )
    foreign = client.post(URL + "/ghost/finish", json={"run_id": "a" * 32, "answers": []})
    assert foreign.status_code == 404
    later = start()
    assert later["best_seconds"] == 65
    result = finish(later, 40)
    assert result["beat_ghost"] and result["elapsed_seconds"] == 40
    rewards = client.get(f"/api/students/{SID}/rewards").json()
    assert rewards["stamps"]["Beat your ghost"] == 1
    wrong = start()
    answers = [correct_answer(c) for c in wrong["cards"]]
    key, _ = kg_read.key_for(answers[0]["question_id"])
    answers[0]["response"] = {"mcq": 999, "msq": [999], "numeric": "-9999999999"}[key.format]
    wrong_result = finish(wrong, 1, answers=answers)
    assert not wrong_result["qualified"] and not wrong_result["beat_ghost"]
    assert start()["best_seconds"] == 40
    world().set_clock(SID, 1)
    new_day = client.post(URL + "/ghost/start", json={"day": 1}).json()
    assert new_day["best_seconds"] is None
    assert {c["question_id"] for c in new_day["cards"]} != {c["question_id"] for c in first["cards"]}


def test_confidence_thresholds_deduplicate_and_expire_on_student_clock(client, monkeypatch):
    enable(monkeypatch, "P1_DAILY_CHALLENGE", "P1_CONFIDENCE_BET")
    confidence = URL + "/confidence"
    answered = 0
    for day in range(18):
        world().set_clock(SID, day)
        deck = get_deck(client)
        if day == 0:
            first_deck_size = len(deck["cards"])
        path = URL + "/daily/answers"
        for card in deck["cards"]:
            answer = {"day": day, **correct_answer(card, sure=answered % 2 == 0)}
            if answered == 0:
                missing = client.post(path, json={**answer, "sure": None})
                assert missing.status_code == 422
                assert missing.json()["detail"]["reason"] == "judgment_required"
            saved = client.post(path, json=answer)
            assert saved.status_code == 200, saved.text
            assert saved.json()["result"]["correct"] is True
            if answered == 0:
                assert client.post(path, json={**answer, "sure": False}).json() == saved.json()
            answered += 1
            if answered in (19, 20, 49, 50):
                body = client.get(confidence).json()
                assert body["judgments"] == answered
                assert body["engine_eligible"] is False
                if answered == 19:
                    assert body["calibration"] is None
                else:
                    sure = (answered + 1) // 2
                    assert body["calibration"] == {"sure": sure, "sure_and_right": sure, "rate": 1.0}
                enable(monkeypatch, "P1_CONFIDENCE_ENGINE")
                assert client.get(confidence).json()["engine_eligible"] is (answered == 50)
                monkeypatch.delenv("P1_CONFIDENCE_ENGINE")
            if answered == 50:
                break
        if answered == 50:
            break
    assert answered == 50
    assert client.get(f"/api/students/{OTHER}/challenges/confidence").json()["judgments"] == 0
    world().set_clock(SID, 30)
    assert client.get(confidence).json()["judgments"] == 50 - first_deck_size
    world().set_clock(SID, 60)
    assert client.get(confidence).json()["calibration"] is None
