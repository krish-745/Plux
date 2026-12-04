import unittest

from experiments.knowledge_tracing_study.gates import Item, Response
from experiments.knowledge_tracing_study.prototype_proof import PrototypeProof
from experiments.prototype_2 import mastery


class PrototypeProofTest(unittest.TestCase):
    def test_actual_mastery_rule_and_latest_miss(self):
        gate = PrototypeProof("v1", ("a", "b"))
        for i in range(8):
            item = Item(f"item-{i}", "a" if i % 2 else "b", "v1", 0)
            gate.update(Response(str(i), item, True, True, True, True, True, True))
            state = gate.state()
            self.assertEqual(gate.passes(), mastery.meets_proof(state, state.var, gate.cfg))
        event = Response("miss", Item("miss", "a", "v1", 0), False, True, True, True, True, True)
        gate.update(event)
        self.assertFalse(gate.passes())

    def test_common_bar_is_optional_and_does_not_accept_invalid(self):
        gate = PrototypeProof("v1", ("a",), require_two_families=True)
        item = Item("i", "a", "v1", 0)
        self.assertFalse(gate.update(Response("x", item, True, True, False, True, True, True)))
        self.assertEqual(gate.decision(), "INSUFFICIENT_BANK")
