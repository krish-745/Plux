import unittest

from experiments.knowledge_tracing_study.selective import fit_threshold


class SelectiveTest(unittest.TestCase):
    def test_small_samples_abstain(self):
        self.assertIsNone(fit_threshold([(0.9, 0)] * 5, [0.5, 0.9]).score)

    def test_large_safe_sample_accepts(self):
        result = fit_threshold([(0.9, 0)] * 2000 + [(0.1, 1)] * 100, [0.5, 0.9])
        self.assertTrue(result.accepts(0.9))
        self.assertFalse(result.accepts(0.1))
        self.assertLessEqual(result.upper_bound, 0.05)
