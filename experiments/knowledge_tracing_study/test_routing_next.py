import unittest

from experiments.knowledge_tracing_study import routing_next
from experiments.knowledge_tracing_study.worlds import Action, Item


class RoutingNextTest(unittest.TestCase):
    def test_difficulty_sensitive_gain_is_separate_from_fixed_gain_control(self):
        gains = []
        for mechanism in ("fixed_gain", "difficulty_sensitive"):
            world = routing_next.RoutingWorld("continuous", 1, "learner", {"skill": 0.2}, mechanism=mechanism)
            world.step(Action(Item("item", "skill", "family", 0.9), 0, "first"))
            _, truth = world.probe(Action(Item("probe", "skill", "family", 0.5), 1, "probe", practice=False))
            gains.append(truth.skill_strength)
        self.assertGreater(gains[0], gains[1])

    def test_fit_blend_and_gate_use_development_only(self):
        rows = [(0.1, 0.9, 0.2, 1), (0.1, 0.9, 0.8, 1)]
        rule = routing_next.choose_rules(rows)
        self.assertEqual(rule["blend_weight_lkt"], 0)
        self.assertIn(rule["variance_threshold"], (0.2, 0.4, 0.6, 0.8, 1.1))
        with self.assertRaises(ValueError):
            routing_next.choose_rules([])

    def test_paired_budget_and_determinism(self):
        rules = {"blend_weight_lkt": 0.5, "variance_threshold": 0.5}
        pfa, lkt = (0, 0, 0, 0), (0, 0, 0, 0, 0)
        for policy in routing_next.POLICIES:
            a = routing_next.run_arm(policy, 10, 0, "continuous", "power", pfa, lkt, rules, steps=3)
            self.assertEqual(a, routing_next.run_arm(policy, 10, 0, "continuous", "power", pfa, lkt, rules, steps=3))
            self.assertEqual(a["practice_actions"], 3)
            self.assertEqual(a["item_diversity"], 3)
            self.assertTrue(0 <= a["fresh_accuracy"] <= 1)

    def test_seed_disjointness(self):
        with self.assertRaises(ValueError):
            routing_next.benchmark(seeds=(81235,), learners=2)
