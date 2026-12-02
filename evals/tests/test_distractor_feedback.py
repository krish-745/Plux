import json
from pathlib import Path

from bank.families.priority_remaining.gen import generate
from evals.distractor_feedback import audit, main
from kg.gates.keygates import stored


FIXTURE = Path(__file__).parent / "fixtures" / "distractor_feedback.jsonl"


def test_diagnostic_fixture(capsys):
    main([str(FIXTURE)])
    output = capsys.readouterr().out
    main([str(FIXTURE)])
    assert capsys.readouterr().out == output
    report = json.loads(output)

    assert report["summary"] == {
        "items": 6,
        "non_mcq_items": 1,
        "unauditable_mcq_items": 1,
        "audited_mcq_items": 4,
        "wrong_choices": 12,
        "questions_with_reuse": 2,
        "questions_with_all_wrong_reused": 1,
        "reused_wrong_choices": 5,
        "questions_with_missing": 2,
        "missing_wrong_choices": 4,
    }
    assert report["unauditable_mcq_ids"] == ["invalid_key"]
    assert report["findings"] == [
        {"id": "absent", "missing_options": ["A", "B", "C"], "reused_option_groups": []},
        {"id": "mixed", "missing_options": ["D"], "reused_option_groups": [["B", "C"]]},
        {"id": "reused", "missing_options": [], "reused_option_groups": [["A", "C", "D"]]},
    ]


def test_short_reasons_and_case_sensitive_explanations():
    item = {
        "id": "case_sensitive",
        "format": "mcq",
        "options": ["x", "y", "z", "X"],
        "answer": "B",
        "distractor_reasons": ["The identifier is `x`.", "The identifier is `x`.", "The identifier is `X`."],
    }
    assert audit([item])["findings"] == [
        {"id": "case_sensitive", "missing_options": ["D"], "reused_option_groups": []},
    ]


def test_priority_remaining_audit_matches_in_memory_generator():
    committed_report = audit(stored("priority_remaining"))
    assert committed_report == audit(generate())
    assert committed_report["summary"]["audited_mcq_items"] == 300
    assert committed_report["summary"]["wrong_choices"] == 900
