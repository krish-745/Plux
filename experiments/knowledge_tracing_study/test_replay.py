import unittest
from decimal import Decimal

from experiments.knowledge_tracing_study.forget_se import Event
from experiments.knowledge_tracing_study.replay import sequences, split


class ReplayTest(unittest.TestCase):
    def test_split_is_learner_stable(self):
        self.assertEqual(split("a"), split("a"))

    def test_ties_partial_and_repeated_are_not_evidence(self):
        rows = [
            Event(1, "a", "i", "s", 1, Decimal("0.5")),
            Event(2, "a", "i", "s", 2, Decimal("1")),
            Event(3, "a", "j", "s", 3, Decimal("1")),
            Event(4, "a", "k", "s", 3, Decimal("0")),
            Event(5, "a", "l", "s", 4, Decimal("1")),
        ]
        seq, excluded = sequences(rows)
        self.assertEqual([x.item for x in seq["a", "s"]], ["l"])
        self.assertEqual(excluded, {"partial_score": 1, "repeated_item": 1, "tied_order": 2})
