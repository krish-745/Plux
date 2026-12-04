import unittest

from experiments.knowledge_tracing_study.synthetic_replay import generate, run


class SyntheticReplayTest(unittest.TestCase):
    def test_seed_reproducibility(self):
        self.assertEqual(generate(1, 10, 3), generate(1, 10, 3))
        result = run(1, 20, 3)
        self.assertEqual(result["metrics"]["pfa"]["n"], 12)
