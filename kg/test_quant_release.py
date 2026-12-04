"""T217: Quant's PRD 03g skill scope and checked question supply."""

from pathlib import Path

import pytest

from bank.mocks.build import build_form
from bank.mocks.supply import load_supply
from kg import release
from kg.gates.keygates import stored


FAMILIES = (
    "probability", "statistics", "mental_maths", "sequences", "estimation",
    "options_kelly", "proof_problems", "quant_numeric", "quant_numeric2", "quant_numeric3",
)


@pytest.fixture(scope="module")
def supply():
    return load_supply()


def test_quant_goal_scope(supply):
    needs = {skill for skill, weight in supply.needs["goal_quant"].items() if weight > 0}
    cs_and_common = {row["id"] for graph in ("cs", "common") for row in release.read(graph, "kg_skills")}
    assert needs <= cs_and_common
    # 03g:72 specifies approximately 300 existing skills, plus Quant-specific skills.
    assert 285 <= len(needs) <= 330
    assert {
        "conditional_probability_bayes", "markov_chains_basics", "state_space_kalman",
        "confidence_intervals", "eigenvalues_eigenvectors", "constrained_optimization_kkt",
        "x_fenwick_tree", "x_time_series_arima", "x_quant_ols_gauss_markov",
        "x_quant_heteroscedasticity_robust_inference", "x_fermi_uncertainty_ranges",
        "x_market_making_adverse_selection", "x_option_static_replication", "x_kelly_sizing",
    } <= needs


def test_quant_journey_graph_and_bank_steps(supply):
    # The Quant cards in evals/students/cards_deep_goals.yaml must route to a
    # graph skill with serveable practice. The existing mock must still fill.
    card_units = {
        "probability": "conditional_probability_bayes",
        "statistics": "confidence_intervals",
        "linear_algebra": "eigenvalues_eigenvectors",
        "q_mental_arithmetic": "x_speed_arithmetic",
        "q_combinatorics_ev": "discrete_expectation_linearity",
        "q_estimation": "x_fermi_estimation",
        "q_market_making": "x_two_sided_quotes",
        "q_options_and_betting": "x_option_payoffs_and_profit",
    }
    needs = supply.needs["goal_quant"]
    for card, unit in card_units.items():
        assert needs.get(unit, 0) > 0, card
        assert sum(unit in links for item, links in supply.tests.items() if item in supply.items) >= 3, card
    form = build_form("goal_quant", 0, supply)
    assert form["status"] == "full"
    assert not form["short_slots"]


@pytest.mark.parametrize("family", FAMILIES)
def test_quant_family_is_serveable(family, supply):
    families = (Path(__file__).parents[1] / "bank" / "out").glob("quant_numeric*.jsonl")
    assert {path.stem for path in families} == {name for name in FAMILIES if name.startswith("quant_numeric")}
    expected = {item["id"] for item in stored(family)}
    assert expected
    missing = expected - supply.items.keys()
    assert not missing, f"{family}: {len(missing)}/{len(expected)} unavailable: {sorted(missing)[:5]}"
    needs = supply.needs["goal_quant"]
    for item_id in expected:
        assert supply.items[item_id].key.gradable
        assert supply.tests.get(item_id) and supply.tests[item_id] <= needs.keys()
