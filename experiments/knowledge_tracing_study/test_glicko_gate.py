import unittest

from experiments.knowledge_tracing_study.gates import Item, Response
from experiments.knowledge_tracing_study.glicko_gate import GlickoGate


class GlickoGateTest(unittest.TestCase):
    def test_uncertainty_and_evidence(self):
        gate = GlickoGate("v1", ("a", "b"))
        before = gate.rating_state()
        event = Response("1", Item("i1", "a", "v1", 0), True, True, True, True, True, True)
        self.assertTrue(gate.update(event))
        self.assertFalse(gate.update(event))
        after = gate.rating_state()
        self.assertGreater(after[0], before[0])
        self.assertLess(after[1], before[1])
        self.assertEqual(gate.decision(), "PROVISIONAL")

    def test_guess_aware_gives_less_credit_to_lucky_correct_answer(self):
        plain = GlickoGate("v1", ("a", "b"))
        aware = GlickoGate("v1", ("a", "b"), guess_aware=True)
        event = Response("1", Item("i1", "a", "v1", 0, guess=0.25), True, True, True, True, True, True)
        plain.update(event)
        aware.update(event)
        self.assertLess(aware.rating_state()[0], plain.rating_state()[0])

    def test_bad_inputs_rejected(self):
        with self.assertRaises(ValueError):
            GlickoGate("v1", ("a", "b"), deviation=0)
