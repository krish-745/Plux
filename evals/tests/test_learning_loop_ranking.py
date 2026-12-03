"""R-013/R-050 ranking slice on the packaged CSE and Mechanical journeys."""

import pytest

from evals.learning_loop.ranking import ALTERNATE_SHARES, evaluate_ranking
from prototype.api import db, pg_graph
from prototype.api.tests.conftest import client  # noqa: F401 - isolated Postgres fixture


@pytest.fixture(scope="module")
def rankings(client):  # noqa: F811 - pytest injects the imported fixture
    with db.connect() as conn:
        kg, card_leaves = pg_graph.make_world(conn=conn)
    assert {"cse", "me"} <= set(kg.seed["programmes_loaded"])
    goals = {gid: (dict(goal.targets), dict(goal.weights)) for gid, goal in kg.goals.items()}
    report = evaluate_ranking(kg, card_leaves)
    assert goals == {gid: (goal.targets, goal.weights) for gid, goal in kg.goals.items()}
    return report


@pytest.mark.parametrize(
    "sid,before,after,budget",
    [("S026", "GOAL_AI", "GOAL_SDE", 180), ("C001", "GOAL_SDE", "GOAL_AI", 480)],
)
def test_native_goal_switch_changes_the_plan_at_fixed_hours(rankings, sid, before, after, budget):
    report = rankings[sid]
    native, switched = report["native"], report["switched"]
    assert (native["goal_id"], switched["goal_id"]) == (before, after)
    assert native["week_topics"] != switched["week_topics"]
    assert switched["change_from_native"]["added"]
    assert switched["planned_fit"][after] > native["planned_fit"][after]
    assert report["skipped_constraint_probes"] == {}

    arms = [native, switched, *report["sweep"], *report["constraint_probes"].values()]
    for arm in arms:
        assert arm["repeat_equal"], (sid, arm)
        assert arm["violations"] == [], (sid, arm)
        assert arm["budget_minutes"] == budget
        assert 0 < arm["week_minutes"] <= budget
        assert len(arm["extra_open_electives"]) <= arm["open_elective_limit"]
        # The seed's Mechanical programme already declares these gaps. No arm adds or hides one.
        assert set(arm["unplaced_requirements"]) == ({"HSS-II", "IDE-III"} if sid == "C001" else set())
        assert arm["status"] == ("INFEASIBLE_RELAXED" if sid == "C001" else "OK")


def test_fixed_pool_weight_sweep_exposes_real_tradeoffs_and_sampled_plateaus(rankings):
    for report in rankings.values():
        sweep = report["sweep"]
        assert [arm["alternate_weight_share"] for arm in sweep] == list(ALTERNATE_SHARES)
        assert report["sweep_eligibility_stable"]
        assert all(arm["change_from_previous"]["same_eligible_pool"] for arm in sweep[1:])
        assert sweep[0]["semesters"] != sweep[-1]["semesters"]
        assert all(arm["week_topics"] == sweep[0]["week_topics"] for arm in sweep)

    cse, mechanical = rankings["S026"], rankings["C001"]
    assert cse["selection_plateaus"] == [
        {"from": 0.0, "through": 0.0},
        {"from": 0.1, "through": 0.1},
        {"from": 0.25, "through": 0.99},
        {"from": 1.0, "through": 1.0},
    ]
    mixed, full = cse["sweep"][2], cse["sweep"][-1]
    assert mixed["planned_fit"]["GOAL_SDE"] == full["planned_fit"]["GOAL_SDE"]
    assert mixed["planned_fit"]["GOAL_AI"] > full["planned_fit"]["GOAL_AI"]
    assert mechanical["selection_plateaus"] == [
        {"from": 0.0, "through": 0.0},
        {"from": 0.1, "through": 1.0},
    ]


def test_programme_and_open_elective_constraints_hold_during_ranking(rankings):
    cse, mechanical = rankings["S026"], rankings["C001"]
    assert "CSX32" in cse["native"]["eligible_courses"]
    assert all("CSX17" in arm["eligible_courses"] for arm in mechanical["sweep"])
    assert all("CSX32" not in arm["eligible_courses"] for arm in mechanical["sweep"])

    switched = mechanical["switched"]
    assert switched["extra_open_electives"] == ["CSX17"]
    assert switched["open_elective_limit"] == 1
    no_slots = mechanical["constraint_probes"]["no_open_slots"]
    assert no_slots["open_elective_limit"] == 0
    assert no_slots["extra_open_electives"] == []
    assert no_slots["change_from_switched"] == {
        "removed": [[6, "CSX17"]],
        "added": [],
        "same_eligible_pool": True,
    }

    for report in (cse, mechanical):
        rejected = report["constraint_probes"]["course_rejected"]
        code = rejected["rejected_course"]
        assert code in report["switched"]["eligible_courses"]
        assert rejected["excluded"][code] == "REJECTED_BY_STUDENT"
        assert code not in rejected["eligible_courses"]
        assert all(code not in courses for courses in rejected["semesters"].values())
        assert rejected["change_from_switched"]["same_eligible_pool"] is False
