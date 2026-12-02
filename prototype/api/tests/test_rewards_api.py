"""Exercise the live reward routes with Postgres and compare evidence and plan rows."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from psycopg import sql

from experiments.prototype_1_3.schemas import EvidenceEvent
from prototype.api import db, forget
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
    assert set(body) == {"stamps", "chalk", "wallet", "streak", "comeback", "shop", "bought"}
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


def test_forget_all_clears_purchases(client):
    _seed_checks()
    assert client.post(f"{REWARDS}/shop/hint").status_code == 200
    before = client.get(REWARDS).json()
    assert before["bought"]
    forget.forget_all(SID)
    after = client.get(REWARDS).json()
    assert after["bought"] == []
    assert after["chalk"] == before["chalk"]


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
