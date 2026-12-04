import math
import unittest
from dataclasses import replace

from experiments.knowledge_tracing_study.gates import Item, Response
from experiments.knowledge_tracing_study.gates_decision import BayesianDecisionRisk, ConfidenceBoundCurtailment


class DecisionGatesTest(unittest.TestCase):
    def setUp(self):
        self.bank = tuple(Item(str(i), str(i % 2), "v1", 0) for i in range(4))

    def event(self, i, correct=True):
        return Response(str(i), self.bank[i], correct, True, True, True, True, True)

    def risk(self, **changes):
        params = dict(false_pass_cost=1, false_reject_cost=1, question_cost=0, defer_cost=1)
        params.update(changes)
        return BayesianDecisionRisk("v1", self.bank, [-2, 2], [1, 1], 0, **params)

    def curtail(self, **changes):
        params = dict(required_successes=3, tail_probability=0.1, pass_probability=0.95, reject_probability=0.05)
        params.update(changes)
        return ConfidenceBoundCurtailment("v1", self.bank, [-2, 2], [1, 1], 0, **params)

    def test_common_filter_frozen_order_and_replay(self):
        for factory in (self.risk, self.curtail):
            gate = factory()
            self.assertFalse(gate.update(self.event(1)))
            self.assertFalse(gate.update(replace(self.event(0), fresh=False)))
            self.assertFalse(gate.update(replace(self.event(0), item=replace(self.bank[0], difficulty=1))))
            self.assertTrue(gate.update(self.event(0)))
            self.assertFalse(gate.update(self.event(0)))
            replay = factory()
            for raw in gate.snapshot()["events"]:
                self.assertTrue(replay.update(Response(**{**raw, "item": Item(**raw["item"])})))
            self.assertEqual(gate.snapshot(), replay.snapshot())

    def test_posterior_and_risk_decisions(self):
        gate = self.risk()
        self.assertTrue(gate.update(self.event(0)))
        self.assertAlmostEqual(gate.statistic(), 1 / (1 + math.exp(-2)))
        self.assertTrue(gate.update(self.event(1)))
        self.assertEqual(gate.decision(), "PROVEN")
        self.assertFalse(gate.update(self.event(2)))
        rejected = self.risk()
        self.assertTrue(rejected.update(self.event(0, False)))
        self.assertEqual(rejected.decision(), "REJECTED")
        deferred = self.risk(question_cost=1, defer_cost=0.01)
        self.assertEqual(deferred.decision(), "DEFERRED")

    def test_curtailment_predictive_bounds_and_terminal(self):
        gate = self.curtail()
        low, high = gate.bounds()
        p = self.bank[0].probability(-2)
        self.assertAlmostEqual(low, 4 * p**3 * (1 - p) + p**4)
        self.assertLess(low, high)
        for i in range(2):
            self.assertTrue(gate.update(self.event(i)))
        self.assertEqual(gate.decision(), "PROVEN")
        guaranteed = self.curtail(pass_probability=1)
        for i in range(3):
            self.assertTrue(guaranteed.update(self.event(i)))
        self.assertEqual(guaranteed.bounds(), (1, 1))
        self.assertEqual(guaranteed.decision(), "PROVEN")
        rejected = self.curtail()
        self.assertTrue(rejected.update(self.event(0, False)))
        self.assertTrue(rejected.update(self.event(1, False)))
        self.assertEqual(rejected.decision(), "REJECTED")
        self.assertFalse(rejected.update(self.event(2)))

    def test_defer_at_end_when_family_bar_not_met(self):
        bank = (self.bank[0], self.bank[2], self.bank[1])
        gate = ConfidenceBoundCurtailment("v1", bank, [-1, 1], [1, 1], 0, 2, 0.1, 0.99, 0.01)
        for i, correct in enumerate((True, True, False)):
            self.assertTrue(gate.update(Response(str(i), bank[i], correct, True, True, True, True, True)))
        self.assertEqual(gate.decision(), "DEFERRED")

    def test_invalid_configuration_and_insufficient_bank(self):
        with self.assertRaises(ValueError):
            self.risk(false_pass_cost=-1)
        with self.assertRaises(ValueError):
            self.curtail(required_successes=5)
        with self.assertRaises(ValueError):
            BayesianDecisionRisk("v1", self.bank + (self.bank[0],), [-1, 1], [1, 1], 0, 1, 1, 0, 1)
        gate = ConfidenceBoundCurtailment("v1", [self.bank[0]], [-1, 1], [1, 1], 0, 1, 0.1, 0.9, 0.1)
        self.assertEqual(gate.decision(), "INSUFFICIENT_BANK")
        self.assertFalse(gate.update(self.event(0)))


if __name__ == "__main__":
    unittest.main()
