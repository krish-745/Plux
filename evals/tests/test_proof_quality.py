from types import SimpleNamespace

import pytest

from evals.proof_quality import FirstProofs, summarize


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
