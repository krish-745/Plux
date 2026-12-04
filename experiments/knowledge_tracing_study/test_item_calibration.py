import unittest

from experiments.knowledge_tracing_study.item_calibration import fit


class CalibrationTest(unittest.TestCase):
    def test_easier_item_is_lower_difficulty(self):
        events = [(str(i), "easy", 1) for i in range(20)] + [(str(i), "hard", 0) for i in range(20)]
        result = fit(events, version="v1")
        self.assertLess(result.difficulty["easy"], result.difficulty["hard"])
        self.assertTrue(result.converged)

    def test_rejects_missing_data(self):
        with self.assertRaises(ValueError):
            fit([("a", "q", 0.5)], version="v1")
