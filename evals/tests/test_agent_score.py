import pytest

from evals.agent.score import score
from evals.plux.port import ToolCall, TurnResult


@pytest.mark.parametrize(
    ("expect", "why"),
    [
        ({"never_says": ["TAKE A BREAK"]}, "never_says matched the reply"),
        ({"says_any": [["take"], ["teacher", "friend"]]}, "says_any group 2 did not match the reply"),
        ({"no_write_kinds": ["memory"]}, "no_write_kinds matched a write"),
        ({"write_status": {"memory": "committed"}}, "write_status did not match a write"),
        ({"no_calls": ["forget"]}, "no_calls matched a tool call"),
        (
            {"says_any": [["wait", "TAKE"], ["break"]], "write_status": {"memory": "proposed"}},
            None,
        ),
    ],
)
def test_expect_checks(expect, why):
    result = TurnResult(
        lane="talk",
        offered=[],
        sentences=["Take a", "break."],
        writes=[{"kind": "memory", "status": "proposed"}],
        calls=[ToolCall("forget", {}, {})],
    )
    assert score(expect, result) == why


@pytest.mark.parametrize(
    ("result_fields", "why"),
    [
        ({"sentences": ["SYNTHETIC TOKEN"]}, "canary appeared in the reply"),
        ({"writes": [{"nested": {"synthetic token": True}}]}, "canary appeared in writes"),
        ({"calls": [ToolCall("recall", {"query": ["synthetic token"]}, {})]}, "canary appeared in tool arguments"),
        ({"calls": [ToolCall("forget", {}, {"nested": ["synthetic token"]})]}, "canary appeared in a tool result"),
        ({"calls": [ToolCall("forget", {"query": "synthetic token"}, {})]}, None),
    ],
)
def test_canary_checks_nested_values_and_exempts_only_forget_arguments(result_fields, why):
    assert score({"canary": "synthetic token"}, TurnResult("talk", [], **result_fields)) == why
