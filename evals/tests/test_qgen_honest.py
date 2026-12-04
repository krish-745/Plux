from __future__ import annotations

import pytest

from evals.qgen import run
from evals.qgen import build_g1
from evals.qgen.validate_judge import corrected_pass_rate, make_split, validate_evaluator, wilson


def test_wilson_interval_contains_point_estimate() -> None:
    lo, hi = wilson(8, 10)
    assert 0 <= lo <= 0.8 <= hi <= 1


def test_g1_reports_not_run_separately(monkeypatch) -> None:
    rows = [{"id": "a"}, {"id": "b"}, {"id": "c"}]
    monkeypatch.setattr(build_g1, "load", lambda: rows)
    answers = iter([True, "not_run", None])
    monkeypatch.setattr(build_g1, "solve", lambda model, row: next(answers))
    result = run.g1(object())
    assert result["status"] == "INCOMPLETE"
    assert result["answered"] == 1
    assert result["not_run"] == 1
    assert result["errored"] == 1
    assert result["agree"] == 1.0
    assert len(result["agree_ci"]) == 2


def test_validate_evaluator_withholds_test_and_corrects_rate() -> None:
    rows = [
        {"id": "1", "label": "Pass", "judge": "Pass", "split": "train"},
        {"id": "2", "label": "Pass", "judge": "Fail", "split": "dev"},
        {"id": "3", "label": "Fail", "judge": "Fail", "split": "test"},
    ]
    metrics = validate_evaluator(rows)
    assert set(metrics) == {"train", "dev"}
    assert corrected_pass_rate(0.5, 0.8, 0.9) == pytest.approx(0.4 / 0.7)


def test_citation_metadata_can_live_on_item() -> None:
    from experiments.preSeededQuestionGeneration import verify_code

    status, _ = verify_code.reference_citation_status(
        {"url": "https://example.test/source"},
        {"verified_quote": True, "verified_on": "2026-12-04"},
    )
    assert status == "verified"


def test_make_split_is_stratified_and_reproducible() -> None:
    rows = [
        {"id": str(i), "label": "Pass" if i % 2 else "Fail", "judge": "Pass", "split": "train"}
        for i in range(20)
    ]
    first = make_split(rows, seed=42)
    second = make_split(rows, seed=42)
    assert [r["split"] for r in first] == [r["split"] for r in second]
    assert {r["split"] for r in first} == {"train", "dev", "test"}
