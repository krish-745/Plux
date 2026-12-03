"""Exercise the live reward routes with Postgres and compare evidence and plan rows."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from psycopg import sql
from psycopg.types.json import Jsonb

from experiments.prototype_1_3.schemas import EvidenceEvent
from prototype.api import db, forget, rewards
from prototype.api.engine import world
from prototype.api.engine2 import events_v2

SID = "S026"
REWARDS = f"/api/students/{SID}/rewards"
EVIDENCE_AND_PLAN = (
    "engine.evidence_log", "engine.student_skill_state", "engine.plan_versions", "engine.students",
    "p1_events", "p1_shown", "p1_outside", "p1_outside_checks",
    "p1_flags", "p1_flag_events", "p1_plan_meta", "p1_proposals", "p1_gate_mock", "p1_quant_mock",
)


def _snapshot():
    out = {}
    with db.cursor() as cur:
        for table in EVIDENCE_AND_PLAN:
            cur.execute("SELECT to_regclass(%s) IS NOT NULL AS present", (table,))
            if not cur.fetchone()["present"]:
                out[table] = None
                continue
            cur.execute(sql.SQL("SELECT to_jsonb(t) AS row FROM {} AS t ORDER BY to_jsonb(t)").format(
                sql.Identifier(*table.split(".")),
            ))
            out[table] = [r["row"] for r in cur.fetchall()]
    return out


@pytest.fixture(autouse=True)
def _clean_reward_history(client):
    # The session fixture already builds the starting plans. These cases only seed
    # evidence and buy items, so isolate their rows without replanning the demo.
    with db.cursor() as cur:
        cur.execute("TRUNCATE engine.evidence_log, p1_reward_purchases, p1_shown, p1_events")
    world().set_clock(SID, 0)
    yield
    with db.cursor() as cur:
        cur.execute("TRUNCATE engine.evidence_log, p1_reward_purchases, p1_shown, p1_events")
    world().set_clock(SID, 0)


def _seed_checks():
    w = world()
    goal = w.kg.goals[w.profile(SID).goal_id]
    node = next(node for node, weight in goal.weights.items() if weight >= 1 and node in w.kg.micro)
    # A fixed legacy-format evidence history gives enough chalk to exercise every shop write.
    rows = []
    for i in range(1, 91):
        event = EvidenceEvent(event_id=i, student_id=SID, node_id=node, item_id=f"reward-test-{i}",
                              signal_type="diagnostic_quiz", raw_score=100, timestamp_days=(i - 1) // 5)
        rows.append((i, SID, event.model_dump_json()))
    with db.cursor() as cur, cur.connection.transaction():
        cur.executemany("INSERT INTO engine.evidence_log (event_id, student_id, payload_json) VALUES (%s,%s,%s)", rows)
    w.set_clock(SID, 18)


def test_rewards_route_shape(client):
    r = client.get(REWARDS)
    assert r.status_code == 200, r.text
    body = r.json()
    assert set(body) == {"stamps", "chalk", "wallet", "streak", "comeback", "shop", "bought", "stop_line"}
    assert body["stop_line"] == {"past": False, "spent_minutes": 0, "budget_minutes": 30,
                                 "ordinary_points_halved": False}
    assert body["chalk"] == {"total": 0, "tier": 0, "stars": 0, "next": 100, "to_next": 100, "part": 0}
    assert {i["id"]: i["price"] for i in body["shop"]} == {
        "hint": 15, "second-look": 40, "pack": 150, "freeze": 200, "character": 500, "theme": 300,
    }
    assert client.get("/api/students/NOPE/rewards").status_code == 404
    assert client.post("/api/students/NOPE/rewards/shop/hint").status_code == 404
    short = client.post(f"{REWARDS}/shop/hint")
    assert short.status_code == 409 and short.json()["detail"]["reason"] == "short"


def test_concurrent_pack_limit_and_next_week(client):
    _seed_checks()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: client.post(f"{REWARDS}/shop/pack"), range(2)))
    assert sorted(r.status_code for r in results) == [200, 409]
    blocked = next(r for r in results if r.status_code == 409)
    assert blocked.json()["detail"]["reason"] == "weekly_limit"
    world().set_clock(SID, 21)
    assert client.post(f"{REWARDS}/shop/pack").status_code == 200


def test_no_reward_path_writes_evidence_skill_state_or_plan(client):
    _seed_checks()
    plan = client.get(f"/api/students/{SID}/plan/week")
    assert plan.status_code == 200
    before = _snapshot()
    attempts = events_v2.rows(SID)
    points = client.get(f"/api/students/{SID}/progress").json()["points"]
    start = client.get(REWARDS).json()
    assert start["chalk"]["total"] >= 1405
    for item in ("hint", "second-look", "pack", "freeze", "freeze", "character", "theme"):
        purchase = client.post(f"{REWARDS}/shop/{item}")
        assert purchase.status_code == 200, (item, purchase.text)
    third = client.post(f"{REWARDS}/shop/freeze")
    assert third.status_code == 409 and third.json()["detail"]["reason"] == "holding_max"
    assert client.post(f"{REWARDS}/shop/nope").status_code == 404
    end = client.get(REWARDS).json()
    assert end["wallet"] == start["wallet"] - 1405
    assert end["chalk"] == start["chalk"] and end["stamps"] == start["stamps"]
    assert _snapshot() == before
    assert events_v2.rows(SID) == attempts
    assert client.get(f"/api/students/{SID}/plan/week").json() == plan.json()
    assert client.get(f"/api/students/{SID}/progress").json()["points"] == points


def test_challenge_fixed_awards_are_projected_without_changing_the_event_row(client):
    cards = [{"question_id": "reward-recall", "kind": "recall"},
             {"question_id": "reward-chocolate", "kind": "chocolate"}]
    results = {"reward-recall": {"correct": False}, "reward-chocolate": {"correct": True}}
    with db.cursor() as cur:
        cur.execute("INSERT INTO p1_challenge_days (student_id, day, goal_id, cards, results) "
                    "VALUES (%s, 0, %s, %s, %s)",
                    (SID, world().profile(SID).goal_id, Jsonb(cards), Jsonb(results)))
    before = _snapshot()
    reward = client.get(REWARDS).json()
    assert reward["chalk"]["total"] == 50
    with db.cursor() as cur:
        cur.execute("SELECT cards, results FROM p1_challenge_days WHERE student_id=%s AND day=0", (SID,))
        row = cur.fetchone()
    assert row["cards"] == cards and row["results"] == results
    assert _snapshot() == before
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_challenge_days WHERE student_id=%s AND day=0", (SID,))


def test_forget_all_preserves_purchase_ledger(client):
    _seed_checks()
    assert client.post(f"{REWARDS}/shop/hint").status_code == 200
    before = client.get(REWARDS).json()
    assert before["bought"]
    forget.forget_all(SID)
    after = client.get(REWARDS).json()
    assert after == before


def test_hint_and_shown_history_do_not_mint_first_try_stamps(client):
    _seed_checks()
    before = client.get(REWARDS).json()
    with db.cursor() as cur:
        cur.execute(
            "INSERT INTO p1_events (student_id, t_days, kind, data) "
            "VALUES (%s, 0, 'hint_given', '{\"item\": \"reward-test-1\", \"rung\": 1}')",
            (SID,),
        )
        cur.execute(
            "INSERT INTO p1_shown (student_id, question_id, day) VALUES (%s, 'reward-test-2', 0)",
            (SID,),
        )
    after = client.get(REWARDS).json()
    assert after["stamps"]["First try"] == before["stamps"]["First try"] - 2
    assert after["chalk"]["total"] < before["chalk"]["total"]


def test_stop_half_only_discounts_logged_ordinary_checks_after_the_budget(client, monkeypatch):
    w = world()
    goal = w.kg.goals[w.profile(SID).goal_id]
    node = next(node for node in goal.targets if node in w.kg.micro)
    # A timed exam, an over-time mock with ordinary evidence weight but no
    # block telemetry, and the next student day all keep their full rewards.
    items = [
        (1, "first", "diagnostic_quiz", 0.01, 30),
        (2, "past-stop", "diagnostic_quiz", 0.02, 8),
        (3, "exam", "final_exam", 0.04, 30),
        (4, "mock-over-time", "diagnostic_quiz", 0.06, 30),
        (5, "next-day", "diagnostic_quiz", 1.01, 8),
    ]
    with db.cursor() as cur:
        for eid, item, signal, when, minutes in items:
            event = EvidenceEvent(event_id=eid, student_id=SID, node_id=node, item_id=item, signal_type=signal,
                                  raw_score=100, timestamp_days=when, time_spent_mins=minutes)
            cur.execute("INSERT INTO engine.evidence_log (event_id, student_id, payload_json) VALUES (%s,%s,%s)",
                        (eid, SID, event.model_dump_json()))
            if eid in (1, 2, 5):
                cur.execute("INSERT INTO p1_events (student_id, t_days, kind, data) VALUES (%s,%s,'answer_given',%s)",
                            (SID, int(when), Jsonb({"item": item, "seconds": 60 * minutes, "correct": True})))
    w.set_clock(SID, 0.01)
    monkeypatch.setenv("P1_STOP_HALF", "0")
    first = client.get(REWARDS).json()
    assert first["stop_line"] == {"past": True, "spent_minutes": 30, "budget_minutes": 30,
                                   "ordinary_points_halved": False}
    monkeypatch.delenv("P1_STOP_HALF")
    at_line = client.get(REWARDS).json()
    assert at_line["chalk"] == first["chalk"]
    assert at_line["stop_line"] == {**first["stop_line"], "ordinary_points_halved": True}
    w.set_clock(SID, 0.5)
    before = _snapshot()
    assert rewards._ordinary_practice_budget(SID, w.store.events(SID), 0.5) == ({2}, 38.0)
    halved = client.get(REWARDS).json()
    assert halved["stop_line"] == {**at_line["stop_line"], "spent_minutes": 38}
    monkeypatch.setenv("P1_STOP_HALF", "0")
    full = client.get(REWARDS).json()
    assert first["chalk"]["total"] < halved["chalk"]["total"] < full["chalk"]["total"]
    assert halved["stamps"] == full["stamps"] and halved["streak"] == full["streak"]
    assert _snapshot() == before
    w.set_clock(SID, 1.5)
    assert client.get(REWARDS).json()["stop_line"] == {"past": False, "spent_minutes": 8, "budget_minutes": 30,
                                                       "ordinary_points_halved": False}
