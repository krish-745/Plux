"""The semester planner against random and impossible students (fuzz_macro.py). A short run: the full one is a command."""

from experiments.prototype_1_3 import fuzz_macro as F


def test_no_plan_breaks_a_rule_and_planted_conflicts_are_named():
    res = F.run(n=120, seed=0, world="mock")
    assert res["failures"] == [], res["failures"][:3]
    assert res["planted_cases"] > 0 and res["planted_found"] == res["planted_cases"]
    assert "crash" not in res["outcomes"]


def test_the_same_seed_gives_the_same_cases():
    a, b = F.run(n=30, seed=3, world="mock"), F.run(n=30, seed=3, world="mock")
    assert (a["outcomes"], a["planted_found"]) == (b["outcomes"], b["planted_found"])
