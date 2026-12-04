import unittest

from experiments.knowledge_tracing_study.selective_benchmark import run


class SelectiveBenchmarkTest(unittest.TestCase):
    def test_reproducible_and_abstains_with_small_calibration(self):
        a = run(3, 8, 8, 3)
        self.assertEqual(a, run(3, 8, 8, 3))
        self.assertEqual(a["test_proofs"], 0)
