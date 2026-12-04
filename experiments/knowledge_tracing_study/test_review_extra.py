import math
import unittest

from experiments.knowledge_tracing_study.review import half_life_recall
from experiments.knowledge_tracing_study.review_extra import HLR, DueReview, VariableLadder, allocate_due


class ReviewExtraTest(unittest.TestCase):
    def test_hlr_uses_explicit_half_life_and_target(self):
        model = HLR(5, 0.8)
        due = model.observe(True, 10)
        self.assertAlmostEqual(half_life_recall(due - 10, 5), 0.8)
        self.assertGreater(HLR(10).observe(True, 10), due)
        self.assertEqual(model.observe(False, 10), due)
        with self.assertRaises(TypeError):
            HLR()
        for value in (0, -1, math.nan, math.inf):
            with self.assertRaises(ValueError):
                HLR(value)
        for value in (0, 1, math.nan):
            with self.assertRaises(ValueError):
                HLR(5, value)

    def test_variable_ladder_clamps_to_actual_rung_count(self):
        for intervals in ((2.0,), (1.0, 4.0), (1.0, 3.0, 7.0, 14.0, 30.0, 60.0, 120.0)):
            ladder = VariableLadder(intervals)
            for _ in range(12):
                due = ladder.observe(True, 10)
            self.assertEqual(due, 10 + intervals[-1])
            for _ in range(12):
                due = ladder.observe(False, 10)
            self.assertEqual(due, 10 + intervals[0])
        for intervals in ((), (0,), (1, 1), (2, 1), (1, math.nan)):
            with self.assertRaises(ValueError):
                VariableLadder(intervals)
        with self.assertRaises(ValueError):
            VariableLadder((1, 2), 2)

    def test_budget_orders_due_only_and_skips_unaffordable(self):
        reviews = [
            DueReview("future", 11),
            DueReview("later", 9, 1),
            DueReview("expensive", 1, 4),
            DueReview("first", 2, 2),
            DueReview("tie", 2, 1),
        ]
        self.assertEqual([r.item for r in allocate_due(reviews, 10, 3)], ["first", "tie"])
        self.assertEqual(allocate_due(reviews, 10, 0), [])
        self.assertEqual([r.item for r in allocate_due(reviews, 2, 10)], ["expensive", "first", "tie"])
        self.assertEqual(len(reviews), 5)

    def test_invalid_observations_and_budget(self):
        for model in (HLR(5), VariableLadder()):
            for correct, now in ((1, 1), (True, math.nan)):
                with self.assertRaises(ValueError):
                    model.observe(correct, now)
        for reviews, now, budget in (
            ([], 1, -1),
            ([], math.inf, 1),
            ([DueReview("x", 1, 0)], 1, 2),
            ([DueReview("x", 1), DueReview("x", 2)], 1, 2),
        ):
            with self.assertRaises(ValueError):
                allocate_due(reviews, now, budget)


if __name__ == "__main__":
    unittest.main()
