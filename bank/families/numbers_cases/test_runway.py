from fractions import Fraction as F

import pytest

from bank.families.numbers_cases.runway import cases, sheet, simulate


def test_cases_agree_with_monthly_cash_simulation():
    rows = list(cases())
    assert len(rows) == 6
    for inputs, cells in rows:
        assert cells["months"] == simulate(*inputs)
        assert cells["months"] > 2


def test_fractional_month_and_hire_timing():
    assert simulate(200, 20, 30, 10, 5) == F(38, 5)  # 40 before hire, then 140 / 25
    assert sheet(200, 20, 30, 10, 5)["months"] == F(38, 5)


@pytest.mark.parametrize("inputs", [(100, 10, 10, 10, 5), (40, 0, 30, 10, 5)])
def test_sheet_rejects_cases_outside_its_assumptions(inputs):
    with pytest.raises(ValueError):
        sheet(*inputs)
