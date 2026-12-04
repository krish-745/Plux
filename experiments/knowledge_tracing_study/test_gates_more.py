import math
import unittest
from dataclasses import replace

from experiments.knowledge_tracing_study.gates import Elo, GridIRT, Item, Response
from experiments.knowledge_tracing_study.gates_more import (
    ConservativeElo,
    DifficultyUncertainGridIRT,
    ParallelElo,
    SequentialGLR,
)


class MoreGatesTest(unittest.TestCase):
    def response(self, i, correct=True, **changes):
        item = Item(str(i), str(i % 2), "v1", 0, guess=0.2)
        return replace(Response(str(i), item, correct, True, True, True, True, True), **changes)

    def factories(self):
        priors = {str(i): [(-1, 1), (1, 1)] for i in range(5)}
        return [
            lambda: SequentialGLR("v1", ["0", "1"], 0, [-1, 0], [1, 2], 0.01),
            lambda: DifficultyUncertainGridIRT("v1", ["0", "1"], [-1, 1], [1, 1], priors, 0, 0.5),
            lambda: ParallelElo("v1", ["0", "1"], 0, 1, 0.01),
            lambda: ConservativeElo("v1", ["0", "1"], 0, 1, -1, 1, 0.1),
        ]

    def test_common_filter_and_replay(self):
        for factory in self.factories():
            gate = factory()
            self.assertEqual(gate.decision(), "PROVISIONAL")
            self.assertFalse(gate.update(self.response(0, fresh=False)))
            for i in range(4):
                self.assertTrue(gate.update(self.response(i)))
            self.assertFalse(gate.update(self.response(0)))
            replay = factory()
            for raw in gate.snapshot()["events"]:
                self.assertTrue(replay.update(Response(**{**raw, "item": Item(**raw["item"])})))
            self.assertEqual(replay.snapshot(), gate.snapshot())
            self.assertEqual(gate.decision(), "PROVISIONAL" if isinstance(gate, ParallelElo) else "PROVEN")
            gate.update(self.response(4, False))
            self.assertEqual(gate.decision(), "PROVISIONAL")

    def test_glr_composite_maxima(self):
        gate = SequentialGLR("v1", ["0", "1"], 0, [-1, 0], [1, 2], 0.2)
        gate.update(self.response(0))
        gate.update(self.response(1, False))

        def likelihood(theta):
            p = self.response(0).item.probability(theta)
            return math.log(p) + math.log1p(-p)

        expected = max(map(likelihood, [1, 2])) - max(map(likelihood, [-1, 0]))
        self.assertAlmostEqual(gate.statistic(), expected)

    def test_uncertainty_integrated_and_missing_rejected(self):
        priors = {"0": [(-2, 1), (2, 3)]}
        gate = DifficultyUncertainGridIRT("v1", ["0", "1"], [-1, 1], [1, 1], priors, 0, 0.5)
        self.assertFalse(gate.update(self.response(1)))
        self.assertTrue(gate.update(self.response(0)))
        item = self.response(0).item

        def marginal(theta):
            return (
                replace(item, difficulty=-2).probability(theta) + 3 * replace(item, difficulty=2).probability(theta)
            ) / 4

        self.assertAlmostEqual(gate.statistic(), marginal(1) / (marginal(-1) + marginal(1)))
        known = DifficultyUncertainGridIRT("v1", ["0", "1"], [-1, 1], [1, 1], {"0": [(0, 1)]}, 0, 0.5)
        standard = GridIRT("v1", ["0", "1"], [-1, 1], [1, 1], 0, 0.5)
        for g in (known, standard):
            g.update(self.response(0, False))
        self.assertAlmostEqual(known.statistic(), standard.statistic())

    def test_split_isolation(self):
        gate = ParallelElo("v1", ["0", "1"], 0, 1, 0.1, True)
        gate.update(self.response(0))
        self.assertEqual(gate.statistic(), 0)
        self.assertGreater(gate.selection_rating(), 0)
        selection = gate.selection_rating()
        gate.update(self.response(1, False))
        self.assertEqual(gate.selection_rating(), selection)
        self.assertLess(gate.statistic(), 0)
        control = Elo("v1", ["0", "1"], 0, 1, 0.1, True)
        control.update(self.response(1, False))
        self.assertEqual(gate.statistic(), control.statistic())

    def test_selection_pass_does_not_satisfy_proof_family_bar(self):
        gate = ParallelElo("v1", ["0", "1"], 0, 1, -10)
        for i in range(4):
            gate.update(self.response(i))
        self.assertEqual(gate.decision(), "PROVISIONAL")

    def test_conservative_margin(self):
        gate = ConservativeElo("v1", ["0", "1"], 0, 1, 0, 1, 2, True)
        self.assertAlmostEqual(gate.statistic(), -2)
        gate.update(self.response(0))
        self.assertLess(gate.statistic(), gate.rating())
        p = self.response(0).item.probability(gate.rating())
        derivative = (p - 0.2) * (1 - p) / 0.8
        self.assertAlmostEqual(gate.statistic(), gate.rating() - 2 / math.sqrt(1 + derivative**2 / (p * (1 - p))))

    def test_bad_parameters(self):
        invalid = [
            lambda: SequentialGLR("v", ["0"], 0, [1], [2], 1),
            lambda: DifficultyUncertainGridIRT("v", ["0"], [0], [1], {"x": [(0, 0)]}, 0, 0.5),
            lambda: ParallelElo("v", ["0"], 0, 0, 1),
            lambda: ConservativeElo("v", ["0"], 0, 1, 1, 0, 2),
        ]
        for make in invalid:
            with self.assertRaises(ValueError):
                make()


if __name__ == "__main__":
    unittest.main()
