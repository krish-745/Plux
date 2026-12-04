import unittest

from experiments.knowledge_tracing_study.gate_benchmark import interval, run


class GateBenchmarkTest(unittest.TestCase):
    def test_deterministic_and_bounded_counts(self):
        a = run(123, 8, 5)
        self.assertEqual(a, run(123, 8, 5))
        for value in a["results"].values():
            self.assertLessEqual(value["false_proofs"], value["proofs"])
            self.assertLessEqual(value["proofs"], 8)
            self.assertEqual(value["nonmastered"] + value["truly_mastered"], 8)

    def test_interval_handles_no_awards(self):
        self.assertIsNone(interval(0, 0))
        lo, hi = interval(0, 100)
        self.assertEqual(lo, 0)
        self.assertGreater(hi, 0)
