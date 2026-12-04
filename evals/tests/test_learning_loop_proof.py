"""Focused bank-backed prerequisite replays for the two visible learning-loop journeys."""

import json
import os
from threading import local

import pytest
import yaml

from evals.learning_loop.proof import (
    _released_dependents,
    compare_prerequisite,
    prerequisite_policy,
    replay_prerequisite,
)
from evals.metamorphic import run as meta
from experiments.prototype_1_3 import micro, settings
from prototype.api import db, engine, grading, kg_read, llm


@pytest.fixture
def world(tmp_path, monkeypatch):
    if not os.environ.get("P1_TEST_DB_ADMIN") or not os.environ.get("P1_TEST_DB"):
        pytest.skip("explicit disposable Postgres required for the shipped bank replay")
    monkeypatch.setattr(os, "environ", os.environ.copy())
    monkeypatch.setenv("P1_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("P1_PRESET", "d019")
    monkeypatch.setenv("P1_KG_FROM_PG", "1")
    monkeypatch.setenv("ENGINE2_SHADOW", "0")
    monkeypatch.setattr(db, "_local", local())
    monkeypatch.setattr(engine, "_world", None)
    monkeypatch.setattr(kg_read, "_ROWS", None)
    monkeypatch.setattr(llm, "_llm", None)
    monkeypatch.setattr(llm, "_preflight", None)
    monkeypatch.setattr(settings, "ACTIVE", settings.ACTIVE.copy())
    assert meta._ensure_env_and_db(), "explicit test database was unavailable"
    world = meta.build_world()
    profiles = dict(meta.discover_dev_students())
    meta._ensure_student_loaded(world, "C001", yaml.safe_load(profiles["C001"].read_text(encoding="utf-8")))
    try:
        yield world
    finally:
        world._stack.close()
        world.store.db.close()
        db._local.conn.close()


def _check_integrity(comparison):
    stock, candidate = comparison["stock"], comparison["candidate"]
    assert stock["initial"] == candidate["initial"]
    for arm in (stock, candidate):
        assert arm["error"] is None
        for plan in (arm["initial_plan"], arm["final_plan"]):
            assert sum(plan["minutes_by_lane"].values()) == plan["planned_minutes"] <= plan["budget_minutes"]
        answer_ids = {answer["question_id"] for answer in arm["answers"]}
        assert len(answer_ids) == arm["submitted"]
        assert all(answer["proof"][k] for answer in arm["answers"] for k in ("eligible", "strong", "unseen"))


def test_paired_shipped_bank_and_longitudinal_candidate(world, tmp_path):
    cs_topic, me_topic = "graph_terminology", "area_moment_of_inertia"
    initial_dump = world.store.dump()
    initial_clocks = {sid: world.clock(sid) for sid in ("S026", "C001")}
    bridge, course_topics = micro.bridge, micro.course_topics
    cse = compare_prerequisite(world, "S026", cs_topic)
    mech = compare_prerequisite(world, "C001", me_topic)
    assert world.store.dump() == initial_dump
    assert {sid: world.clock(sid) for sid in initial_clocks} == initial_clocks
    assert (micro.bridge, micro.course_topics) == (bridge, course_topics)

    for comparison in (cse, mech):
        _check_integrity(comparison)
    assert cse["goal_id"] == "GOAL_AI"
    assert cse["stock"]["outcome"] == "no_fresh_proof_eligible_quiz_offered"
    assert cse["stock"]["submitted"] == 7
    assert not cse["stock"]["final"]["proven"]
    assert any(
        offer["question_id"] == "n_csx09_eb4f8f_5b99ee25_d1" and "untrusted" in offer["rejections"]
        for offer in cse["stock"]["rounds"][-1]["offered"]
    )
    assert cse["candidate"]["outcome"] == "proof_demonstrated"
    assert cse["candidate"]["submitted"] == 9
    for name in ("stock", "candidate"):
        arm = cse[name]
        assert arm["original_holds_cleared_before_proof"] == cse["original_held_dependents"]
        after_three = arm["rounds"][3]
        assert after_three["state"]["routine_unlocked"] and not after_three["state"]["proven"]
        assert not after_three["held_dependents"]
    assert cse["release_gate"] == "NO_GO"
    assert cse["release_gate_misses"] == ["holds_cleared_before_proof"]
    assert mech["goal_id"] == "GOAL_SDE"
    assert (mech["mapped_quiz_count"], mech["eligible_quiz_count"], mech["original_hold_count"]) == (1, 0, 8)
    assert "ungradable" in next(iter(mech["quiz_inventory"].values()))["rejections"]
    assert mech["release_gate"] == "NO_GO"
    for arm in (mech["stock"], mech["candidate"]):
        assert arm["outcome"] == "no_proof_eligible_quiz"
        assert arm["submitted"] == 0
        assert not arm["final"]["proven"]
        assert not arm["original_holds_cleared"]
        assert not arm["initial_plan"]["no_check_material"]

    actual = replay_prerequisite(world, "S026", cs_topic, candidate=True)
    assert actual == cse["candidate"]
    assert world.states("S026")[cs_topic].proficiency_demonstrated
    for sid, goal in (("S026", "GOAL_SDE"), ("C001", "GOAL_AI")):
        world.command(sid, "change_goal", goal)
        assert world.latest(sid)[1]["goal_id"] == goal
    assert world.states("S026")[cs_topic].proficiency_demonstrated
    world.advance("S026", 21)
    assert world.admin_replan(["S026"], "return after study gap")["S026"]["status"] == "replanned"
    return_week = world.latest("S026")[1]["week"]
    # A normal replan on return schedules the target under the production review ladder.
    assert cs_topic in return_week["reviews_due"]

    (tmp_path / "proof-comparison.json").write_text(json.dumps({
        "comparisons": [cse, mech],
        "after_switch": {sid: world.latest(sid)[1]["goal_id"] for sid in ("S026", "C001")},
        "return_reviews_due": return_week["reviews_due"],
    }, indent=2) + "\n", encoding="utf-8")


def test_candidate_replan_excludes_persisted_answer_hint_and_reveal(world):
    sid, topic = "S026", "graph_terminology"
    with prerequisite_policy(world, sid, topic):
        world.admin_replan([sid], "proof fixture")
        initial = next(b for b in world.latest(sid)[1]["week"]["blocks"] if b["micro"] == topic)
        first, hinted, shown = initial["items"]
        qid = kg_read.question_id(first["id"])
        key, _ = kg_read.key_for(qid)
        assert key.format == "mcq"
        with db.cursor() as cur:
            cur.execute(
                "INSERT INTO p1_events (student_id, kind, data) VALUES (%s, 'hint_given', %s::jsonb)",
                (sid, json.dumps({"item": hinted["id"], "rung": 1})),
            )
            cur.execute(
                "INSERT INTO p1_shown VALUES (%s, %s, %s)", (sid, kg_read.question_id(shown["id"]), world.clock(sid)),
            )
        world.submit_block(sid, topic, [{
            "item": first,
            "correct": grading.grade(key, min(key.correct)),
            "attempts": 1,
            "minutes": first["minutes"],
        }])
        next_block = next(b for b in world.latest(sid)[1]["week"]["blocks"] if b["micro"] == topic)
        assert not {i["id"] for i in initial["items"]} & {i["id"] for i in next_block["items"]}

    paired = compare_prerequisite(world, sid, topic, max_answers=1)
    assert paired["prior_events"] == 1
    for arm in (paired["stock"], paired["candidate"]):
        assert arm["fresh_item_ids_at_checkpoint"] == paired["eligible_quiz_count"] - 3
        assert arm["initial"]["proof_checks"] == 1
    assert not paired["candidate"]["rounds"][0]["offered"][0]["rejections"]
    assert paired["candidate"]["submitted"] == 1
    assert len(world.store.events(sid)) == 1


def test_released_dependents_report_their_actual_plan_disposition():
    week = {
        "blocks": [{"micro": "a"}],
        "held": [
            {"micro": "b", "waiting_on": ["other"]},
            {"micro": "still_waiting", "waiting_on": ["target"]},
        ],
        "no_material": ["c"],
        "deferred": ["d"],
    }
    assert _released_dependents(week, "target", {"a", "b", "c", "d", "e", "still_waiting"}) == [
        {"skill": "a", "status": "scheduled", "waiting_on": []},
        {"skill": "b", "status": "held_by_other_prerequisite", "waiting_on": ["other"]},
        {"skill": "c", "status": "no_material", "waiting_on": []},
        {"skill": "d", "status": "deferred", "waiting_on": []},
        {"skill": "e", "status": "absent", "waiting_on": []},
    ]
