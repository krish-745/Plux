"""ECO-14 economy sim: the PRD's worked numbers, the lapse-line table, tiers, determinism, and a planted bad rule."""
from __future__ import annotations

import json

import pytest

from evals.economy.points import PrdReference
from evals.economy.run import receipt, run_checks

R = PrdReference()


def test_worked_example():
    assert R.check_points("core", 0.6, "strong", 1.4) == 59
    assert R.check_points("core", 0.6, "strong", 1.0) == 42
    assert R.check_points("core", 0.6, "strong", 1.0, past_stop=True) == 21


def test_momentum_ramp_and_cap():
    assert [R.momentum(n) for n in (1, 2, 5, 7)] == [1.0, 1.1, 1.4, 1.4]


@pytest.mark.parametrize("gaps,line", [([1] * 9, 3), ([2] * 9, 4), ([3, 4] * 5, 6), ([1, 6] * 5, 8), ([7] * 9, 9)])
def test_lapse_line_table(gaps, line):
    assert R.lapse_line(gaps) == line


def test_lapse_line_young_and_clamped():
    assert R.lapse_line([]) == 4  # ceil(7/4) + 2
    assert R.lapse_line([30] * 9) == 10


def test_tiers():
    assert [R.tier(100 * n * n) for n in range(1, 11)] == list(range(1, 11))
    assert R.tier(99) == 0 and R.tier(399) == 1 and R.tier(10_000) == 10 and R.tier(99_999) == 10


def test_determinism_byte_identical():
    a = json.dumps(receipt(7), sort_keys=True)
    assert a == json.dumps(receipt(7), sort_keys=True)
    assert a != json.dumps(receipt(8), sort_keys=True)


def test_receipt_names_the_rules():
    assert "PRD reference" in receipt(7)["rules"]


class PaysComebacks(PrdReference):
    name = "planted bad rule: a bonus for coming back after a week or more away"

    def comeback_bonus(self, gap=0):
        return 300 if gap >= 7 else 0


def test_planted_comeback_bonus_turns_leaving_check_red():
    bad = run_checks(7, PaysComebacks())["verdicts"]["4_leaving_never_pays"]
    assert bad["ok"] is False
    assert run_checks(7, PrdReference())["verdicts"]["4_leaving_never_pays"]["ok"] is True
