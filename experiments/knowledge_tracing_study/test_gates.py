import itertools
import math
import unittest
from dataclasses import replace

from experiments.knowledge_tracing_study.gates import (
    SPRT,
    Elo,
    FixedRule,
    GridIRT,
    Item,
    MixtureEProcess,
    Response,
)


class GatesTest(unittest.TestCase):
    def setUp(self):
        self.items = [Item(str(i), str(i), "v1", 0, guess=0.25) for i in range(8)]

    def response(self, i, correct=True, **changes):
        return replace(Response(str(i), self.items[i], correct, True, True, True, True, True), **changes)

    def test_common_bar_and_evidence_filter(self):
        gate = FixedRule("v1", ["0", "1", "2"], 2, 2)
        self.assertEqual(gate.decision(), "PROVISIONAL")
        for field in ("fresh", "unassisted", "first_attempt", "deterministic", "valid"):
            self.assertFalse(gate.update(self.response(0, **{field: False})))
        self.assertFalse(gate.update(self.response(0, correct=0.7)))
        self.assertFalse(gate.update(self.response(0, item=replace(self.items[0], version="v2"))))
        self.assertTrue(gate.update(self.response(0)))
        self.assertFalse(gate.update(self.response(0)))
        self.assertFalse(gate.update(self.response(0, event_id="retry")))
        self.assertTrue(gate.update(self.response(1)))
        self.assertEqual(gate.decision(), "PROVEN")
        self.assertTrue(gate.update(self.response(2, False)))
        self.assertEqual(gate.decision(), "PROVISIONAL")
        self.assertEqual(FixedRule("v1", ["0"], 1, 1).decision(), "INSUFFICIENT_BANK")

    def test_same_family_does_not_satisfy_bar(self):
        gate = FixedRule("v1", ["0", "1"], 2, 2)
        gate.update(self.response(0))
        gate.update(self.response(1, item=replace(self.items[1], family="0")))
        self.assertEqual(gate.decision(), "PROVISIONAL")

    def test_fixed_window_and_streak_are_distinct(self):
        window = FixedRule("v1", ["0", "1", "2"], 2, 3)
        streak = FixedRule("v1", ["0", "1", "2"], 2, 3, streak=True)
        for i, correct in enumerate((True, False, True)):
            for gate in (window, streak):
                gate.update(self.response(i, correct))
        self.assertEqual(window.decision(), "PROVEN")
        self.assertEqual(streak.decision(), "PROVISIONAL")

    def test_grid_matches_bayes_and_guess_floor_weakens_success(self):
        def result(guess):
            gate = GridIRT("v1", ["0", "1"], [-1, 1], [1, 1], 0, 0.5)
            gate.update(self.response(0, item=replace(self.items[0], guess=guess)))
            return gate.statistic()

        p0 = replace(self.items[0], guess=0).probability(-1)
        p1 = replace(self.items[0], guess=0).probability(1)
        self.assertAlmostEqual(result(0), p1 / (p0 + p1))
        self.assertLess(result(0.5), result(0))
        gate = GridIRT("v1", ["0", "1"], [-1, 1], [1, 1], 0, 0.8)
        gate.update(self.response(0, False))
        self.assertLess(gate.statistic(), 0.5)

    def test_elo_and_sprt_have_different_mechanisms(self):
        plain = Elo("v1", ["0", "1"], 0, 1, 0.1)
        aware = Elo("v1", ["0", "1"], 0, 1, 0.1, True)
        test = SPRT("v1", ["0", "1"], -1, 1, 0.1)
        for gate in (plain, aware, test):
            gate.update(self.response(0))
        self.assertLess(aware.statistic(), plain.statistic())
        p = self.items[0].probability(-1)
        q = self.items[0].probability(1)
        self.assertAlmostEqual(test.statistic(), math.log(q / p))
        test.update(self.response(1, False))
        self.assertAlmostEqual(test.statistic(), math.log(q / p) + math.log((1 - q) / (1 - p)))

    def test_mixture_null_expectation_for_all_tiny_paths(self):
        # Under the exact cutoff model, E[e_t]=1 for every fixed horizon.
        p = self.items[0].probability(0)
        for n in range(1, 6):
            expectation = 0
            for path in itertools.product((False, True), repeat=n):
                gate = MixtureEProcess("v1", [str(i) for i in range(8)], 0, [0.5, 2], [1, 2], 0.05)
                for i, correct in enumerate(path):
                    gate.update(self.response(i, correct))
                expectation += math.exp(gate.statistic()) * p ** sum(path) * (1 - p) ** (n - sum(path))
            self.assertAlmostEqual(expectation, 1)

    def test_snapshot_replay_and_validation(self):
        gate = MixtureEProcess("v1", ["0", "1"], 0, [1], [1], 0.05)
        for i in range(2):
            gate.update(self.response(i))
        snapshot = gate.snapshot()
        replay = MixtureEProcess(snapshot["version"], snapshot["available_families"], 0, [1], [1], 0.05)
        for raw in snapshot["events"]:
            replay.update(Response(**{**raw, "item": Item(**raw["item"])}))
        self.assertEqual(replay.snapshot(), snapshot)
        with self.assertRaises(ValueError):
            Item("x", "f", "v1", 0, guess=1)
        with self.assertRaises(ValueError):
            MixtureEProcess("v1", ["0", "1"], 0, [-1], [1], 0.05)


if __name__ == "__main__":
    unittest.main()
