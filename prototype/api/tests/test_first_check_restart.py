"""T135 on the real API, bank, and PostgreSQL engine."""

import hashlib
import json

from prototype.api.tests.test_onboarding import ANSWER_FIELDS, _finish, _right, _run_check, _start


def _plan_hash(w, sid):
    return hashlib.sha256(json.dumps(w.latest(sid)[1], sort_keys=True).encode()).hexdigest()


def test_first_check_is_short_and_deterministically_calibrates_the_plan(client):
    from prototype.api.engine import world

    w = world()

    def first_check(answer):
        draft = _start(client, semester=1, claims={})
        asked, end = _run_check(client, draft, answer)
        assert len(asked) == end["progress"]["cap"] == 3
        sid = _finish(client, draft)["student_id"]
        evidence = w.store.events(sid)
        assert len(evidence) == 3
        assert len({event.node_id for event in evidence}) == 3
        for event in evidence:
            state = w.states(sid)[event.node_id]
            assert not state.proficiency_demonstrated and not state.passed_items
        topic = evidence[0].node_id
        return [item for _, item, _ in asked], topic, w.states(sid)[topic].p_mastery, _plan_hash(w, sid)

    right = first_check("right")
    miss = first_check("dont_know")
    assert first_check("right") == right
    assert right[:2] == miss[:2]
    assert right[2] > miss[2]
    assert right[3] != miss[3]


def test_restart_at_fourteen_days_keeps_proof_and_all_prior_evidence(client, monkeypatch):
    from experiments.prototype_1_3 import settings
    from experiments.prototype_1_3.schemas import EvidenceEvent
    from prototype.api import kg_read, onboarding, planlog
    from prototype.api.engine import world

    w = world()
    monkeypatch.setattr(w, "preset", "d017")
    monkeypatch.setattr(settings, "ACTIVE", dict(settings.PRESETS["d017"]))
    draft = _start(client, claims={})
    assert client.post(f"/api/onboarding/{draft}/check/skip").status_code == 200
    sid = _finish(client, draft)["student_id"]
    path = f"/api/students/{sid}/restart"
    today = f"/api/students/{sid}/today"
    goal = w.kg.goals[w.profile(sid).goal_id]
    topic, items = next((t, i) for t, i in sorted(onboarding.trusted_items_by_micro(w).items())
                        if t in goal.targets and len({item.question_id for item in i}) >= 5)
    assert kg_read.question_id(items[0].item_id) != kg_read.question_id(items[1].item_id)
    # A second, untouched leaf has separately earned D017 proof.
    other, other_items = next((t, i) for t, i in sorted(onboarding.trusted_items_by_micro(w).items())
                              if t != topic and t not in goal.targets and len(i) >= 2)
    for n in range(20):
        w.store.append_event(EvidenceEvent(event_id=0, student_id=sid, node_id=other,
                                           item_id=other_items[n % 2].item_id, signal_type="active_exercise",
                                           raw_score=100, timestamp_days=1))
    w.store.append_event(EvidenceEvent(event_id=0, student_id=sid, node_id=topic,
                                       item_id=items[0].item_id, signal_type="active_exercise",
                                       raw_score=0, timestamp_days=1))
    assert w.store.state(sid, other).proficiency_demonstrated
    old_events = w.store.events(sid)
    old_states = w.store.states(sid)
    w.set_clock(sid, 14.99)
    assert client.get(path).json()["status"] == "not_due"
    assert client.get(today).json()["restart"] is None

    w.set_clock(sid, 15)
    offer = client.get(path).json()
    assert offer == client.get(today).json()["restart"]
    assert offer["status"] == "ready" and offer["topic"] == topic
    assert len(offer["questions"]) == 3
    assert len({kg_read.question_id(q["item_id"]) for q in offer["questions"]}) == 3
    assert all(not (ANSWER_FIELDS & set(q)) for q in offer["questions"])
    assert items[0].item_id not in {q["item_id"] for q in offer["questions"]}
    answers = [{"item_id": q["item_id"], "response": _right(q["item_id"])} for q in offer["questions"]]
    body = {"check_id": offer["check_id"], "answers": answers}
    rejected = client.post(path, json={**body, "answers": [answers[0]] * 3})
    assert rejected.status_code == 422 and w.store.events(sid) == old_events
    result = client.post(path, json=body)
    assert result.status_code == 200, result.text
    payload = result.json()
    assert payload["right"] == 3 and payload["change"]
    after = w.store.events(sid)
    assert after[:len(old_events)] == old_events and len(after) == len(old_events) + 3
    assert all(e.node_id == topic for e in after[len(old_events):])
    assert w.store.state(sid, other) == old_states[other]
    assert w.states(sid)[topic].p_mastery > old_states[topic].p_mastery
    assert not w.states(sid)[topic].proficiency_demonstrated
    assert w.states(sid)[topic].passed_items == old_states[topic].passed_items
    assert all(state == old_states[t] for t, state in w.store.states(sid).items() if t != topic)
    assert client.post(path, json=body).json() == payload
    assert w.store.events(sid) == after
    entries = client.get(f"/api/students/{sid}/plan-log").json()["entries"]
    entry = next(e for e in entries if e["version"] == payload["version"])
    assert entry["kind"] == "restart"
    assert entry["can_put_back"] == ("restart" in planlog.INVERSE_KINDS)
    assert w.store.replay(sid)[other].proficiency_demonstrated
