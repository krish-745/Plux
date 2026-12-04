"""Offline coverage for the T145 readiness and refusal paths."""
from decimal import Decimal
import json
from pathlib import Path

import pytest

from evals.labels import gather


def test_plan_is_deterministic_and_all_types_wait():
    env = {"LLM_MODEL": "openrouter/system", "JUDGE_MODEL": "openrouter/judge", "JUDGE_EFFORT": "low"}
    plan = gather.plan(env, 120, Decimal("5"))

    assert plan == gather.plan(env, 120, Decimal("5"))
    assert plan["status"] == "WAITING"
    assert plan["configuration_errors"] == []
    assert plan["side_question_candidates"] == 2
    assert plan["target_per_type"] == {"tune": 50, "held-out": 10}
    assert plan["ready"] == {}
    assert set(plan["waiting"]) == set(gather.CALL_TYPES)
    assert plan["planned"] == {"tune": 0, "held-out": 0, "estimated_calls": 0}


def test_pilot_prompt_matching_ignores_dock_prefix_case_and_punctuation():
    assert gather._prompt_key("  /BTW What is a STACK? ") == gather._prompt_key("what is a stack.")


def test_missing_prompt_source_stays_waiting(monkeypatch):
    monkeypatch.setattr(gather, "HERE", Path("/nonexistent-t145-fixtures"))
    plan = gather.plan({}, 120, Decimal("5"))

    assert plan["side_question_candidates"] is None
    assert "inventory unavailable" in plan["waiting"]["side_question"]
    assert plan["planned"]["estimated_calls"] == 0


def test_judge_config_is_required_and_must_differ_from_effective_system_effort():
    system = {"LLM_MODEL": "openrouter/system", "LLM_REASONING_EFFORT": "medium",
              "LLM_EFFORT_BY_CALL": "side_question=high"}
    assert gather.plan(system, 120, Decimal("5"))["configuration_errors"]

    env = {**system, "JUDGE_MODEL": system["LLM_MODEL"], "JUDGE_EFFORT": "high"}
    assert gather.plan(env, 120, Decimal("5"))["configuration_errors"] == [
        "judge and system share a model and effort for side_question"
    ]
    env["JUDGE_MODEL"] = "openai/judge"
    assert gather.plan(env, 120, Decimal("5"))["configuration_errors"] == [
        "judge and system must use the same provider via LiteLLM"
    ]


def test_dry_run_writes_nothing_and_gather_writes_only_a_waiting_receipt(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("LLM_FAKE", "1")
    monkeypatch.setenv("LLM_API_KEY", "sensitive-fixture-key")
    monkeypatch.setenv("LLM_MODEL", "openrouter/system")
    monkeypatch.setenv("JUDGE_MODEL", "openrouter/judge")
    monkeypatch.setenv("JUDGE_EFFORT", "low")
    out = tmp_path / "gather"

    assert gather.main(["--dry-run", "--out", str(out)]) == 0
    planned = json.loads(capsys.readouterr().out)
    assert not out.exists()

    assert gather.main(["--out", str(out)]) == 2
    assert list(out.iterdir()) == [out / "receipt.json"]
    receipt = (out / "receipt.json").read_text()
    assert "sensitive-fixture-key" not in receipt
    assert json.loads(receipt) == {
        **planned, "calls_attempted": 0, "total_usd": "0", "reason": "no eligible judged types"
    }
    assert (out / "receipt.json").stat().st_mode & 0o777 == 0o600
    with pytest.raises(SystemExit) as error:
        gather.main(["--out", str(out)])
    assert error.value.code == 2
    assert (out / "receipt.json").read_text() == receipt


@pytest.mark.parametrize("args", [["--max-calls", "-1"], ["--max-usd", "NaN"], ["--max-usd", "0"]])
def test_invalid_budget_rejected_before_output(tmp_path, args):
    out = tmp_path / "gather"
    with pytest.raises(SystemExit) as error:
        gather.main(["--out", str(out), *args])

    assert error.value.code == 2
    assert not out.exists()
