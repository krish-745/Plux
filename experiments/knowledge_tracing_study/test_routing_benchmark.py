import unittest

from experiments.knowledge_tracing_study.routing_benchmark import run


class RoutingTest(unittest.TestCase):
    def test_paired_comparison_repeats_and_respects_budget(self):
        first = run(seed=1, learners=4, steps=2)
        self.assertEqual(first, run(seed=1, learners=4, steps=2))
        self.assertEqual(first["study_actions_each"], 2)
        self.assertEqual(len(first["mean_assessment_accuracy"]), 5)
