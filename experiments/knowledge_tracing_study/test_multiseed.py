import unittest

from experiments.knowledge_tracing_study.multiseed import run


class MultiseedTest(unittest.TestCase):
    def test_requires_independent_seed_labels(self):
        with self.assertRaises(ValueError):
            run((1, 1, 2), 4)
