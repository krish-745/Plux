import unittest
from dataclasses import replace

from experiments.knowledge_tracing_study import plan_proof_gates as plan
from experiments.knowledge_tracing_study.gates import Item, Response
from experiments.knowledge_tracing_study.selective import Threshold


class PlanProofGatesTest(unittest.TestCase):
    def setUp(self):
        self.items = [Item(f"q{i}", str(i % 2), "v1", 0, guess=0.25) for i in range(6)]
        common = {"version": "v1", "available_families": ["0", "1"]}
        grid = {"grid": [-1, 1], "weights": [1, 1], "cutoff": 0}
        fixed_bank = {"version": "v1", "bank": self.items, **grid}
        q = {item.id: (1, 1) for item in self.items}
        self.configs = {
            "fixed": {**common, "k": 2, "n": 3},
            "streak": {**common, "k": 2, "n": 3},
            "grid_3pl": {**common, **grid, "threshold": 0.8},
            "guess_elo": {**common, "initial": 0, "k": 1, "threshold": 1},
            "parallel_elo": {**common, "initial": 0, "k": 1, "threshold": 1},
            "conservative_elo": {**common, "initial": 0, "k": 1, "threshold": 1, "prior_precision": 1, "z": 1},
            "glicko": {**common, "rating": 0, "deviation": 1, "item_deviation": 0.5},
            "urnings": {**common, "urn_size": 32, "seed": 7},
            "prototype_mastery": {**common, "require_two_families": True},
            "prototype_laplace": {**common, "require_two_families": True},
            "sprt": {**common, "theta0": -1, "theta1": 1, "log_boundary": 2},
            "glr": {**common, "cutoff": 0, "null_grid": [-1, 0], "alternative_grid": [1], "log_boundary": 2},
            "curtailment": {
                **fixed_bank,
                "required_successes": 4,
                "tail_probability": 0.1,
                "pass_probability": 0.9,
                "reject_probability": 0.1,
            },
            "mixture_e": {**common, "cutoff": 0, "alternatives": [1], "weights": [1], "alpha": 0.05},
            "hoeffding": {**common, "cutoff": 0.6, "alpha": 0.05},
            "uncertain_difficulty": {
                **common,
                **grid,
                "difficulty_priors": {key: [(0, 1)] for key in q},
                "threshold": 0.8,
            },
            "static_two_state": {**common, "prior": 0.5, "guess": 0.25, "slip": 0.1, "threshold": 0.8},
            "dina": {
                **common,
                "q_matrix": q,
                "slip": dict.fromkeys(q, 0.1),
                "guess": dict.fromkeys(q, 0.25),
                "prior": [1] * 4,
                "threshold": 0.8,
            },
            "selective_grid": {**common, **grid, "fitted_threshold": Threshold(0.8, 1000, 0, 0, 0.05)},
            "decision_risk": {
                **fixed_bank,
                "false_pass_cost": 10,
                "false_reject_cost": 1,
                "question_cost": 0,
                "defer_cost": 1,
            },
        }

    def event(self, index, correct=True):
        return Response(str(index), self.items[index], correct, True, True, True, True, True)

    def test_mapping_and_all_available_constructors(self):
        self.assertEqual(set(plan.CANDIDATES), {f"M{i:02}" for i in range(18)})
        self.assertEqual({v for c in plan.CANDIDATES.values() for v in c.variants}, set(self.configs))
        for candidate_id, candidate in plan.CANDIDATES.items():
            self.assertTrue(candidate.limitation)
            for variant in candidate.variants:
                with self.subTest(variant=variant):
                    gate = plan.make_gate(candidate_id, variant, **self.configs[variant])
                    self.assertIn(plan.contract_decision(gate), ("PROVISIONAL", "INSUFFICIENT_BANK", "PROVEN"))
                    self.assertFalse(gate.update(replace(self.event(0), unassisted=False)))
                    self.assertFalse(gate.update(replace(self.event(0), item=replace(self.items[0], version="v2"))))
                    if gate.decision() == "PROVISIONAL":
                        self.assertTrue(gate.update(self.event(0)))
                        self.assertFalse(gate.update(self.event(0)))
                        self.assertNotEqual(plan.contract_decision(gate), "PROVEN")

    def test_variant_behavior_and_unavailable(self):
        for candidate_id in ("M00", "M02", "M06"):
            with self.assertRaises(ValueError):
                plan.make_gate(candidate_id, "fixed", **self.configs["fixed"])
        with self.assertRaises(ValueError):
            plan.make_gate("M04", "guess_elo", **self.configs["guess_elo"], guess_aware=False)
        window = plan.make_gate("M01", "fixed", **self.configs["fixed"])
        streak = plan.make_gate("M01", "streak", **self.configs["streak"])
        for i, outcome in enumerate((True, False, True)):
            for gate in (window, streak):
                gate.update(self.event(i, outcome))
        # The first and third passes share a family; the common bar still applies.
        self.assertTrue(window.passes())
        self.assertFalse(streak.passes())
        self.assertEqual(plan.contract_decision(window), "PROVISIONAL")

    def test_selective_abstention_and_common_bar(self):
        config = {**self.configs["selective_grid"], "fitted_threshold": Threshold(None, 0, 0, None, None)}
        gate = plan.make_gate("M16", "selective_grid", **config)
        for i in range(6):
            gate.update(self.event(i))
        self.assertEqual(plan.contract_decision(gate), "PROVISIONAL")
        with self.assertRaises(TypeError):
            plan.make_gate("M16", "selective_grid", **{**config, "fitted_threshold": 0.95})
        config["fitted_threshold"] = Threshold(0.5, 1000, 0, 0, 0.05)
        gate = plan.make_gate("M16", "selective_grid", **config)
        gate.update(self.event(0))
        self.assertEqual(plan.contract_decision(gate), "PROVISIONAL")
        gate.update(self.event(1))
        self.assertEqual(plan.contract_decision(gate), "PROVEN")
        gate.update(self.event(2, False))
        self.assertEqual(plan.contract_decision(gate), "PROVISIONAL")

    def test_bank_exhaustion_and_replay(self):
        config = {**self.configs["fixed"], "available_families": ["0"]}
        self.assertEqual(plan.contract_decision(plan.make_gate("M01", "fixed", **config)), "INSUFFICIENT_BANK")
        gate = plan.make_gate("M03", "grid_3pl", **self.configs["grid_3pl"])
        for i in range(3):
            gate.update(self.event(i, i != 1))
        replay = plan.make_gate("M03", "grid_3pl", **self.configs["grid_3pl"])
        for event in gate.events:
            replay.update(event)
        self.assertEqual(gate.snapshot(), replay.snapshot())


if __name__ == "__main__":
    unittest.main()
