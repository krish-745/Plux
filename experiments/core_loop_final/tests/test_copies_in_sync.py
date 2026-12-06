"""The copied sub-folders must match their originals, apart from the import paths and the planner's table prefix.

fsrs/, planner/, degree_rules/ and goal_split/ are copies, so the loop runs from this one folder. When an original
changes (a degree rule, a planner fix), this test fails until the copy gets the same change. Where the originals are
absent, as on the unified backend, or only re-export another module (v2-final), it skips.
"""

import re
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]  # experiments/core_loop_final
REPO = HERE.parents[1]

COPIES = {
    "fsrs": REPO / "engine",
    "degree_rules": REPO / "experiments" / "prototype_1",
    "planner": REPO / "experiments" / "prototype_2",
    "goal_split": REPO / "experiments" / "academics_goal_split",
}
NOT_COPIES = {("fsrs", "__init__.py")}  # engine/__init__.py imports modules the loop does not need

UNDO = [
    (r"experiments\.core_loop_final\.planner", "experiments.prototype_2"),
    (r"experiments\.core_loop_final\.degree_rules", "experiments.prototype_1"),
    (r"experiments\.core_loop_final\.goal_split", "experiments.academics_goal_split"),
    (r"experiments\.core_loop_final\.fsrs\.", "engine."),
    (r"\bcl_p2_", "p2_"),
]


def normalise(text: str) -> str:
    for pattern, original in UNDO:
        text = re.sub(pattern, original, text)
    return text


def pairs():
    for folder, original in COPIES.items():
        for copy in sorted((HERE / folder).iterdir()):
            if copy.is_file() and copy.suffix in (".py", ".sql", ".json", ".md") and (folder, copy.name) not in NOT_COPIES:
                yield folder, copy, original / copy.name


@pytest.mark.parametrize("folder,copy,original", list(pairs()), ids=lambda v: v if isinstance(v, str) else v.name)
def test_copy_matches_original(folder, copy, original):
    if not original.exists():
        pytest.skip(f"{original.relative_to(REPO)} is not in this checkout")
    if re.fullmatch(r"\s*from [\w.]+ import \*.*\s*", original.read_text()):
        pytest.skip(f"{original.relative_to(REPO)} only re-exports another module (the original moved)")
    assert normalise(copy.read_text()) == normalise(original.read_text()), (
        f"{folder}/{copy.name} has drifted from {original.relative_to(REPO)}: copy the change across")
