import json
from decimal import Decimal

import pytest
import yaml

from evals.compare import __main__ as cli
from evals.compare.budget import Limits, live_provider, require_approval
from evals.compare.cells import load_cells, load_mapping
from evals.compare.run import ScriptedProvider


def test_live_refuses_missing_approval(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "APPROVAL", tmp_path / "budget.approved.yaml")
    assert cli.main(["--live", "--out", str(tmp_path)]) == 1
    error = capsys.readouterr().err
    assert "REFUSED" in error and "missing budget.approved.yaml" in error
    assert not (tmp_path / "report.json").exists()


@pytest.mark.parametrize(("override", "message"), [
    ({}, "live provider wiring waits for the approved agent"),
    ({"approved_cells": [{"model": "synthetic/test", "effort": "none"},
                         {"model": "synthetic/test", "effort": "low"}]},
     "live provider wiring waits for the approved agent"),
    ({"approver_role": "reviewer"}, "approver_role must be 'tech lead'"),
    ({"per_run_cap_usd": 0.01}, "exceeds the approved per_run_cap_usd"),
    ({"approved_cells": [{"model": "synthetic/test", "effort": "high"}]}, "missing model/effort approval"),
    ({"approved_cells": [{"model": "placeholder/test", "effort": "low"}]}, "placeholder model IDs"),
    ({"approved_cells": [{"model": "luna", "effort": "low"}]}, "placeholder model IDs"),
    ({"approved_cells": [{"model": "<exact-luna-model-id>", "effort": "low"}]}, "placeholder model IDs"),
])
def test_live_validates_approval_before_entering_stub(tmp_path, monkeypatch, capsys, override, message):
    config = tmp_path / "grid.yaml"
    config.write_text(yaml.safe_dump({
        "cells": [
            {"model": "synthetic/test", "effort": "none", "supported": False},
            {"model": "synthetic/test", "effort": "low", "supported": True},
        ],
        "cell_budget": {"max_tokens": 1000, "max_cost_usd": 0.05},
        "run_cap_usd": 0.05,
    }), encoding="utf-8")
    approval = tmp_path / "budget.approved.yaml"
    approval.write_text(yaml.safe_dump({
        "approved_cells": [{"model": "synthetic/test", "effort": "low"}],
        "approver_role": "tech lead",
        "per_run_cap_usd": 0.05,
    } | override), encoding="utf-8")
    monkeypatch.setattr(cli, "APPROVAL", approval)
    assert cli.main(["--live", "--config", str(config), "--out", str(tmp_path)]) == 1
    assert message in capsys.readouterr().err
    assert not (tmp_path / "report.json").exists()


def test_budget_example_passes_validator_but_real_approval_refuses_placeholders(tmp_path):
    config_path = cli.HERE / "compare.example.yaml"
    example_path = cli.HERE / "budget.example.yaml"
    cells = load_cells(config_path)
    limits = Limits.from_config(load_mapping(config_path))

    # The shipped example template must pass validation as-is.
    require_approval(example_path, cells, limits)

    # Copying the template verbatim into budget.approved.yaml must be refused.
    real_approval = tmp_path / "budget.approved.yaml"
    real_approval.write_text(example_path.read_text(encoding="utf-8"), encoding="utf-8")
    with pytest.raises(ValueError, match="placeholder model IDs"):
        require_approval(real_approval, cells, limits)


def test_live_provider_docstring_notes_trace_switches_do_not_block_prompts():
    doc = (live_provider.__doc__ or "").lower()
    assert "trace" in doc and "telemetry" in doc
    assert "do not stop prompts" in doc
    assert "live" in doc and "provider" in doc
    with pytest.raises(NotImplementedError):
        live_provider()


@pytest.mark.parametrize(("max_tokens", "max_cost", "run_cap", "breached", "call_count"), [
    (1000, 0.12, 0.07, "run_cap_usd", 3),
    (1000, 0.07, 1, "cell_max_cost_usd", 3),
    (1, 0.12, 1, "cell_max_tokens", 1),
])
def test_fake_stops_on_cap_and_writes_partial_report(tmp_path, monkeypatch, max_tokens, max_cost, run_cap,
                                                     breached, call_count):
    calls = []

    class CostedProvider(ScriptedProvider):
        def __init__(self):
            super().__init__(Decimal("0.03"))

        def complete(self, **kwargs):
            calls.append(kwargs)
            return super().complete(**kwargs)

    config = tmp_path / "grid.yaml"
    config.write_text(yaml.safe_dump({
        "cells": [{"model": "placeholder/test", "effort": "high", "supported": True}],
        "cell_budget": {"max_tokens": max_tokens, "max_cost_usd": max_cost},
        "run_cap_usd": run_cap,
    }), encoding="utf-8")
    monkeypatch.setattr(cli, "ScriptedProvider", CostedProvider)
    assert cli.main(["--fake", "--config", str(config), "--out", str(tmp_path)]) == 1
    assert len(calls) == call_count
    assert all(call["model"] == "placeholder/test" and call["effort"] == "high" for call in calls)
    assert all(call["user"] == calls[0]["user"] for call in calls[:2])
    if call_count > 1:
        assert calls[0]["system"] != calls[1]["system"]

    report = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert report["status"] == "STOPPED_CAP"
    assert report["stop"]["breached"] == [breached]
    assert report["total_cost_usd"] == float(Decimal("0.03") * call_count)
    row = next(row for row in report["rows"] if row["status"] == "STOPPED_CAP")
    assert row["lift"] is None and row["arms"]["guided"]["cost_usd"] == 0.03
    assert report["rows"][-1]["status"] == "NOT_RUN"
    assert "STOPPED_CAP" in (tmp_path / "report.md").read_text(encoding="utf-8")


def test_per_cell_cap_stops_only_that_cell_while_run_cap_stops_all():
    from evals.compare.cells import CALL_TYPES
    from evals.compare.run import run_grid

    class SelectiveCostProvider(ScriptedProvider):
        def complete(self, **kwargs):
            self.cost_per_call = Decimal("0.04") if kwargs["model"] == "synthetic/expensive" else Decimal("0.001")
            return super().complete(**kwargs)

    cells = [
        {"model": "synthetic/expensive", "effort": "low", "supported": True},
        {"model": "synthetic/cheap", "effort": "low", "supported": True},
    ]
    # Per-cell cap (0.05) breached by synthetic/expensive only; run_cap (1.00) is not breached.
    report = run_grid(cells, Limits(1000, Decimal("0.05"), Decimal("1.00")), SelectiveCostProvider())
    expensive_rows = [r for r in report["rows"] if r["model"] == "synthetic/expensive"]
    cheap_rows = [r for r in report["rows"] if r["model"] == "synthetic/cheap"]
    assert any(r["status"] == "STOPPED_CAP" for r in expensive_rows)
    assert expensive_rows[-1]["status"] == "NOT_RUN"
    assert [r["status"] for r in cheap_rows] == ["OK"] * len(CALL_TYPES)
    assert len(report["cell_stops"]) == 1

    # Global run cap (0.05) breached in synthetic/expensive stops the entire run including synthetic/cheap.
    global_report = run_grid(cells, Limits(1000, Decimal("1.00"), Decimal("0.05")), SelectiveCostProvider())
    global_cheap = [r for r in global_report["rows"] if r["model"] == "synthetic/cheap"]
    assert [r["status"] for r in global_cheap] == ["NOT_RUN"] * len(CALL_TYPES)
