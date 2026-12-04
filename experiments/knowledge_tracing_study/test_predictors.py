import unittest

from experiments.knowledge_tracing_study.predictors import BKT, Counts, Elo, GridIRT, LaplaceIRT, fit_counts


class PredictorsTest(unittest.TestCase):
    def test_prediction_precedes_update_and_is_bounded(self):
        for model in (BKT(), Counts([0] * 4), Elo(), GridIRT(), LaplaceIRT()):
            before = model.predict(0, 0.25)
            if isinstance(model, Counts):
                model.observe(1)
            else:
                model.observe(1, 0, 0.25)
            after = model.predict(0, 0.25)
            self.assertTrue(0 <= before <= after <= 1)

    def test_fitting_is_deterministic_and_floor_aware(self):
        data = [[(0, 0.25, 1), (0, 0.25, 0), (0, 0.25, 1)]]
        self.assertEqual(fit_counts(data), fit_counts(data))
        self.assertGreaterEqual(Counts(fit_counts(data)).predict(0, 0.25), 0.25)
