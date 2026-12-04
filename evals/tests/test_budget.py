import sqlite3
import pytest
from evals import _budget


def _db(tmp_path, rows):
    con = sqlite3.connect(tmp_path / "llm.sqlite3")
    con.execute("CREATE TABLE IF NOT EXISTS llm_calls (created_at TEXT, cost_usd REAL, ok INT, cached INT, fake INT)")
    con.executemany("INSERT INTO llm_calls VALUES ('2999-01-01T00:00:00+00:00',?,?,?,?)", rows)
    con.commit(); con.close()


def test_caps_and_ledger(tmp_path, monkeypatch):
    monkeypatch.setattr(_budget, "LEDGER", tmp_path / "spend.json")
    monkeypatch.setenv("EVAL_BUDGET_USD", "0.10")
    _db(tmp_path, [(0.03, 1, 0, 0), (None, 0, 0, 0), (0.5, 1, 1, 0), (0.5, 1, 0, 1)])
    g = _budget.Guard("t", tmp_path)
    s = g.check()  # 0.03 + unpriced 0.005; cached and fake are free
    assert s["real"] == 2 and s["errors"] == 1 and abs(s["usd"] - 0.035) < 1e-9
    assert g.close()["total_usd"] == pytest.approx(0.035)
    _db(tmp_path, [(0.07, 1, 0, 0)])
    with pytest.raises(_budget.BudgetExceeded):
        _budget.Guard("t2", tmp_path).check()  # ledger 0.035 + this db's 0.105 >= 0.10


def test_pass_cap(tmp_path, monkeypatch):
    monkeypatch.setattr(_budget, "LEDGER", tmp_path / "spend.json")
    monkeypatch.setenv("EVAL_PASS_USD", "0.02")
    _db(tmp_path, [(0.03, 1, 0, 0)])
    with pytest.raises(_budget.BudgetExceeded):
        _budget.Guard("p", tmp_path).check()
