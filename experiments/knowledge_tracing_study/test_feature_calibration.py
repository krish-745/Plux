import unittest
from decimal import Decimal

from experiments.knowledge_tracing_study.feature_calibration import evaluate, fit, item_split
from experiments.knowledge_tracing_study.forget_se import Event
from experiments.knowledge_tracing_study.replay import split


class FeatureCalibrationTest(unittest.TestCase):
    def test_direction_explanation_and_unseen_fallback(self):
        prior = fit([("easy", 1)] * 30 + [("hard", 0)] * 30)
        self.assertLess(prior.explain("easy")["difficulty"], prior.explain("hard")["difficulty"])
        self.assertEqual(prior.probability("unknown"), prior.global_probability)
        self.assertTrue(prior.explain("unknown")["fallback"])
        self.assertEqual(prior.explain("easy")["training_responses"], 30)

    def test_training_isolated_from_held_out_items_and_learners(self):
        train_user = next(str(i) for i in range(1000) if split(str(i)) == "train")
        test_user = next(str(i) for i in range(1000) if split(str(i)) == "test")
        train_item = next(str(i) for i in range(1000) if item_split(str(i)) == "train")
        test_item = next(str(i) for i in range(1000) if item_split(str(i)) == "test")

        def event(row, user, item, score):
            return Event(row, user, item, "observed", row, Decimal(score))

        events = [
            event(1, train_user, train_item, 1),
            event(2, train_user, test_item, 0),
            event(3, test_user, train_item, 0),
            event(4, test_user, test_item, 1),
        ]
        baseline = evaluate(events)
        changed = evaluate(
            [
                events[0],
                event(2, train_user, test_item, 1),
                event(3, test_user, train_item, 1),
                event(4, test_user, test_item, 0),
            ]
        )
        self.assertEqual(baseline["training_observations"], 1)
        self.assertEqual(baseline["test_observations"], 1)
        self.assertEqual(baseline["global_probability"], changed["global_probability"])
        self.assertEqual(baseline["training_sequence_counts"], changed["training_sequence_counts"])
        self.assertNotEqual(baseline["metrics"]["sequence"]["brier"], changed["metrics"]["sequence"]["brier"])

    def test_invalid_and_empty_inputs(self):
        for rows in ([], [("x", 0.5)], [("", 1)]):
            with self.assertRaises(ValueError):
                fit(rows)
        with self.assertRaises(ValueError):
            fit([("x", 1)], strength=float("nan"))


if __name__ == "__main__":
    unittest.main()
