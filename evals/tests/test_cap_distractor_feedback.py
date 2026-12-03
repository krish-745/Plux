import json
from pathlib import Path

from bank.families.priority_remaining.gen import generate
from evals.distractor_feedback import CHOICES, audit


FIXTURE = Path(__file__).parent / "fixtures" / "cap_distractor_feedback.json"


def test_cap_distractor_feedback_pilot():
    feedback = json.loads(FIXTURE.read_text(encoding="utf-8"))
    before = [
        item for item in generate()
        if any(target["skill"] == "cap_theorem" for target in item["tests"])
    ]
    assert len(before) == len(feedback) == 6
    assert {item["id"] for item in before} == feedback.keys()

    after = []
    for item in before:
        options = item["options"]
        correct = options[CHOICES.index(item["answer"])]
        reasons = feedback[item["id"]]
        assert reasons.keys() == set(options) - {correct}
        updated_reasons = [
            "" if option == correct else reasons[option] for option in options
        ]
        after.append({**item, "distractor_reasons": updated_reasons})

    baseline = audit(before)
    assert baseline["summary"] == {
        "items": 6,
        "non_mcq_items": 0,
        "unauditable_mcq_items": 0,
        "audited_mcq_items": 6,
        "wrong_choices": 18,
        "questions_with_reuse": 6,
        "questions_with_all_wrong_reused": 6,
        "reused_wrong_choices": 18,
        "questions_with_missing": 0,
        "missing_wrong_choices": 0,
    }
    assert audit(after) == {
        "summary": {
            **baseline["summary"],
            "questions_with_reuse": 0,
            "questions_with_all_wrong_reused": 0,
            "reused_wrong_choices": 0,
        },
        "findings": [],
        "unauditable_mcq_ids": [],
    }
