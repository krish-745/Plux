from types import SimpleNamespace

import pytest

from evals.proof_quality import FirstProofs, _verdict, summarize


def test_first_proof_counts_once_at_the_transition():
    states = iter([(False, False), (False, True), (True, False), (False, True)])
    event = SimpleNamespace(item_id="item", node_id="topic", signal_type="diagnostic_quiz", proof=None)

    def append(event):
        previous, current = next(states)
        return (
            event,
            SimpleNamespace(proficiency_demonstrated=previous),
            SimpleNamespace(proficiency_demonstrated=current),
        )

    observer = FirstProofs(SimpleNamespace(append_event=append))
    for truth in (0.6, 0.79, 0.75, 0.85):
        observer.answers.append(("item", truth))
        observer.record(event)
    assert observer.result() == {
        "events": 4,
        "eligible_evidence": 0,
        "proofs": 1,
        "false_proofs": 1,
        "checks_on_proven_topics": 2,
    }


def test_summary_preserves_zero_denominators_and_rejects_duplicate_rows():
    row = {
        "student": "S026", "simulator": "sim1", "seed": 0, "weeks": 8, "arms": {
            "c": {"proofs": 0, "false_proofs": 0},
            "d": {"proofs": 2, "false_proofs": 1, "unscored_proofs": 1},
        },
    }
    report = summarize([row])
    first, second = report["groups"]
    assert first["false_proven_rate"] is None and first["checks_per_proof"] is None
    assert second["false_proven_rate"] == 0.5 and second["unscored_proofs"] == 1
    assert not report["complete_development_protocol"]
    with pytest.raises(ValueError, match="Duplicate replay"):
        summarize([row, row])


def test_development_verdict_uses_strict_live_bar_and_excludes_undefined_rates():
    live = {"arm": "c", "false_proven_rate": 0.05, "blocked": 0, "unscored_proofs": 0}
    shadow = {**live, "arm": "d"}
    assert _verdict(False, [live, shadow]) == "incomplete"
    assert _verdict(True, [live, shadow]) == "fail"
    assert _verdict(True, [{**live, "false_proven_rate": None}, shadow]) == "inconclusive"
    assert _verdict(True, [{**live, "false_proven_rate": 0.04}, shadow]) == "pass"


def test_final_verifier_uses_the_issued_snapshot_after_decay_and_a_rejected_replan(monkeypatch):
    from evals import proof_quality
    from experiments.prototype_1 import verify

    plan = {"week": {"blocks": [{"micro": "topic"}]}}
    learner = SimpleNamespace(mastery={}, last_day={})
    clock = 0
    states = []
    submissions = iter([{"changed": True}, {"invalid": "rejected"}])
    store = SimpleNamespace(append_event=lambda event: None, planning_states=lambda sid: {"day": clock})

    def advance(sid, days):
        nonlocal clock
        clock += days

    def submit(sid, topic, answers):
        nonlocal clock
        clock += 1
        return next(submissions)

    w = SimpleNamespace(
        store=store, kg=object(), buddy=SimpleNamespace(rules={}), advance=advance, submit_block=submit,
        latest=lambda sid: (1, plan), profile=lambda sid: object(), states=store.planning_states,
    )
    monkeypatch.setattr(proof_quality, "_clone_student", lambda *args: "cloned")
    monkeypatch.setattr(proof_quality, "_drop_student", lambda *args: None)
    monkeypatch.setattr(proof_quality, "make_student", lambda *args: learner)
    monkeypatch.setattr(proof_quality, "ShadowProofs", lambda *args: SimpleNamespace(result=dict))
    monkeypatch.setattr(proof_quality, "graded_block", lambda *args: ([{}], []))
    monkeypatch.setattr(verify, "verify_plan", lambda plan, profile, kg, snapshot, rules: states.append(snapshot) or [])

    result = proof_quality.replay(w, None, "test", {}, 0, "sim1", weeks=2)

    assert clock == 16 and states == [{"day": 1}]
    assert result["invalid_plans"] == 1
    assert result["final_verifier_violations"] == []
