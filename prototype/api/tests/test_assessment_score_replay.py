"""Replay one trusted assessment correction from the same stored learner snapshot (T059)."""

import json
from copy import deepcopy

import pytest

from evals.adobe import receipt
from experiments.prototype_1_3 import kt_engine, settings, verify
from experiments.prototype_1_3.schemas import EvidenceEvent
from prototype.api import db, kg_read
from prototype.api.engine import world

pytestmark = pytest.mark.usefixtures("preset_d019")  # written against D019 (trusted fast-K proof); see conftest

LEARNER = "S026"
SKILL = "memory_hierarchy"
TRUSTED = {"machine-checked", "person-checked", "calibrated"}


@pytest.fixture(autouse=True)
def _whole_week(monkeypatch):
    """S026's reset week can fall in an exam or fest week, where the calendar keeps only a short block and the
    answer route refuses the rest. This file tests score replay, not the calendar, so every planned block stays open."""
    from prototype.api.engine import World

    monkeypatch.setattr(World, "calendar_blocks", lambda self, sid, week, context=None: (week["blocks"], []))


def _select_preset(monkeypatch, w, preset):
    monkeypatch.setattr(w, "preset", preset)
    monkeypatch.setattr(settings, "ACTIVE", dict(settings.PRESETS[preset]))


def _record_assessment(client, plan, *, correct=False, exclude=()):
    for block in plan["week"]["blocks"]:
        if block["micro"] != SKILL:
            continue
        for item in block["items"]:
            if item["activity"] != "quiz_item" or item["id"] in exclude:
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


def _read_stored_result():
    with db.cursor() as persisted:
        answer_rows = persisted.execute(
            "SELECT payload_json FROM engine.evidence_log WHERE student_id = %s ORDER BY event_id", (LEARNER,),
        ).fetchall()
        plan = persisted.execute(
            "SELECT version, plan_json FROM engine.plan_versions WHERE student_id = %s ORDER BY version DESC LIMIT 1",
            (LEARNER,),
        ).fetchone()
    return [EvidenceEvent.model_validate_json(row["payload_json"]) for row in answer_rows], (
        plan["version"], json.loads(plan["plan_json"]),
    )


def _replay(client, score):
    assert client.post("/api/admin/reset").status_code == 200
    w = world()
    item_id = _record_assessment(client, w.latest(LEARNER)[1])
    events, (version, before) = _read_stored_result()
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

    stored, (new_version, after) = _read_stored_result()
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
    assert _read_stored_result() == (stored, (new_version, after))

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
    initial = w.latest(LEARNER)[1]
    first = _record_assessment(client, initial, correct=True)
    block = next(block for block in initial["week"]["blocks"] if block["micro"] == SKILL)
    repeated = next(item for item in block["items"] if item["id"] == first)
    for _ in range(7):
        w.submit_block(LEARNER, SKILL, [{"item": repeated, "correct": False, "attempts": 1, "minutes": 0.5}])
    second = _record_assessment(client, w.latest(LEARNER)[1], correct=True, exclude={first})
    state = w.states(LEARNER)[SKILL]
    assert state.passed_items == [first, second] and not state.proficiency_demonstrated
    rule = settings.ACTIVE["proof_rule"]
    if rule == "trusted_fast_elo":
        assert state.proof_checks == 2
        assert state.proof_passed_questions == [kg_read.question_id(item) for item in (first, second)]
    elif rule == "confident_elo":
        assert state.assessments_taken == 9 and state.consecutive_misses == 0
        assert kt_engine.confident_low(state) < settings.CONF_BAR
    else:
        assert rule == "bar_elo"
        assert state.assessments_taken == 9 and state.consecutive_misses == 0
        assert kt_engine.sigmoid(state.elo_theta) < settings.ELO_PROVEN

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
    events, (_, stored_plan) = _read_stored_result()
    assert len(events) == 10
    last = events[-1]
    assert (last.item_id, last.signal_type, last.raw_score, last.attempts) == (third, "diagnostic_quiz", 100, 1)
    if rule == "trusted_fast_elo":
        assert last.proof and last.proof.eligible and last.proof.strong
    elif rule == "confident_elo":
        assert last.proof and last.proof.eligible and last.proof.confident_eligible
    else:
        assert last.proof is None
    assert not verify.verify_plan(stored_plan, w.profile(LEARNER), w.kg, w.states(LEARNER), w.buddy.rules)


