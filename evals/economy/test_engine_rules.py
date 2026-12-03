import os
from pathlib import Path

import pytest

from evals.economy import engine_rules
from evals.economy.run import main, run_checks
from evals.economy.sim import DEFAULT_INPUTS, PassDraw, simulate


@pytest.fixture
def engine(monkeypatch):
    root = os.environ.get("ECO14_ENGINE_ROOT")
    if not root:
        pytest.skip("set ECO14_ENGINE_ROOT to exercise the external T166 checkout")
    rules = engine_rules.EngineRules(Path(root))
    monkeypatch.setattr(rules.rewards.db, "cursor", lambda: pytest.fail("replay must not touch a database"))
    return rules


def test_engine_cli_requires_real_source(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("ECO14_ENGINE_ROOT", raising=False)
    out = tmp_path / "receipt.json"
    for more in ([], ["--engine-root", str(tmp_path)]):
        with pytest.raises(SystemExit) as err:
            main(["--rules", "engine", "--out", str(out), *more])
        assert err.value.code == 2
        assert "ENGINE" in capsys.readouterr().err
        assert not out.exists()


def test_engine_replay_points_and_shop(engine, monkeypatch):
    strong = PassDraw("core", 0.5, "strong", False, True)
    overtime = PassDraw("core", 0.5, "strong", True, False)
    monkeypatch.setattr(
        engine_rules, "activity",
        lambda _, seed, day, inputs: ([strong] * 4 + [overtime], ["core"]) if day in (1, 2, 8) else ([], []),
    )
    result = engine.simulate("light", 7, 8, inputs=DEFAULT_INPUTS)
    assert result.daily_check_points[0] == 4 * 45 + 22
    assert result.daily_points[0] == 4 * 45 + 22 + 15
    assert result.wallet_packs == [1, 8]
    assert result.lifetime[-1] == sum(result.daily_points)
    assert [engine.tier(n) for n in (99, 100, 9_999, 10_000, 12_000)] == [0, 1, 9, 10, 10]


def test_engine_weekend_and_lapse_boundary(engine):
    workdays = [d for d in range(21) if d % 7 < 5]
    assert engine.rewards.comebacks(workdays) == []
    friday = [0, 1, 2, 3, 4]
    assert engine.rewards.comebacks(friday + [9]) == []
    assert engine.rewards.comebacks(friday + [10]) == [{"day": 10, "day_index": 5, "momentum_cap": 1.4}]

    lapsed, stayed = (simulate(kind, 7, engine) for kind in ("lapsed", "stayed"))
    assert lapsed.comeback_days == [43]
    assert lapsed.warm_days == [43, 44, 45]
    assert lapsed.daily_check_points[42:45] == stayed.daily_check_points[42:45]


def test_planted_engine_payout_failure_reaches_criteria(engine, monkeypatch):
    monkeypatch.setattr(engine.rewards, "pass_points", lambda *args: 0)
    result = run_checks(7, engine)
    assert not result["verdicts"]["1_steady_earns_about_1000_a_week"]["ok"]
    assert not result["verdicts"]["5_steady_tier_10_between_day_55_and_80"]["ok"]
