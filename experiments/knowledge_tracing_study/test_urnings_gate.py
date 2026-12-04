import unittest

from experiments.knowledge_tracing_study.gates import Item, Response
from experiments.knowledge_tracing_study.urnings_gate import UrningsGate


def event(i, correct=True):
    return Response(str(i), Item(f"item-{i}", "a" if i % 2 else "b", "v1", 0), correct, True, True, True, True, True)


class UrningsTest(unittest.TestCase):
    def test_determinism_and_common_filter(self):
        a, b = UrningsGate("v1", ("a", "b"), seed=17), UrningsGate("v1", ("a", "b"), seed=17)
        for i in range(10):
            self.assertTrue(a.update(event(i, i % 3 != 0)))
            self.assertTrue(b.update(event(i, i % 3 != 0)))
        self.assertEqual(a.urn_state(), b.urn_state())
        self.assertFalse(a.update(event(1)))
        learner, items, _ = a.urn_state()
        self.assertTrue(0 <= learner <= a.n)
        self.assertTrue(all(0 <= x <= a.n for x in items.values()))

    def test_selection_probability_logged_and_validated(self):
        gate = UrningsGate("v1", ("a", "b"), selection_probability=lambda item, learner, item_urn: 0.5)
        gate.update(event(0))
        self.assertEqual(gate.urn_state()[2][0]["before_selection"], 0.5)
        bad = UrningsGate("v1", ("a", "b"), selection_probability=lambda item, learner, item_urn: 0)
        bad.update(event(0))
        with self.assertRaises(ValueError):
            bad.statistic()
