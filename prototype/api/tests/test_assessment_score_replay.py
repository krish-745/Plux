"""Replay one trusted assessment correction from the same stored learner snapshot (T059)."""

import json
import sqlite3
from contextlib import closing
from copy import deepcopy

from experiments.prototype_1 import verify
from experiments.prototype_1.schemas import EvidenceEvent
from prototype.api import db, kg_read
from prototype.api.engine import world

LEARNER = "S026"
SKILL = "memory_hierarchy"
TRUSTED = {"machine-checked", "person-checked", "calibrated"}


def _record_assessment(client, plan, *, correct=False):
    for block in plan["week"]["blocks"]:
        if block["micro"] != SKILL:
            continue
        for item in block["items"]:
            if item["activity"] != "quiz_item":
                continue
            question = kg_read.question_id(item["id"])
            with db.cursor() as cursor:
                cursor.execute("SELECT trust, needs_figure FROM kg_questions WHERE id = %s", (question,))
                row = cursor.fetchone()
            if row is None or row["needs_figure"] or row["trust"] not in TRUSTED:
                continue
            key = kg_read.key_for(question)
            if key is None or not key[0].gradable or key[0].format != "mcq":
                continue
            response = min(key[0].correct) if correct else next(
                index for index in range(len(key[1]["options"])) if index not in key[0].correct
            )
            answer = client.post(f"/api/students/{LEARNER}/blocks/{SKILL}/answers", json={
                "answers": [{"item_id": item["id"], "response": response, "seconds": 30}],
            })
            assert answer.status_code == 200, answer.text
            assert answer.json()["recorded"] == 1
            assert answer.json()["results"][0]["correct"] is correct
            return item["id"]
    raise AssertionError("The seed plan has no trusted gradable assessment for the replay skill")


def _read_stored_result(path):
    with closing(sqlite3.connect(path)) as persisted:
        answer_rows = persisted.execute(
            "SELECT payload_json FROM evidence_log WHERE student_id = ? ORDER BY event_id", (LEARNER,),
        ).fetchall()
        version, plan = persisted.execute(
            "SELECT version, plan_json FROM plan_versions WHERE student_id = ? ORDER BY version DESC LIMIT 1",
            (LEARNER,),
        ).fetchone()
    return [EvidenceEvent.model_validate_json(row[0]) for row in answer_rows], (version, json.loads(plan))


def _replay(client, score):
    assert client.post("/api/admin/reset").status_code == 200
    w = world()
    item_id = _record_assessment(client, w.latest(LEARNER)[1])
    events, (version, before) = _read_stored_result(w.path)
    assert len(events) == 1
    event = events[0]
    assert (event.node_id, event.item_id, event.raw_score) == (SKILL, item_id, 0)
    profile, before_states, clock = w.profile(LEARNER), w.states(LEARNER), w.clock(LEARNER)
    assert not verify.verify_plan(before, profile, w.kg, before_states, w.buddy.rules)

    request = {"student_id": LEARNER, "event_id": event.event_id, "score": score}
    edit = client.post("/api/admin/edit/score", json=request)
    assert edit.status_code == 200, edit.text
    audit = edit.json()["audit"]
    assert audit["before"] == {"event_id": event.event_id, "score": 0}
    assert audit["after"] == {"event_id": event.event_id, "score": score}
    assert f"Score of answer {event.event_id}" in audit["what"] and f"0 to {score}" in audit["what"]

    stored, (new_version, after) = _read_stored_result(w.path)
    assert stored == [event.model_copy(update={"raw_score": score})]
    assert (w.profile(LEARNER), w.clock(LEARNER)) == (profile, clock)
    states = w.states(LEARNER)
    assert {name for name in states if states[name] != before_states[name]} == {SKILL}
    assert states[SKILL].assessments_taken == before_states[SKILL].assessments_taken == 1
    assert not states[SKILL].proficiency_demonstrated
    assert not verify.verify_plan(after, profile, w.kg, states, w.buddy.rules)
    assert w.buddy.llm is None

    bad = deepcopy(after)
    bad["week"]["blocks"][0]["items"][0]["minutes"] = after["week"]["budget_minutes"] + 1
    assert any("budget" in violation for violation in verify.verify_plan(bad, profile, w.kg, states, w.buddy.rules))

    retry = client.post("/api/admin/edit/score", json=request)
    assert retry.status_code == 422 and "already" in retry.json()["detail"]
    assert _read_stored_result(w.path) == (stored, (new_version, after))

    if new_version != version:
        change = client.get(f"/api/students/{LEARNER}/changes/{new_version}")
        assert change.status_code == 200
        assert f"event {event.event_id} to {score}" in change.json()["reason"]
    return (event, version, before, profile, before_states, clock), (new_version, after, states[SKILL])


def test_lower_and_stronger_score_corrections_from_one_snapshot(client, monkeypatch):
    monkeypatch.setenv("ENGINE2_SHADOW", "0")
    weak = _replay(client, 10)
    strong = _replay(client, 95)
    assert weak == _replay(client, 10)
    assert strong == _replay(client, 95)
    baseline, (weak_version, weak_plan, weak_state) = weak
    assert strong[0] == baseline
    _, version, original_plan, *_ = baseline
    strong_version, strong_plan, strong_state = strong[1]
    assert (weak_version, weak_plan) == (version, original_plan)
    assert strong_version == version + 1
    assert {key for key in original_plan if strong_plan[key] != original_plan[key]} == {"week"}
    assert strong_state.p_mastery > weak_state.p_mastery
    assert len(strong_state.passed_items) == 1 and not weak_state.passed_items


def test_prerequisite_check_serves_the_remaining_unpassed_item(client, monkeypatch):
    monkeypatch.setenv("ENGINE2_SHADOW", "0")
    assert client.post("/api/admin/reset").status_code == 200
    w = world()
    for _ in range(7):
        _record_assessment(client, w.latest(LEARNER)[1])
    first = _record_assessment(client, w.latest(LEARNER)[1], correct=True)
    second = _record_assessment(client, w.latest(LEARNER)[1], correct=True)
    state = w.states(LEARNER)[SKILL]
    assert state.passed_items == [first, second] and not state.proficiency_demonstrated

    plan = w.latest(LEARNER)[1]
    block = next(block for block in plan["week"]["blocks"] if block["micro"] == SKILL)
    assert block["reason"] == "BRIDGE_VERIFY"
    served = client.get(f"/api/students/{LEARNER}/blocks/{SKILL}")
    assert served.status_code == 200
    [question] = served.json()["questions"]
    assert question["item_id"] not in state.passed_items and not question["done"]

    third = _record_assessment(client, plan, correct=True)
    assert third == question["item_id"]
    assert w.states(LEARNER)[SKILL].passed_items == [first, second, third]
    events, (_, stored_plan) = _read_stored_result(w.path)
    assert len(events) == 10 and events[-1].item_id == third
    assert not verify.verify_plan(stored_plan, w.profile(LEARNER), w.kg, w.states(LEARNER), w.buddy.rules)
