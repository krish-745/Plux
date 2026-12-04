import unittest

from experiments.knowledge_tracing_study.hybrid import Handoff, ReadinessRule, fit_blend
from experiments.knowledge_tracing_study.predictors import Counts, GridIRT


class HybridTest(unittest.TestCase):
    def test_validation_fit_selects_lower_loss(self):
        self.assertEqual(fit_blend([(0.9, 0.1, 1)]), 1.0)

    def test_no_handoff_on_uncalibrated_evidence(self):
        hybrid = Handoff(Counts([0] * 4), GridIRT(), ReadinessRule(1, 1.0, 1))
        hybrid.observe(1, 0, 0, clean=True, calibrated=False)
        self.assertEqual(hybrid.clean_calibrated, 0)
        self.assertEqual(hybrid.predict(0, 0, variance=0.5, fresh_calibrated=1), 0.5)
        hybrid.observe(1, 0, 0, clean=True, calibrated=True)
        self.assertEqual(hybrid.clean_calibrated, 1)
        self.assertGreater(hybrid.predict(0, 0, variance=0.5, fresh_calibrated=1), 0.5)
