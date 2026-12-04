"""T126 deep-goal graph contract from the T179 pack crosswalk (c0ef8e2d)."""
import json
import os
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "kb" / "src"))
from kb import db, retrieve  # noqa: E402
from kb.db import connect  # noqa: E402

GRAPHS = ("common", "cs", "econ", "founder", "design")

# Exact skill IDs in kg/packs/cards.yaml at c0ef8e2d. GATE's card declares
# all_goal_units, so its complete unit set is the goal's checked skill list.
PACK_UNITS = {
    "quant": {
        "probability_axioms", "conditional_probability_bayes", "binomial_distribution",
        "descriptive_statistics", "confidence_intervals", "x_hypothesis_testing", "linear_regression_intro",
        "linear_systems", "vector_space_axioms", "matrix_operations", "matrix_of_linear_map",
        "eigenvalues_eigenvectors", "x_speed_arithmetic", "x_fractions_and_percentages",
        "x_number_sequence_patterns", "permutations_combinations", "inclusion_exclusion",
        "discrete_expectation_linearity", "x_estimation_sanity_checks", "x_fermi_estimation",
        "x_two_sided_quotes", "x_inventory_skew", "x_updating_quotes_on_order_flow",
        "x_option_payoffs_and_profit", "x_put_call_parity", "x_kelly_sizing",
    },
    "designer": {
        "des_hierarchy_with_type", "des_visual_hierarchy_contrast", "des_visual_hierarchy_proximity",
        "des_layout_and_spacing_alignment", "des_layout_and_spacing_whitespace", "des_layout_and_spacing_grids",
        "des_wcag_contrast_ratios", "des_fitts_s_law", "des_hick_s_law", "des_jakob_s_law", "des_miller_s_law",
        "des_test_scripts", "des_task_success_rate", "des_think_aloud", "des_user_flows", "des_low_fidelity_sketches",
        "des_figma_frames", "des_auto_layout", "des_working_in_a_design_tool_styles", "des_a_case_study_problem",
        "des_a_case_study_process", "des_a_case_study_outcome", "des_a_case_study_storytelling",
        "des_design_critique_round_iterating", "des_giving_and_receiving_feedback", "des_defending_decisions",
        "des_open_ended_questions", "des_avoiding_leading_questions", "des_problem_statements",
        "des_assumption_mapping", "des_how_might_we_questions", "des_interactive_prototypes",
        "des_testing_with_prototypes", "des_research_planning", "des_recruiting_and_sampling",
        "des_synthesising_findings", "des_research_ops", "des_target_size", "des_focus_order",
        "des_error_identification", "des_tool_and_capability_descriptions", "des_confirm_and_undo",
        "des_failure_and_hand_off", "des_showing_uncertainty", "des_conversation_design",
    },
    "founder": {
        "fnd_problem_statements", "fnd_assumption_mapping", "fnd_problem_solution_fit", "fnd_open_ended_questions",
        "fnd_avoiding_leading_questions", "fnd_follow_ups", "fnd_market_segmentation", "fnd_beachhead_market",
        "fnd_picking_a_segment_personas", "fnd_aarrr_funnel", "fnd_metrics_activation", "fnd_retention_and_cohorts",
        "fnd_north_star_metric", "fnd_prioritising_rice", "fnd_prioritising_moscow", "fnd_impact_vs_effort",
        "fnd_paper_prototypes", "fnd_clickable_mockups_figma", "fnd_unit_economics_cac", "fnd_unit_economics_ltv",
        "fnd_ltv_cac_ratio", "fnd_burn_rate_and_runway", "fnd_payback_period", "fnd_channel_selection",
        "fnd_referral_loops", "fnd_cold_outreach", "fnd_pitching_storytelling", "fnd_pitch_deck_structure",
        "fnd_a_first_version_iterating", "fnd_a_first_version_onboarding", "fnd_scoping_an_mvp",
        "fnd_pitching_to_a_panel", "fnd_handling_q_and_a", "fnd_common_investor_questions", "fnd_tam_sam_som",
        "fnd_bottom_up_sizing", "fnd_top_down_sizing",
    },
    "ms": {
        "x_numerical_aptitude", "x_fractions_and_percentages", "x_number_sequence_patterns",
        "area_volume_applications", "linear_systems", "x_data_interpretation", "statement_of_purpose",
        "reading_comprehension", "summarisation_precis",
    },
    "upsc": {
        "government_unitary_federal", "unconditional_conditional_grants", "balanced_surplus_deficit_budget",
        "direct_indirect_taxes", "national_local_public_goods", "carbon_pricing_global_warming",
        "emissions_cap_permit_price", "social_private_costs_benefits", "x_numerical_aptitude",
        "x_analytical_reasoning", "x_data_interpretation", "x_speed_arithmetic", "x_fractions_and_percentages",
        "reading_comprehension", "summarisation_precis",
    },
}

