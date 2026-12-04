import pytest

from evals.economy.comebacks import PRD_LINES, comeback_audit
from evals.economy.points import ComebackRule, PrdReference
from evals.economy.sim import simulate


@pytest.mark.parametrize("rule,expected", [
    (ComebackRule.DAY_DIFFERENCE, [3, 4, 6, 8, 9]),
    (ComebackRule.MISSED_DAYS, [3, 3, 5, 7, 8]),
    (ComebackRule.STRICT, [3, 4, 6, 8, 9]),
])
def test_variant_lapse_line_table(rule, expected):
    assert [rule.lapse_line(PrdReference(), gaps) for gaps, _ in PRD_LINES.values()] == expected


def test_planted_monday_after_single_weekend():
    rules = PrdReference()
    history = [1, 1, 1, 1, 3, 1, 1, 1, 1]  # First two working weeks, before day 15.
    gap = 3
    assert ComebackRule.DAY_DIFFERENCE.reached(rules, gap, history)
    assert not ComebackRule.MISSED_DAYS.reached(rules, gap, history)
    assert not ComebackRule.STRICT.reached(rules, gap, history)
    assert 15 in simulate("steady", 7).comeback_days
    assert simulate("steady", 7, comeback_rule=ComebackRule.STRICT).comeback_days == []


def test_weekend_startup_and_real_lapse():
    default = comeback_audit()
    assert all(v["verdict"] == "FAIL" for v in default.values())
    strict = default["strict"]
    assert strict["patterns"]["weekend_only"] == {"count": 2, "days": [13, 20], "startup_days": [13, 20]}
    assert strict["patterns"]["steady"]["count"] == 0
    aligned = comeback_audit(weekend_target=2)
    assert [rule for rule, v in aligned.items() if v["verdict"] == "PASS"] == ["strict"]
    for variant in (*default.values(), *aligned.values()):
        assert variant["patterns"]["lapsed"]["days"] == [42]