def test_proposed_answer_remains_practice_after_trust_and_score_change(client, monkeypatch):
    monkeypatch.setenv("ENGINE2_SHADOW", "0")
    w = world()
    # The bank-trust snapshot and practice-only handling belong to trusted_fast_elo.
    _select_preset(monkeypatch, w, "d019")
    assert client.post("/api/admin/reset").status_code == 200
    path = f"/api/students/{LEARNER}/blocks/{SKILL}"
    block = client.get(path).raise_for_status().json()
    item = next(q for q in block["questions"] if q["gradable"] and q["format"] == "mcq")
    qid = item["question_id"]
    key, record = kg_read.key_for(qid)
    with db.cursor() as cursor:
        cursor.execute("SELECT trust FROM kg_questions WHERE id = %s", (qid,))
        original_trust = cursor.fetchone()["trust"]
        assert original_trust in TRUSTED
        cursor.execute("UPDATE kg_questions SET trust = 'proposed' WHERE id = %s", (qid,))
    try:
        wrong = next(index for index in range(len(record["options"])) if index not in key.correct)
        submit = client.post(f"{path}/answers", json={
            "answers": [{"item_id": item["item_id"], "response": wrong, "seconds": 30}],
        }).raise_for_status().json()
        assert submit["recorded"] == 1
    finally:
        with db.cursor() as cursor:
            cursor.execute("UPDATE kg_questions SET trust = %s WHERE id = %s", (original_trust, qid))

    [original], _ = _read_stored_result()
    assert original.proof.trust == "proposed" and not original.proof.eligible
    edit = client.post("/api/admin/edit/score", json={
        "student_id": LEARNER, "event_id": original.event_id, "score": 95,
    })
    assert edit.status_code == 200, edit.text
    [corrected], _ = _read_stored_result()
    assert corrected == original.model_copy(update={"raw_score": 95})
    state = w.states(LEARNER)[SKILL]
    assert state.assessments_taken == 1 and state.last_y_eff > 0.9
    assert state.proof_checks == 0 and state.elo_theta == 0 and not state.passed_items


def test_d019_rebuilds_existing_state_without_assigning_trust_to_old_events(client, monkeypatch):
    monkeypatch.setenv("ENGINE2_SHADOW", "0")
    w = world()
    _select_preset(monkeypatch, w, "d017")
    assert client.post("/api/admin/reset").status_code == 200
    assert w.store.proof_preset() == "d017"
    _record_assessment(client, w.latest(LEARNER)[1], correct=True)
    assert len(w.store.state(LEARNER, SKILL).passed_items) == 1
    [legacy], _ = _read_stored_result()
    assert legacy.proof is None
    _select_preset(monkeypatch, w, "d019")
    assert w._upgrade_proof_states() == [LEARNER]
    assert w.store.proof_preset() == "d019"

    state = w.store.state(LEARNER, SKILL)
    assert state.assessments_taken == 1 and state.last_y_eff >= 0.9
    assert state.elo_theta == 0 and not state.passed_items and not state.proficiency_demonstrated
    persisted = _read_stored_result()
    assert persisted[0] == [legacy]
    assert w._upgrade_proof_states() == []
    assert _read_stored_result() == persisted
    assert client.get("/api/admin/status").raise_for_status().json()["engine"] == {
        "preset": "d019", "proof_rule": "trusted_fast_elo",
    }


