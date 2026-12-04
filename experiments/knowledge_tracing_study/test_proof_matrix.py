import unittest
from dataclasses import replace

from experiments.knowledge_tracing_study import proof_matrix as matrix
from experiments.knowledge_tracing_study import worlds


class ProofMatrixTest(unittest.TestCase):
    def test_paired_multiseed_world_counts_and_metrics(self):
        result = matrix.run((3, 7), learners=5, steps=6)
        self.assertEqual(result, matrix.run((3, 7), learners=5, steps=6))
        self.assertEqual(set(result["by_world"]), set(matrix.WORLD_FAMILIES))
        self.assertIn("dina", result["by_world"]["continuous"])
        self.assertEqual(len(result["by_world"]["continuous"]), 17)
        for family, rows in result["by_world"].items():
            for name, row in rows.items():
                parts = [result["by_seed_and_world"][str(seed)][family][name] for seed in (3, 7)]
                for key in ("learners", "mastered", "nonmastered", "proofs", "true_proofs", "false_proofs"):
                    self.assertEqual(row[key], sum(part[key] for part in parts))
                self.assertEqual(row["learners"], 10)
                self.assertEqual(row["mastered"] + row["nonmastered"], 10)
                self.assertEqual(row["proofs"], row["true_proofs"] + row["false_proofs"])
                self.assertLessEqual(row["true_proofs"], row["mastered"])
                self.assertLessEqual(row["false_proofs"], row["nonmastered"])
                self.assertEqual(row["precision"], row["true_proofs"] / row["proofs"] if row["proofs"] else None)
                if not row["mastered"]:
                    self.assertIsNone(row["coverage"])
                    self.assertIsNone(row["coverage_wilson_95"])

    def test_protocol_rejects_unsafe_observations_and_all_gates_accept_fresh(self):
        world = worlds.World("continuous", 1, "a", {"a": 0.5, "b": 0.5})
        observation, _ = world.step(
            worlds.Action(worlds.Item("q0", "a", "a"), 0, "check-0", feedback=False, practice=False)
        )
        event = matrix.proof_event(observation, "q0", "a", 0)
        for gate in matrix.make_gates(6).values():
            self.assertTrue(gate.update(event))
            self.assertFalse(gate.update(event))
            self.assertFalse(gate.update(replace(event, event_id="another", unassisted=False)))
        for bad in (
            replace(observation, help_requested=True),
            replace(observation, assisted_correct=True),
            replace(observation, item="other"),
            replace(observation, first_correct=None),
        ):
            with self.assertRaises(ValueError):
                matrix.proof_event(bad, "q0", "a", 0)

    def test_validation_and_zero_denominators(self):
        for seeds, learners, steps in (((), 1, 2), ((1, 1), 1, 2), ((1,), 0, 2), ((1,), 1, 1)):
            with self.assertRaises(ValueError):
                matrix.run(seeds, learners, steps)
        row = matrix._metrics(matrix._row())
        for key in ("precision", "coverage", "false_positive_rate", "mean_checks_to_proof"):
            self.assertIsNone(row[key])


if __name__ == "__main__":
    unittest.main()
