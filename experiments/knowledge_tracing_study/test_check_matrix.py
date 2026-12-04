import pytest

from experiments.knowledge_tracing_study.check_matrix import validate
from experiments.knowledge_tracing_study.extended_factorial import arms


def test_missing_or_duplicate_configuration_fails():
    from dataclasses import asdict

    rows = [
        {
            "arm": asdict(arm),
            "n": 1,
            "fresh_accuracy": 0.5,
            "fresh_expected_accuracy": 0.5,
            "online_brier": 0.25,
            "first_proofs": 0,
            "first_proofs_below_toy_cutoff": 0,
        }
        for arm in arms()
    ]
    report = {
        "summaries": rows,
        "config": {"seeds": [1], "families": ["continuous"], "memories": ["power"]},
        "counts": {"runs": len(rows)},
    }
    assert validate(report)["configurations"] == len(rows)
    report["summaries"][0] = report["summaries"][1]
    with pytest.raises(ValueError, match="missing, duplicate"):
        validate(report)
