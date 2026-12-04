import math
import unittest

import numpy as np

from experiments.knowledge_tracing_study.predictors_extra import (
    DiagnosticIRT,
    TimeLKT,
    bkt_log_likelihood,
    fit_bkt,
    fit_time_lkt,
)


class TimeLKTTest(unittest.TestCase):
    def test_missing_is_distinct_from_zero_gap_and_breaks_chain(self):
        model = TimeLKT([0] * 7)
        np.testing.assert_array_equal(model.features(0, 10)[-2:], [0, 1])
        model.observe(1, 10)
        np.testing.assert_array_equal(model.features(0, 10)[-2:], [0, 0])
        self.assertAlmostEqual(model.features(0, 86410)[-2], math.log(2))
        model.observe(0, None)
        np.testing.assert_array_equal(model.features(0, 86410)[-2:], [0, 1])
        model.observe(1, 20)
        with self.assertRaises(ValueError):
            model.observe(1, 19)
        self.assertEqual(model.last_timestamp, 20)

    def test_fit_uses_prior_events_and_guess_floor(self):
        histories = [[(0, 0.25, 0, 0), (0, 0.25, 1, 86400)]] * 15
        coefficients = fit_time_lkt(histories)
        self.assertEqual(coefficients, fit_time_lkt(histories))
        model = TimeLKT(coefficients)
        before = model.predict(0, 0.25, 0)
        model.observe(0, 0)
        self.assertGreater(model.predict(0, 0.25, 86400), before)
        self.assertGreaterEqual(before, 0.25)
        with self.assertRaises(ValueError):
            fit_time_lkt([])


class BKTTest(unittest.TestCase):
    def test_fit_improves_trajectory_likelihood_and_resets_prior(self):
        histories = [
            [(0, 0.2, y) for y in outcomes] for outcomes in ([0, 0, 1, 1, 1], [0, 1, 1, 1, 1], [0, 0, 0, 1, 1])
        ] * 10
        initial = bkt_log_likelihood(histories, 0.45, 0.06, 0.12)
        params = fit_bkt(iter(histories))
        self.assertGreater(bkt_log_likelihood(histories, *params), initial + 1)
        self.assertEqual(params, fit_bkt(histories))
        self.assertNotAlmostEqual(
            bkt_log_likelihood(histories, *params), bkt_log_likelihood([sum(histories, [])], *params)
        )
        with self.assertRaises(ValueError):
            fit_bkt([])


class DiagnosticIRTTest(unittest.TestCase):
    def test_information_matches_expected_posterior_entropy(self):
        model = DiagnosticIRT()
        mass = model.mass.copy()
        p = model.likelihood(0.4, 0.2)
        chance = float(mass @ p)

        def entropy(weights):
            positive = weights[weights > 0]
            return -float(positive @ np.log(positive))

        expected = (
            entropy(mass) - chance * entropy(mass * p / chance) - (1 - chance) * entropy(mass * (1 - p) / (1 - chance))
        )
        self.assertAlmostEqual(model.information_gain(0.4, 0.2), expected)
        np.testing.assert_array_equal(model.mass, mass)
        self.assertGreater(model.information_gain(0), model.information_gain(8))
        model.observe(1, 0)
        self.assertNotAlmostEqual(model.information_gain(0.4, 0.2), expected)
        model.mass[:] = 0
        model.mass[20] = 1
        self.assertAlmostEqual(model.information_gain(0), 0)


if __name__ == "__main__":
    unittest.main()
