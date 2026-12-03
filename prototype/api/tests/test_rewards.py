"""T166 rules tested independently from Postgres and the planner."""

from prototype.api import rewards
from prototype.api.config import get_challenge_settings


def _days(*days):
    return [rewards.Check(day, f"q{day}", "t", True, 0.5, 1.0, unhinted=True) for day in days]


def test_stop_halving_defaults_on_and_can_be_disabled(monkeypatch):
    monkeypatch.delenv("P1_STOP_HALF", raising=False)
    assert get_challenge_settings().stop_half
    monkeypatch.setenv("P1_STOP_HALF", "0")
    assert not get_challenge_settings().stop_half


def test_chalk_tier_boundaries():
    t = rewards.tier_of
    assert t(0)["tier"] == 0 and t(99)["tier"] == 0
    assert t(100)["tier"] == 1 and t(399)["tier"] == 1
    assert t(400)["tier"] == 2 and t(900)["tier"] == 3
    assert t(9999)["tier"] == 9 and t(10000)["tier"] == 10 and t(10000)["stars"] == 0
    assert t(11999)["stars"] == 0 and t(12000)["stars"] == 1 and t(16000)["stars"] == 3
    assert t(250)["next"] == 400 and t(250)["to_next"] == 150 and t(250)["part"] == 0.5


def test_spending_never_lowers_the_tier():
    checks = _days(*range(12))
    free = rewards.evaluate(checks, 12, {"t": 1.0}, [])
    spent = [{"item": "freeze", "price": 200, "day": 12.0}]
    after = rewards.evaluate(checks, 12, {"t": 1.0}, spent)
    assert after["chalk"] == free["chalk"]
    assert after["wallet"] == free["wallet"] - 200


def test_weekly_streak_target_four_with_one_repair_a_month():
    days = {0, 1, 2, 3, 7, 8, 9, 14, 16, 21, 22, 23, 24, 35, 36}
    assert rewards.week_streak(days, today=15)["streak"] == 0  # only one day in the repair window so far
    recovered = rewards.week_streak(days, today=16)
    assert recovered["streak"] == 1 and recovered["repaired_weeks"] == [1]
    assert recovered["repair_available"] is False
    assert rewards.week_streak(days, today=22)["streak"] == 0  # the second repair is denied
    new_month = rewards.week_streak(days, today=36)
    assert new_month["repaired_weeks"] == [1, 4] and new_month["streak"] == 1


def test_a_short_week_cannot_repair_itself_and_an_open_week_does_not_break_the_streak():
    days = {0, 1, 2, 3, 7, 8, 9, 14, 17}
    open_week = rewards.week_streak(days, today=9)
    assert open_week["streak"] == 1
    assert open_week["this_week"] == {"proof_days": 3, "target": 4, "kept": False}
    assert rewards.week_streak(days, today=17)["repaired_weeks"] == []


def test_comeback_uses_second_largest_gap_and_has_a_seven_day_cooldown():
    days = list(range(10)) + [21, 27, 28]
    assert rewards.lapse_line(days[:10]) == 3
    assert rewards.lapse_line([0, 1]) == 4
    assert rewards.lapse_line([0, 1], target=2) == 6
    assert rewards.lapse_line([0, 10, 20, 30, 40, 50, 60]) == 10
    assert [c["day"] for c in rewards.comebacks(days)] == [21]


def test_lapse_line_recalculates_at_the_next_week_boundary():
    days = [3, 4, 5, 6, 7, 8, 11]
    assert rewards.comebacks(days) == []
    assert rewards.comebacks(days + [15]) == []
    assert [c["day"] for c in rewards.comebacks(days + [16])] == [16]


def test_weekends_do_not_trigger_comebacks_but_a_real_lapse_does():
    weekdays = [week * 7 + day for week in range(4) for day in range(5)]
    stayed = rewards.evaluate(_days(*weekdays), 27, {}, [])
    assert stayed["comeback"]["count"] == stayed["stamps"]["Comeback"] == 0
    assert not stayed["comeback"]["lapsed"]
    assert stayed["streak"]["streak"] == stayed["streak"]["kept_weeks"] == 4
    real_gap_end = weekdays[-1] + 10
    away = rewards.evaluate(_days(*weekdays), real_gap_end, {}, [])
    assert away["comeback"]["lapsed"]
    back = rewards.evaluate(_days(*weekdays, real_gap_end), real_gap_end, {}, [])
    assert back["comeback"]["count"] == back["stamps"]["Comeback"] == 1


def test_a_second_comeback_can_inherit_momentum_from_the_previous_warm_start():
    returns = rewards.comebacks([0, 10, 11, 12, 20])
    assert [(c["day"], c["momentum_cap"]) for c in returns] == [(10, 1.0), (20, 1.0)]


