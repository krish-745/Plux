import os
from pathlib import Path
from types import SimpleNamespace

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


def test_engine_cli_rejects_checkout_without_challenge_awards(engine, tmp_path, monkeypatch, capsys):
    old_rewards = SimpleNamespace(__file__=engine.rewards.__file__, Check=engine.rewards.Check)
    monkeypatch.setattr(engine_rules.importlib, "import_module", lambda _: old_rewards)
    out = tmp_path / "receipt.json"
    with pytest.raises(SystemExit) as err:
        main(["--rules", "engine", "--out", str(out)])
    assert err.value.code == 2
    assert "must include T166 challenge_awards" in capsys.readouterr().err
    assert not out.exists()


def test_engine_replay_points_and_shop(engine, monkeypatch):
    strong = PassDraw("core", 0.5, "strong", False, True)
    overtime = PassDraw("core", 0.5, "strong", True, False)
    monkeypatch.setattr(
        engine_rules, "activity",
        lambda _, seed, day, inputs: ([strong] * 4 + [overtime], ["core", "core"]) if day in (1, 2, 8) else ([], []),
    )
    result = engine.simulate("light", 7, 8, inputs=DEFAULT_INPUTS)
    assert result.daily_check_points[0] == 4 * 45 + 22
    assert result.daily_points[0] == 4 * 45 + 22 + (25 + 60 + 120 + 120) + (2 * 15 + 10) + (10 + 40)
    assert result.wallet_packs == [1, 8]
    assert result.lifetime[-1] == sum(result.daily_points)
    assert [engine.tier(n) for n in (99, 100, 9_999, 10_000, 12_000)] == [0, 1, 9, 10, 10]


def test_challenge_replay_cadence_and_scoring(engine, monkeypatch):
    draw = PassDraw("core", 0.5, "strong", False, False)
    monkeypatch.setattr(
        engine_rules, "activity",
        lambda _, seed, day, inputs: ([draw], []) if day in (2, 5, 16) else ([], []),
    )
    awards = engine.rewards.challenge_awards
    days = []

    def score_without_a_solved_chocolate(rows, today):
        days.append(today)
        row, = rows
        assert row["day"] == today
        chocolate, = (card for card in row["cards"] if card["kind"] == "chocolate")
        assert row["results"][chocolate["question_id"]]["correct"] is True
        row["results"][chocolate["question_id"]]["correct"] = False
        return awards(rows, today)

    result = engine.simulate("steady", 7, 16, inputs=DEFAULT_INPUTS)
    monkeypatch.setattr(engine.rewards, "challenge_awards", score_without_a_solved_chocolate)
    failed_chocolate = engine.simulate("steady", 7, 16, inputs=DEFAULT_INPUTS)
    assert days == [1, 15]  # first active day of each active week, on ENGINE's zero-based clock
    assert [i for i, points in enumerate(result.daily_points) if points - result.daily_check_points[i] == 50] == days
    assert [i for i, points in enumerate(failed_chocolate.daily_points)
            if points - failed_chocolate.daily_check_points[i] == 10] == days
    assert failed_chocolate.total() == result.total() - 80
    assert failed_chocolate.daily_check_points == result.daily_check_points
    assert failed_chocolate.comeback_days == result.comeback_days

    monkeypatch.setattr(engine, "challenge_days_per_week", 0)
    disabled = engine.simulate("steady", 7, 16, inputs=DEFAULT_INPUTS)
    assert disabled.daily_points == disabled.daily_check_points
    assert days == [1, 15]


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
