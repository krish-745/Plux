import unittest
from decimal import Decimal

from experiments.knowledge_tracing_study.forget_se import Event as SourceEvent
from experiments.knowledge_tracing_study.schema import Event, from_forget


class SchemaTest(unittest.TestCase):
    def test_no_fabricated_assistance_or_binary_result(self):
        event = from_forget(SourceEvent(2, "u", "q", "s", 100, Decimal(".7")))
        self.assertIsNone(event.first_independent)
        self.assertIsNone(event.correctness)
        self.assertIsNone(event.timestamp)
        self.assertFalse(event.proof_eligible)

    def test_unknown_independence_cannot_authorize_proof(self):
        with self.assertRaises(ValueError):
            Event("s", "e", "u", "q", ("k",), None, None, proof_eligible=True)
