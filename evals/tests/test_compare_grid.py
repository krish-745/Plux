import json
import subprocess
import sys
from decimal import Decimal
from types import SimpleNamespace

import pytest

from evals.compare.__main__ import HERE
from evals.compare.budget import Limits
from evals.compare.cells import CALL_TYPES, EFFORTS, load_cells, parse_cells
from evals.compare.run import ScriptedProvider, run_grid


def test_example_grid_runs_end_to_end(tmp_path):
    config = HERE / "compare.example.yaml"
    cells = load_cells(config)
    assert len(cells) == 12
    models = {cell["model"] for cell in cells}
    assert len(models) == 4
    assert {(cell["model"], cell["effort"]) for cell in cells} == {
        (model, effort) for model in models for effort in EFFORTS
    }
    assert all(model.startswith("placeholder/") for model in models)

    subprocess.run([sys.executable, "-m", "evals.compare", "--fake", "--config", str(config),
                    "--out", str(tmp_path)], cwd=HERE.parents[1], check=True)
    report = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert report["status"] == "COMPLETE"
    assert report["mode"] == "fake"
    assert report["total_cost_usd"] == 0
    assert len(report["rows"]) == 12 * len(CALL_TYPES)
    assert {row["call_type"] for row in report["rows"]} == set(CALL_TYPES)

    reply = report["rows"][0]
    assert reply["arms"]["guided"]["quality"] == 1
    assert reply["arms"]["plain_prompt"]["quality"] == 0
    assert reply["arms"]["no_model"]["total_tokens"] == 0
    assert reply["lift"] == {"vs_plain_prompt": 1, "vs_no_model": 0}
    for row in report["rows"]:
        for metrics in row["arms"].values():
            assert metrics["latency_ms"] >= 0
            assert metrics["total_tokens"] == metrics["input_tokens"] + metrics["output_tokens"]
            assert metrics["cost_usd"] == 0
    markdown = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "Lift vs plain" in markdown and "Lift vs no model" in markdown
    assert "UNSUPPORTED" in markdown


def test_unsupported_cell_never_calls_provider(monkeypatch):
    cells = [{"model": "placeholder/unsupported", "effort": "high", "supported": False}]
    provider = ScriptedProvider()

    def unexpected_completion(**kwargs):
        raise AssertionError(f"unsupported cell invoked provider: {kwargs}")

    monkeypatch.setattr(provider, "complete", unexpected_completion)
    report = run_grid(cells, Limits(1000, Decimal(1), Decimal(1)), provider)
    assert [row["status"] for row in report["rows"]] == ["UNSUPPORTED"] * len(CALL_TYPES)
    assert all(row["arms"] == {} and row["lift"] is None for row in report["rows"])


def test_none_effort_cell_valid_when_unsupported_and_reported_unsupported(monkeypatch):
    cells = parse_cells({"cells": [{"model": "placeholder/alpha", "effort": "none", "supported": False}]})
    assert cells == [{"model": "placeholder/alpha", "effort": "none", "supported": False}]
    provider = ScriptedProvider()

    def unexpected_completion(**kwargs):
        raise AssertionError(f"unsupported none-effort cell invoked provider: {kwargs}")

    monkeypatch.setattr(provider, "complete", unexpected_completion)
    report = run_grid(cells, Limits(1000, Decimal(1), Decimal(1)), provider)
    assert [row["status"] for row in report["rows"]] == ["UNSUPPORTED"] * len(CALL_TYPES)
    assert all(row["effort"] == "none" and row["arms"] == {} and row["lift"] is None for row in report["rows"])


def test_none_effort_cell_rejected_when_marked_supported():
    with pytest.raises(ValueError, match="none"):
        parse_cells({"cells": [{"model": "placeholder/alpha", "effort": "none", "supported": True}]})


def test_judge_import_failure_keeps_deterministic_quality(monkeypatch):
    monkeypatch.setitem(sys.modules, "evals.judge.gate", None)
    cells = [{"model": "placeholder/test", "effort": "low", "supported": True}]
    report = run_grid(cells, Limits(1000, Decimal(1), Decimal(1)), ScriptedProvider())
    assert report["judge"]["status"] == "UNAVAILABLE"
    guided = report["rows"][0]["arms"]["guided"]
    assert guided["quality"] == 1 and guided["judge_score"] is None


def test_judge_runs_only_after_calibration_and_a_hard_check_pass(monkeypatch):
    calls = []
    labels = [{"human_label": str(i % 2), "model_label": str(i % 2)} for i in range(50)]
    gate = SimpleNamespace(available=False, kappa=0.5, n=50, reason="fixture calibration")

    def judge_status(provided, min_kappa, min_n):
        assert (provided, min_kappa, min_n) == (labels, 0.6, 50)
        return gate

    def judge(call_type, text):
        calls.append((call_type, text))
        return 0.75

    monkeypatch.setitem(sys.modules, "evals.judge.gate", SimpleNamespace(judge_status=judge_status))
    cells = [{"model": "placeholder/test", "effort": "medium", "supported": True}]
    limits = Limits(1000, Decimal(1), Decimal(1))
    report = run_grid(cells, limits, ScriptedProvider(), labels=labels, judge=judge)
    assert report["judge"]["status"] == "UNAVAILABLE" and calls == []

    gate.available = True
    gate.kappa = 0.8
    report = run_grid(cells, limits, ScriptedProvider(), labels=labels, judge=judge)
    assert report["judge"]["status"] == "AVAILABLE" and calls
    arms = report["rows"][0]["arms"]
    assert arms["guided"]["judge_score"] == 0.75
    assert arms["plain_prompt"]["judge_score"] is None