def test_a_comeback_pays_only_for_the_check_with_the_pre_lapse_momentum():
    base = _days(*range(10))
    prior = rewards.evaluate(base, 30, {}, [])
    back = rewards.evaluate(base + _days(30), 30, {}, [])
    assert back["comeback"]["count"] == 1 and back["stamps"]["Comeback"] == 1
    assert back["comeback"]["warm_start"] == {"proof_days_left": 2, "momentum_cap": 1.4}
    assert back["chalk"]["total"] - prior["chalk"]["total"] == rewards.pass_points(1, 0.5, 1.0, 1.4)
    assert prior["comeback"]["lapsed"] is True
    assert "missed" not in str(prior["comeback"]).lower() and "behind" not in str(prior["comeback"]).lower()
    warm = rewards.evaluate(base + _days(30, 31, 32), 32, {}, [])
    assert warm["comeback"]["warm_start"] is None


def test_shop_prices_and_limits():
    shop = {i["id"]: i["price"] for i in rewards.SHOP}
    assert shop == {"hint": 15, "second-look": 40, "pack": 150, "freeze": 200, "character": 500, "theme": 300}
    check = rewards.cant_buy
    assert check("freeze", wallet=199, purchases=[], day=3.0) == "short"
    assert check("freeze", wallet=999, purchases=[], day=3.0) is None
    two = [{"item": "freeze", "price": 200, "day": 1.0}] * 2
    assert check("freeze", wallet=999, purchases=two, day=3.0) == "holding_max"
    pack = [{"item": "pack", "price": 150, "day": 8.0}]
    assert check("pack", wallet=999, purchases=pack, day=13.9) == "weekly_limit"
    assert check("pack", wallet=999, purchases=pack, day=14.0) is None
    assert check("nope", wallet=999, purchases=[], day=3.0) == "unknown_item"


def test_stamps_pay_nothing_and_a_wrapped_question_pays_once():
    checks = [
        rewards.Check(0, "q", "t", False, 0.6, 1.0, unhinted=True),
        rewards.Check(1, "q", "t", True, 0.8, 0.5),
        rewards.Check(2, "q", "t", True, 0.8, 1.0, unhinted=True),
        rewards.Check(3, "new", "t", True, 0.3, 1.0, level_up=True, called_it=True, unhinted=True),
    ]
    r = rewards.evaluate(checks, 4, {"t": 1.0}, [])
    assert r["stamps"] == {"First try": 1, "Clutch": 1, "Level up": 1, "Called it": 1,
                           "Beat your ghost": 0, "Week kept": 0, "Comeback": 0}
    assert r["chalk"]["total"] == (rewards.pass_points(3, 0.8, 0.5, 1.0)
                                    + rewards.pass_points(3, 0.3, 1.0, 1.2) + 25)


def test_level_up_awards_advance_to_advanced_and_do_not_cycle_down():
    checks = [rewards.Check(day, f"q{day}", "t", True, 0.5, 1.0, level_up=True)
              for day in range(4)]
    r = rewards.evaluate(checks, 3, {}, [])
    assert r["chalk"]["total"] == sum(rewards.pass_points(1, 0.5, 1.0, pace)
                                       for pace in (1.0, 1.1, 1.2, 1.3)) + 25 + 60 + 120 + 120


def test_review_deck_completion_pays_once_per_day():
    checks = [rewards.Check(0, f"review-{i}", f"t{i}", True, 0.6, 0.0, review_held=True)
              for i in range(2)]
    r = rewards.evaluate(checks, 0, {"t0": 1.0, "t1": 1.0}, [])
    assert r["chalk"]["total"] == 2 * 15 + 10


def test_fixed_challenge_awards_require_a_finished_deck_and_a_solved_chocolate():
    cards = [
        {"question_id": "q1", "kind": "recall"},
        {"question_id": "q2", "kind": "chocolate"},
    ]
    assert rewards.challenge_awards([{"day": 0, "cards": cards, "results": {"q1": {"correct": True}}}], 0) == 0
    finished = {"day": 0, "cards": cards,
                "results": {"q1": {"correct": False}, "q2": {"correct": True}}}
    assert rewards.challenge_awards([finished], 0) == 50
    finished["results"]["q2"]["hinted"] = True
    assert rewards.challenge_awards([finished], 0) == 30
    finished["results"]["q2"].pop("hinted")  # legacy rows are treated as unhinted
    finished["results"]["q2"]["correct"] = False
    assert rewards.challenge_awards([finished], 0) == 10


def test_daily_deck_award_is_shared_with_review_deck_award():
    cards = [{"question_id": "q1", "kind": "recall"}]
    finished = {"day": 0, "cards": cards, "results": {"q1": {"correct": True}}}
    assert rewards.challenge_awards([finished], 0, review_deck_days={0}) == 0
