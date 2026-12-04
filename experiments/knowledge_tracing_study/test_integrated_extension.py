import unittest

from experiments.knowledge_tracing_study import integrated_extension as extension
from experiments.knowledge_tracing_study.extended_factorial import run_arm


class IntegratedExtensionTest(unittest.TestCase):
    def test_all_proof_controls_run_with_common_pipeline(self):
        for proof in extension.PROOF:
            arm = extension.Arm("fixed", "elo", "neutral", proof, "round_robin")
            result = run_arm(arm, 19, slots=6, gate_factory=extension.factory(19, "continuous", "power"))
            self.assertEqual(len(result["trace"]), 6)
            self.assertEqual(result["arm"]["proof"], proof)
            self.assertTrue(0 <= result["fresh_accuracy"] <= 1)

    def test_cartesian_arms_unique(self):
        values = extension.arms()
        self.assertEqual(len(set(values)), len(values))
        self.assertEqual({a.proof for a in values}, set(extension.PROOF))
