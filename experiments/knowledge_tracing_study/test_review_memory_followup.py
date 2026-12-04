import unittest

from experiments.knowledge_tracing_study import memory_models
from experiments.knowledge_tracing_study import review_memory_followup as followup


class MemoryReviewTests(unittest.TestCase):
    def test_due_uses_current_history_and_threshold(self):
        # With a half-life of one day, recall crosses 0.7 after one day.
        model = memory_models.Model("hlr", (0, 0, 0, 0))
        self.assertEqual(followup.next_due(model, 10, 1, 0, 1), 11)
        with self.assertRaises(ValueError):
            followup.next_due(model, 0, 0, 0, 0)

    def test_seed_partitions_are_disjoint(self):
        with self.assertRaises(ValueError):
            followup.benchmark((1,), (1,), (2, 3))

    def test_model_policy_accounting_and_determinism(self):
        model = memory_models.Model("hlr", (0, 0, 0, 0))
        for mode in ("due_only", "matched_spend"):
            a = followup.run_model_arm(model, 1, "continuous", "power", mode, skills=4, days=8, budget=2)
            b = followup.run_model_arm(model, 1, "continuous", "power", mode, skills=4, days=8, budget=2)
            self.assertEqual(a, b)
            self.assertEqual(a["spent"] + a["unused"], a["available_budget"])
            if mode == "matched_spend":
                self.assertEqual(a["spent"], a["available_budget"])
            else:
                self.assertEqual(a["early"], 0)

    def test_generated_histories_are_valid_and_reproducible(self):
        a = followup.histories((1,), days=25, skills=3)
        self.assertEqual(a, followup.histories((1,), days=25, skills=3))
        self.assertGreater(len(memory_models.examples(a)), 0)


if __name__ == "__main__":
    unittest.main()
