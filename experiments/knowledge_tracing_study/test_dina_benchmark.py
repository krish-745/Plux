import unittest

from experiments.knowledge_tracing_study.dina_benchmark import run


class DinaBenchmarkTest(unittest.TestCase):
    def test_reproducible_and_valid_counts(self):
        result = run(1, 4, 6)
        self.assertEqual(result, run(1, 4, 6))
        for row in result["results"].values():
            self.assertLessEqual(row["false_proofs"], row["proofs"])
