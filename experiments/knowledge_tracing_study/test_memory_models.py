import math
import unittest
from datetime import UTC, datetime, timedelta

from experiments.knowledge_tracing_study.memory_models import Event, Model, compare, examples, fit

START = datetime(2025, 1, 1, tzinfo=UTC)


def event(learner, item, day, outcome):
    return Event(learner, item, START + timedelta(days=day), outcome)


class MemoryModelsTest(unittest.TestCase):
    def setUp(self):
        self.training = [
            [event("a", "x", 0, 1), event("a", "x", 1, 1), event("a", "x", 8, 0), event("a", "x", 10, 1)],
            [event("b", "x", 0, 0), event("b", "x", 2, 1), event("b", "x", 9, 0)],
        ]

    def test_repeat_features_are_prior_only_and_item_scoped(self):
        history = [event("a", "x", 0, 1), event("a", "y", 1, 0), event("a", "x", 3, 0), event("a", "x", 4, 1)]
        rows = examples([history])
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0], ((1.0, math.log(2), 0.0, 1.0, math.log(4)), 3.0, 0))
        self.assertEqual(rows[1][0][1:4], (math.log(2), math.log(2), 0.0))
        changed = history[:2] + [event("a", "x", 3, 1)] + history[3:]
        self.assertEqual(examples([changed])[0][:2], rows[0][:2])
        self.assertNotEqual(examples([changed])[1][0], rows[1][0])

    def test_invalid_or_ambiguous_times_rejected(self):
        invalid = [None, "2025-01-01", datetime(2025, 1, 1)]
        for timestamp in invalid:
            with self.subTest(timestamp=timestamp), self.assertRaises(ValueError):
                examples([[Event("a", "x", timestamp, 1)]])
        for history in ([event("a", "x", 1, 1), event("a", "y", 1, 0)], [event("a", "x", 2, 1), event("a", "x", 1, 0)]):
            with self.assertRaises(ValueError):
                examples([history])
        with self.assertRaises(ValueError):
            examples([[event("a", "x", 0, 1)], [event("a", "x", 1, 0)]])
        with self.assertRaises(ValueError):
            examples([[event("a", "x", 0, 0.5)]])
        with self.assertRaises(ValueError):
            fit([[event("a", "x", 0, 1)]], "hlr")

    def test_half_life_formula_and_time_logistic(self):
        features = (1.0, 0.0, 0.0, 1.0, math.log1p(2))
        hlr = Model("hlr", (1.0, 0.0, 0.0, 0.0))
        self.assertAlmostEqual(hlr.predict(features, 2), 0.5)
        self.assertLess(hlr.predict(features, 4), hlr.predict(features, 2))
        logistic = Model("time_logistic", (0.0, 0.0, 0.0, 0.0, -1.0))
        self.assertLess(logistic.predict(features, 2), 0.5)
        with self.assertRaises(ValueError):
            hlr.predict(features, 0)

    def test_fit_and_held_out_comparison_are_deterministic(self):
        models = {kind: fit(self.training, kind) for kind in ("hlr", "time_logistic")}
        self.assertEqual(models["hlr"], fit(self.training, "hlr"))
        test = [[event("c", "x", 0, 1), event("c", "x", 2, 0), event("c", "x", 3, 1)]]
        scores = compare(models, test)
        self.assertEqual({v["n"] for v in scores.values()}, {2})
        for value in scores.values():
            self.assertTrue(0 <= value["brier"] <= 1)
            self.assertTrue(math.isfinite(value["log_loss"]))
        self.assertNotEqual(scores["hlr"]["brier"], scores["time_logistic"]["brier"])
        self.assertEqual(models["hlr"], fit(self.training, "hlr"))
        with self.assertRaises(ValueError):
            compare(models, [[event("c", "x", 0, 1)]])

    def test_fitting_changes_with_training_outcomes(self):
        altered = [history[:] for history in self.training]
        altered[0][1] = event("a", "x", 1, 0)
        for kind in ("hlr", "time_logistic"):
            self.assertNotEqual(fit(self.training, kind), fit(altered, kind))


if __name__ == "__main__":
    unittest.main()