PACK_GOALS = {
    "designer": ("design", "goal_designer"),
    "founder": ("founder", "goal_founder"),
    "gate": ("cs", "goal_gate_cs"),
    "ms": ("cs", "goal_ms"),
    "quant": ("cs", "goal_quant"),
    "upsc": ("common", "goal_upsc"),
}
VISIBLE = {
    "designer": {"design"}, "founder": {"founder"},
    "gate": {"cs", "common"}, "quant": {"cs", "common"}, "ms": {"cs", "common"},
    "upsc": {"cs", "econ", "common"},
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


class DeepGoalCoverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.environ.get("DATABASE_URL"):
            raise unittest.SkipTest("DATABASE_URL must name the disposable built graph database")
        cls.conn = connect()
        db.use(cls.conn)
        cls.owners = {}
        cls.goal_graphs = {}
        cls.needs = set()
        cls.source_goals = {}
        for skill_id, graph in cls.conn.execute("SELECT id, graph FROM kg_nodes WHERE kind = 'skill'").fetchall():
            cls.owners[skill_id] = graph
        for goal_id, graph in cls.conn.execute("SELECT id, graph FROM kg_nodes WHERE kind = 'goal'").fetchall():
            cls.goal_graphs[goal_id] = graph
        for src, dst in cls.conn.execute("SELECT src, dst FROM kg_edges WHERE type = 'needs'").fetchall():
            cls.needs.add((src, dst))
        for graph in GRAPHS:
            path = ROOT / graph / "goals.json"
            if path.exists():
                for goal in read_json(path):
                    cls.source_goals[goal["id"]] = goal

    def test_six_goals_are_seeded_as_nodes(self):
        for pack, (graph, goal_id) in PACK_GOALS.items():
            self.assertEqual(self.goal_graphs.get(goal_id), graph, f"{pack}: missing goal node {goal_id} in {graph}")

    def test_pack_units_resolve_and_are_linked_to_the_goal(self):
        for pack, unit_ids in PACK_UNITS.items():
            graph, goal_id = PACK_GOALS[pack]
            goal = self.source_goals.get(goal_id)
            self.assertIsNotNone(goal, f"{pack}: missing source goal {goal_id}")
            linked = {link["skill"] for link in goal["skills"]}
            self.assertLessEqual(unit_ids, linked, f"{pack}: pack units not linked: {sorted(unit_ids - linked)}")
            if pack in ("ms", "upsc"):
                self.assertEqual(linked, unit_ids, f"{pack}: goal may contain only existing pack skill units")
            for skill_id in unit_ids:
                self.assertIn(skill_id, self.owners, f"{pack}: unresolved skill {skill_id}")
                self.assertIn(self.owners[skill_id], VISIBLE[pack], f"{pack}: {skill_id} leaks from {self.owners[skill_id]}")
                self.assertIn((goal_id, skill_id), self.needs, f"{pack}: missing loaded needs edge to {skill_id}")

            for skill_id in linked:
                self.assertIn(skill_id, self.owners, f"{pack}: goal has unresolved skill {skill_id}")
                self.assertIn(self.owners[skill_id], VISIBLE[pack], f"{pack}: goal edge leaks to {self.owners[skill_id]}")

        gate_goal = self.source_goals[PACK_GOALS["gate"][1]]
        for link in gate_goal["skills"]:
            self.assertIn(self.owners.get(link["skill"]), VISIBLE["gate"], link["skill"])

    def test_new_goal_weights_and_edges_remain_proposed(self):
        for goal_id in ("goal_quant", "goal_ms", "goal_upsc"):
            goal = self.source_goals.get(goal_id)
            self.assertIsNotNone(goal, f"missing source goal {goal_id}")
            self.assertEqual((goal.get("review") or {}).get("status"), "proposed", goal_id)

    def test_upsc_is_a_common_shared_pool_goal(self):
        goal = self.source_goals.get("goal_upsc")
        self.assertIsNotNone(goal)
        self.assertEqual({link["skill"] for link in goal["skills"]}, PACK_UNITS["upsc"])
        self.assertEqual({self.owners.get(link["skill"]) for link in goal["skills"]}, VISIBLE["upsc"])
        for link in goal["skills"]:
            self.assertEqual(link.get("graph"), self.owners[link["skill"]], link["skill"])
        self.assertEqual({self.owners.get(link["skill"]) for link in goal["skills"]} & {"founder", "design", "me"}, set())
        for graph, expected in (("cs", {"cs", "common"}), ("econ", {"econ", "common"}), ("common", {"common"})):
            self.assertEqual({row["graph"] for row in retrieve.goal_skills(graph, "goal_upsc")}, expected)

    def test_graph_edges_stay_within_graph_or_shared_pool(self):
        leaked = self.conn.execute(
            """SELECT src, dst FROM kg_edges WHERE NOT (
                   src_graph IN (graph, 'common') AND dst_graph IN (graph, 'common')
                   AND (graph NOT IN ('founder', 'design') OR (src_graph = graph AND dst_graph = graph))
               ) LIMIT 1"""
        ).fetchall()
        self.assertEqual(leaked, [])

    def test_founder_and_designer_keep_held_resources_out(self):
        for graph in ("founder", "design"):
            policy = read_json(ROOT / graph / "ext" / "resource_rights.json")
            held = {resource_id for resource_id, rule in policy.items()
                    if rule["disposition"] in {"conditional", "unverified"}}
            loaded = {row[0] for row in self.conn.execute(
                "SELECT id FROM kg_nodes WHERE kind = 'resource' AND graph = %s", (graph,)
            ).fetchall()}
            self.assertFalse(held & loaded, f"{graph}: held or unclear resources were loaded")

    @classmethod
    def tearDownClass(cls):
        db.use(None)
        cls.conn.close()


if __name__ == "__main__":
    unittest.main()