def test_score_correction_crosses_proof_and_moves_a_dependent_from_the_same_snapshot(
    client, monkeypatch, record_property,
):
    monkeypatch.setenv("ENGINE2_SHADOW", "0")
    dependent = "cache_basics"
    route = f"/api/students/{LEARNER}/blocks/{SKILL}"
    rule = settings.ACTIVE["proof_rule"]
    evidence_field = {
        "bar_elo": "passed_items",
        "confident_elo": "passed_items",
        "trusted_fast_elo": "proof_passed_questions",
    }[rule]

    def replay(score):
        assert client.post("/api/admin/reset").status_code == 200
        w = world()
        assert SKILL in w.kg.prereqs(dependent)
        max_answers = 40
        for answers in range(1, max_answers + 1):
            if answers > 1 and (answers - 1) % 3 == 0:
                w.advance(LEARNER, 7)
            block = client.get(route).raise_for_status().json()
            done = {q["item_id"] for q in block["questions"] if q["done"]}
            _record_assessment(client, w.latest(LEARNER)[1], correct=True, exclude=done)
            state = w.states(LEARNER)[SKILL]
            if state.proficiency_demonstrated:
                break
        else:
            raise AssertionError(f"{SKILL} did not become Proven under {rule} after {max_answers} correct answers: {state}")
        record_property("answers_to_proof", answers)
        events, (_, proven_plan) = _read_stored_result()
        assert len(events) == answers
        assert len(set(getattr(state, evidence_field))) >= 2
        assert SKILL not in {block["micro"] for block in proven_plan["week"]["blocks"]}
        event = events[-1]
        edit_path = "/api/admin/edit/score"
        edit = {"student_id": LEARNER, "event_id": event.event_id}
        assert client.post(edit_path, json={**edit, "score": 50}).status_code == 200
        profile, clock = w.profile(LEARNER), w.clock(LEARNER)
        baseline = (_read_stored_result(), profile, clock, w.states(LEARNER))
        result = client.post(edit_path, json={**edit, "score": score}).raise_for_status().json()
        assert f"50 to {score}" in result["audit"]["what"]

        stored, (version, plan) = _read_stored_result()
        assert stored[:-1] == events[:-1] and stored[-1] == event.model_copy(update={"raw_score": score})
        assert w.profile(LEARNER) == profile and w.clock(LEARNER) == clock
        states = w.states(LEARNER)
        assert {key for key in states if states[key] != baseline[3][key]} == {SKILL}
        initial_plan = baseline[0][1][1]
        assert {key for key in initial_plan if initial_plan[key] != plan[key]} <= {"week"}
        violations = verify.verify_plan(plan, profile, w.kg, states, w.buddy.rules)
        assert violations == [] and w.buddy.llm is None
        card = client.get(f"/api/students/{LEARNER}/changes/{version}").raise_for_status().json()
        assert f"event {event.event_id} to {score}" in card["reason"]
        assert client.post(edit_path, json={**edit, "score": score}).status_code == 422
        assert _read_stored_result() == (stored, (version, plan))
        if score == 10:
            assert SKILL in [block["micro"] for block in plan["week"]["blocks"]], plan["week"]
            practice = client.get(route).raise_for_status().json()
            assert practice["support"] == "guided" and practice["reason_words"]
        topics = [block["micro"] for block in plan["week"]["blocks"]]
        state = states[SKILL]
        return receipt(
            baseline, (stored, version, plan, state), card["reason"], verifier_violations=violations,
            score=score, proven=state.proficiency_demonstrated, mastery=state.p_mastery, week_topics=topics,
        )

    weak, strong = replay(10), replay(95)
    assert weak == replay(10) and strong == replay(95)
    assert weak["snapshot_sha256"] == strong["snapshot_sha256"]
    assert not weak["proven"] and strong["proven"] and weak["mastery"] < strong["mastery"]
    assert SKILL in weak["week_topics"] and SKILL not in strong["week_topics"]
    weak_topics, strong_topics = weak["week_topics"], strong["week_topics"]
    # The weak plan can fit both cards when it schedules the prerequisite first.
    weak_position = len(weak_topics)
    if dependent in weak_topics:
        weak_position = weak_topics.index(dependent)
        assert weak_topics.index(SKILL) < weak_position
    assert strong_topics.index(dependent) < weak_position
    record_property("adobe_5", weak)
    record_property("adobe_6", strong)
