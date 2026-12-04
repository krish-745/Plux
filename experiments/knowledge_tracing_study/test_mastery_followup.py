import unittest
from dataclasses import replace

from experiments.knowledge_tracing_study import mastery_followup as followup
from experiments.knowledge_tracing_study.gates import Item, Response


class MasteryFollowupTest(unittest.TestCase):
    def test_mapping_and_common_evidence_filter(self):
        models = followup.make_candidates(8)
        self.assertEqual(list(models), list(followup.METHODS))
        self.assertEqual(len(set(followup.MAPPING.values())), 18)
        event = Response("e0", Item("q0", "a", "v1", 0, guess=0.25), True, True, True, True, True, True)
        for name, gate in models.items():
            with self.subTest(name=name):
                self.assertFalse(gate.update(replace(event, unassisted=False)))
                # Some decision rules stop before receiving evidence.
                if gate.decision() == "PROVISIONAL":
                    self.assertTrue(gate.update(event))
                    self.assertFalse(gate.update(event))

    def test_paired_counts_and_reproducibility(self):
        result = followup.run((3, 7), learners=4, steps=6)
        self.assertEqual(result, followup.run((3, 7), learners=4, steps=6))
        for world, rows in result["by_world"].items():
            self.assertEqual(set(rows), set(followup.MAPPING))
            for name, row in rows.items():
                self.assertEqual(row["learners"], 8)
                self.assertEqual(row["mastered"] + row["nonmastered"], 8)
                self.assertEqual(row["proofs"], row["true_proofs"] + row["false_proofs"])
                self.assertEqual(
                    row["false_proofs"],
                    sum(result["by_seed_and_world"][str(s)][world][name]["false_proofs"] for s in (3, 7)),
                )
                if not row["proofs"]:
                    self.assertIsNone(row["false_proof_fraction"])
                if not row["mastered"]:
                    self.assertIsNone(row["coverage"])

    def test_bad_dimensions(self):
        for args in (((), 1, 4), ((1, 1), 1, 4), ((1,), 0, 4), ((1,), 1, 3)):
            with self.assertRaises(ValueError):
                followup.run(*args)


if __name__ == "__main__":
    unittest.main()
