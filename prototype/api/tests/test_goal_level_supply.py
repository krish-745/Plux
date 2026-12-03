"""Exercise DATA's receipt guard on the existing level view."""

from bank.mocks.bands import level_policy
from prototype.api.engine2.levels import Pass


def test_supply_receipt_can_block_intermediate_and_advanced_despite_proven():
    from prototype.api.engine2.levels_router import present_level

    receipt = {"counts": {"easy": 2, "medium": 1, "hard": 2}, "target_level": "advanced",
               "levels_allowed": {"beginner": True, "intermediate": False, "advanced": True},
               "level_allowed": True}
    history = [Pass("h1", "hard", "mock"), Pass("h2", "hard")]
    result = present_level(history, True, receipt, level_policy())
    assert result["level"] == "beginner"
    assert result["levels"]["intermediate"]["line"] == "not enough questions yet"
    assert result["levels"]["advanced"]["status"] != "held"


def test_policy_allows_distinct_current_hard_passes_and_rejects_stale_or_repeated():
    from prototype.api.engine2.levels_router import present_level

    receipt = {"counts": {"easy": 0, "medium": 2, "hard": 2}, "target_level": "advanced",
               "levels_allowed": {"beginner": True, "intermediate": True, "advanced": True}, "level_allowed": True}
    policy = level_policy()
    mock = Pass("h1", "hard", "mock")
    assert present_level([mock, mock], True, receipt, policy)["level"] == "intermediate"
    assert present_level([mock, Pass("h2", "hard", in_window=False)], True, receipt, policy)["level"] == "intermediate"
    assert present_level([mock, Pass("h2", "hard")], True, receipt, policy)["level"] == "advanced"
    policy["advanced"] = {**policy["advanced"], "hard_passes": 1, "timed_band": "any"}
    assert present_level([Pass("m1", "medium", "timed"), Pass("h2", "hard")], True, receipt, policy)["level"] == "advanced"
