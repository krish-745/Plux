import unittest

from experiments.knowledge_tracing_study.five_routing import benchmark as study
from experiments.knowledge_tracing_study.pfa_study.model import PFA


class FiveRoutingTests(unittest.TestCase):
    def setUp(self):
        self.pfa = PFA((), (0, 0, 0, 0), False, 0, 1, True, 0)
        self.lkt = (0, 0, 0, 0, 0)

    def test_shadow_irt_updates_from_first_answer_for_all_policies(self):
        for arm in study.ARMS:
            state = study.new_states(self.lkt)
            before = (state["irt"].theta, state["irt"].variance)
            study.prediction(arm, state, self.pfa, 0, {"pfa": None, "lkt": None})
            study.observe(state, 1, 0, True)
            self.assertNotEqual(before, (state["irt"].theta, state["irt"].variance))
            self.assertEqual(state["clean_calibrated"], 1)

    def test_both_handoffs_respect_rule_and_calibration(self):
        for name, starter in (("pfa_to_irt", "pfa"), ("lkt_to_irt", "lkt")):
            state = study.new_states(self.lkt)
            rules = {"pfa": (1, 1.0), "lkt": (1, 1.0)}
            self.assertFalse(study.prediction(name, state, self.pfa, 0, rules)[1])
            study.observe(state, 1, 0, True)
            self.assertTrue(study.prediction(name, state, self.pfa, 0, rules)[1])
            self.assertFalse(study.prediction(name, state, self.pfa, 0, rules, calibrated=False)[1])
            rules[starter] = None
            self.assertFalse(study.prediction(name, state, self.pfa, 0, rules)[1])

    def test_never_switch_candidate_wins_when_starter_is_better(self):
        rows = [
            {
                "outcome": 1,
                "pfa": 0.9,
                "lkt": 0.9,
                "irt": 0.2,
                "variance": 0.1,
                "clean_calibrated": 10,
                "calibrated": True,
            }
            for _ in range(5)
        ]
        rules, _ = study.select_rules(rows)
        self.assertIsNone(rules["pfa"])
        self.assertIsNone(rules["lkt"])

    def test_common_budget_and_determinism(self):
        rules = {"pfa": (1, 1), "lkt": (1, 1)}
        for arm in study.ARMS:
            a = study.simulate_arm(arm, 10, 0, "continuous", "power", "fixed_gain", self.pfa, self.lkt, rules, 4)
            b = study.simulate_arm(arm, 10, 0, "continuous", "power", "fixed_gain", self.pfa, self.lkt, rules, 4)
            self.assertEqual(a, b)
            self.assertEqual(a["practice_actions"], 4)
            self.assertEqual(len(set(a["items_selected"])), 4)
