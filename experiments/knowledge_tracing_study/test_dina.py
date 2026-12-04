import math
import unittest
from dataclasses import replace

from experiments.knowledge_tracing_study.dina import DINA
from experiments.knowledge_tracing_study.gates import Item, Response


class DINATest(unittest.TestCase):
    def gate(self, **overrides):
        args = dict(
            version="v1",
            available_families=["a", "b"],
            q_matrix={"x": [1, 0], "y": [0, 1], "z": [1, 1]},
            slip={"x": 0.1, "y": 0.1, "z": 0.1},
            guess={"x": 0.2, "y": 0.2, "z": 0.2},
            prior=[1, 1, 1, 1],
            threshold=0.5,
        )
        args.update(overrides)
        return DINA(**args)

    def response(self, item, family, correct=True, **changes):
        event = Response(item, Item(item, family, "v1", 0), correct, True, True, True, True, True)
        return replace(event, **changes)

    def test_posterior_and_conjunctive_item(self):
        gate = self.gate()
        self.assertTrue(gate.update(self.response("x", "a")))
        posterior = gate.posterior()
        self.assertAlmostEqual(posterior[(1, 1)], 0.9 / 2.2)
        self.assertAlmostEqual(posterior[(0, 1)], 0.2 / 2.2)
        self.assertTrue(gate.update(self.response("z", "b", False)))
        weights = [0.2 * 0.8, 0.2 * 0.8, 0.9 * 0.8, 0.9 * 0.1]
        for profile, weight in zip(gate.profiles, weights, strict=False):
            self.assertAlmostEqual(gate.posterior()[profile], weight / sum(weights))

    def test_common_contract_and_replay(self):
        gate = self.gate(threshold=0.1)
        self.assertEqual(gate.decision(), "PROVISIONAL")
        for field in ("fresh", "unassisted", "first_attempt", "deterministic", "valid"):
            self.assertFalse(gate.update(self.response("x", "a", **{field: False})))
        self.assertFalse(gate.update(self.response("unknown", "a")))
        self.assertFalse(gate.update(replace(self.response("x", "a"), item=Item("x", "a", "v2", 0))))
        self.assertTrue(gate.update(self.response("x", "a")))
        self.assertFalse(gate.update(self.response("x", "a")))
        self.assertTrue(gate.update(self.response("y", "b")))
        self.assertEqual(gate.decision(), "PROVEN")
        replay = self.gate(threshold=0.1)
        for raw in gate.snapshot()["events"]:
            self.assertTrue(replay.update(Response(**{**raw, "item": Item(**raw["item"])})))
        self.assertEqual(gate.snapshot(), replay.snapshot())
        self.assertTrue(gate.update(self.response("z", "a", False)))
        self.assertEqual(gate.decision(), "PROVISIONAL")
        self.assertEqual(self.gate(available_families=["a"]).decision(), "INSUFFICIENT_BANK")

    def test_configuration_is_copied_and_validated(self):
        q = {"x": [1, 0]}
        slip, guess = {"x": 0.1}, {"x": 0.2}
        gate = self.gate(q_matrix=q, slip=slip, guess=guess)
        q["x"][0] = 0
        slip["x"] = 0.8
        self.assertEqual(gate.parameters["x"], ((1, 0), 0.1, 0.2))
        invalid = [
            dict(prior=[1, 0, 1, 1]),
            dict(threshold=math.nan),
            dict(q_matrix={"x": [0, 0]}),
            dict(q_matrix={"x": [1, 0]}, slip={"x": 0.9}, guess={"x": 0.2}),
            dict(q_matrix={"x": [1, 0]}, slip={"x": 0.1}, guess={}),
        ]
        for args in invalid:
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.gate(**args)

    def test_many_observations_remain_finite(self):
        n = 1200
        q = {str(i): (1, 1) for i in range(n)}
        gate = self.gate(q_matrix=q, slip={k: 0.1 for k in q}, guess={k: 0.2 for k in q})
        for i in range(n):
            self.assertTrue(gate.update(self.response(str(i), "a", i % 2 == 0)))
        self.assertAlmostEqual(sum(gate.posterior().values()), 1)
        self.assertTrue(math.isfinite(gate.statistic()))
