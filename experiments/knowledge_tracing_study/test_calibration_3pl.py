import math
import unittest

from experiments.knowledge_tracing_study.calibration_3pl import Answer, ItemPrior, fit


class Calibration3PLTest(unittest.TestCase):
    def setUp(self):
        self.priors = {q: ItemPrior(0, 1, 0, 1.2, 0.2) for q in ("easy", "hard")}

    def calibrate(self, answers, priors=None, **kwargs):
        return fit(answers, self.priors if priors is None else priors, prior_version="v1", version="v2", **kwargs)

    def test_direction_anchor_fixed_parameters_and_variance(self):
        rows = [Answer("easy", 0, 0, 1) for _ in range(30)]
        rows += [Answer("hard", 0, 0, 0) for _ in range(30)]
        result = self.calibrate(rows)
        self.assertLess(result.items["easy"].difficulty, 0)
        self.assertGreater(result.items["hard"].difficulty, 0)
        self.assertAlmostEqual(sum(p.difficulty - p.seed for p in result.items.values()), 0)
        for p in result.items.values():
            self.assertLess(p.variance, 1)
            self.assertEqual((p.discrimination, p.guessing), (1.2, 0.2))
        self.assertEqual((result.prior_version, result.version), ("v1", "v2"))
        self.assertEqual(result.counts, {"easy": 30, "hard": 30})

    def test_pre_answer_uncertainty_reduces_information(self):
        certain = self.calibrate([Answer("easy", 0, 0, 1)] * 10)
        uncertain = self.calibrate([Answer("easy", 0, 10, 1)] * 10)
        self.assertGreater(uncertain.items["easy"].variance, certain.items["easy"].variance)
        self.assertLess(abs(uncertain.anchor_shift), abs(certain.anchor_shift))
        self.assertEqual(uncertain.items["hard"].variance, 1)

    def test_extreme_responses_and_order(self):
        rows = [Answer("easy", -1000, 0, 1), Answer("hard", 1000, 0, 0)]
        result = self.calibrate(rows)
        self.assertEqual(result, self.calibrate(reversed(rows)))
        for p in result.items.values():
            self.assertTrue(math.isfinite(p.difficulty) and math.isfinite(p.variance))
            self.assertGreater(p.variance, 0)

    def test_versioned_prior_and_no_data(self):
        first = self.calibrate([Answer("easy", 0, 0, 1)] * 5)
        second = fit([], first.items, prior_version="v2", version="v3")
        self.assertEqual(second.items, first.items)
        self.assertEqual(second.counts, {"easy": 0, "hard": 0})

    def test_map_matches_one_parameter_score_equation(self):
        priors = {"easy": ItemPrior(0, 1, 0, 1, 0), "hard": ItemPrior(0, 1, 0, 1, 0)}
        result = self.calibrate([Answer("easy", 0, 0, 1)] * 4, priors)
        b = result.items["easy"].difficulty + result.anchor_shift
        probability = 1 / (1 + math.exp(b))
        self.assertAlmostEqual(-4 * (1 - probability) - b, 0, places=6)
        self.assertAlmostEqual(result.items["easy"].variance, 1 / (1 + 4 * probability * (1 - probability)))

    def test_saturated_finite_ability(self):
        result = self.calibrate([Answer("hard", 1e308, 0, 0)])
        self.assertTrue(all(math.isfinite(p.difficulty) and math.isfinite(p.variance) for p in result.items.values()))

    def test_reject_invalid_inputs(self):
        for row in (
            Answer("missing", 0, 0, 1),
            Answer("easy", 0, -1, 1),
            Answer("easy", float("nan"), 0, 1),
            Answer("easy", 0, 0, 0.5),
        ):
            with self.subTest(row=row), self.assertRaises(ValueError):
                self.calibrate([row])
        with self.assertRaises(ValueError):
            self.calibrate([], {"bad": ItemPrior(0, 0, 0, 1, 0)})
        with self.assertRaises(ValueError):
            fit([], self.priors, prior_version="v1", version="v1")


if __name__ == "__main__":
    unittest.main()
