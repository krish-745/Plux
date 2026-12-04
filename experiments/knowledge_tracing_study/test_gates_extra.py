import itertools
import math
import unittest
from dataclasses import replace

from experiments.knowledge_tracing_study.gates import Item, Response
from experiments.knowledge_tracing_study.gates_extra import (
    BernoulliMixtureE,
    BetaBinomial,
    HoeffdingConfidenceSequence,
    TwoStateBayes,
    WilsonLowerBound,
)


class ExtraGatesTest(unittest.TestCase):
    def response(self, i, correct=True, **changes):
        item = Item(str(i), str(i % 2), "v1", 0)
        return replace(Response(str(i), item, correct, True, True, True, True, True), **changes)

    def factories(self):
        return [
            lambda: BetaBinomial("v1", ["0", "1"], 1, 1, 0.5, 0.6),
            lambda: WilsonLowerBound("v1", ["0", "1"], 0.1, 0.05),
            lambda: HoeffdingConfidenceSequence("v1", ["0", "1"], 0.1, 0.05),
            lambda: BernoulliMixtureE("v1", ["0", "1"], 0.5, [0.9], [1], 0.5),
            lambda: TwoStateBayes("v1", ["0", "1"], 0.5, 0.2, 0.1, 0.6),
        ]

    def test_common_filter_ledger_and_latest_response(self):
        for factory in self.factories():
            gate = factory()
            self.assertEqual(gate.decision(), "PROVISIONAL")
            self.assertFalse(gate.update(self.response(0, fresh=False)))
            self.assertTrue(gate.update(self.response(0)))
            self.assertFalse(gate.update(self.response(0)))
            self.assertTrue(gate.update(self.response(1)))
            snapshot = gate.snapshot()
            replay = factory()
            for raw in snapshot["events"]:
                self.assertTrue(replay.update(Response(**{**raw, "item": Item(**raw["item"])})))
            self.assertEqual(snapshot, replay.snapshot())
            gate.update(self.response(2, False))
            self.assertNotEqual(gate.decision(), "PROVEN")

    def test_beta_posterior_analytic(self):
        gate = BetaBinomial("v1", ["0", "1"], 1, 1, 0.5, 0.8)
        self.assertAlmostEqual(gate.statistic(), 0.5)
        gate.update(self.response(0))
        self.assertAlmostEqual(gate.statistic(), 0.75)
        gate.update(self.response(1))
        self.assertAlmostEqual(gate.statistic(), 0.875)
        self.assertEqual(gate.decision(), "PROVEN")
        gate.update(self.response(2, False))
        self.assertAlmostEqual(gate.statistic(), 0.6875)

    def test_wilson_and_hoeffding_bounds(self):
        wilson = WilsonLowerBound("v1", ["0", "1"], 0.3, 0.05)
        cs = HoeffdingConfidenceSequence("v1", ["0", "1"], 0.3, 0.05)
        for i in range(10):
            wilson.update(self.response(i))
            cs.update(self.response(i))
        z = wilson.z
        self.assertAlmostEqual(wilson.statistic(), 10 / (10 + z * z))
        self.assertAlmostEqual(cs.statistic(), 1 - math.sqrt(math.log(110 / 0.05) / 20))
        self.assertEqual(cs.decision(), "PROVEN")
        self.assertLess(cs.statistic(), wilson.statistic())

    def test_e_process_expectation_and_subnull(self):
        for p in (0.3, 0.5):
            for n in range(1, 7):
                expectation = 0
                for path in itertools.product((False, True), repeat=n):
                    gate = BernoulliMixtureE("v1", ["0", "1"], 0.5, [0.6, 0.9], [1, 2], 0.05)
                    for i, correct in enumerate(path):
                        gate.update(self.response(i, correct))
                    expectation += math.exp(gate.statistic()) * p ** sum(path) * (1 - p) ** (n - sum(path))
                self.assertLessEqual(expectation, 1 + 1e-12)
                if p == 0.5:
                    self.assertAlmostEqual(expectation, 1)

    def test_latent_posterior_and_failures(self):
        gate = TwoStateBayes("v1", ["0", "1"], 0.5, 0.2, 0.1, 0.7)
        gate.update(self.response(0))
        self.assertAlmostEqual(gate.statistic(), 0.9 / 1.1)
        gate.update(self.response(1, False))
        self.assertAlmostEqual(gate.statistic(), 0.09 / (0.09 + 0.16))

    def test_invalid_configuration(self):
        for make in (
            lambda: BetaBinomial("v", ["a"], 0, 1, 0.5, 0.9),
            lambda: BetaBinomial("v", ["a"], 1, 1, float("nan"), 0.9),
            lambda: WilsonLowerBound("v", ["a"], 0.5, 0.5),
            lambda: HoeffdingConfidenceSequence("v", ["a"], 0.5, 0),
            lambda: BernoulliMixtureE("v", ["a"], 0.5, [0.4], [1], 0.05),
            lambda: BernoulliMixtureE("v", ["a"], 0.5, [0.7], [0], 0.05),
            lambda: TwoStateBayes("v", ["a"], 0.5, 0.7, 0.4, 0.9),
        ):
            with self.assertRaises(ValueError):
                make()


if __name__ == "__main__":
    unittest.main()
