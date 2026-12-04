import unittest

from experiments.knowledge_tracing_study import review_followup as followup


class FollowupTests(unittest.TestCase):
    def test_fit_uses_repeats_and_rejects_invalid_histories(self):
        fit = followup.fit_scale([[(0, True), (3, False), (6, True)]])
        self.assertEqual(fit["repeat_events"], 2)
        self.assertIn(fit["scale"], fit["candidates"])
        with self.assertRaises(ValueError):
            followup.fit_scale([[(0, True), (0, False)]])
        with self.assertRaises(ValueError):
            followup.fit_scale([[(0, True)]])

    def test_disjoint_seeds_required(self):
        with self.assertRaises(ValueError):
            followup.benchmark((1, 2), (2, 3))

    def test_matched_spend_and_due_only_accounting(self):
        for mode in ("matched_spend", "due_only"):
            for policy in followup.POLICIES:
                r = followup.run_arm(policy, 20, "continuous", "power", 2, mode, skills=4, days=12, budget=2)
                self.assertEqual(r["spent"] + r["unused"], r["available_budget"])
                self.assertEqual(r["spent"], sum(d["spent"] for d in r["daily"]))
                self.assertEqual(r["early"], sum(d["early"] for d in r["daily"]))
                if mode == "matched_spend":
                    self.assertEqual(r["spent"], r["available_budget"])
                else:
                    self.assertEqual(r["early"], 0)

    def test_reproducibility_and_uncertainty(self):
        a = followup.run_arm("d017", 10, "continuous", "power", 1, "due_only", skills=4, days=8, budget=1)
        self.assertEqual(
            a, followup.run_arm("d017", 10, "continuous", "power", 1, "due_only", skills=4, days=8, budget=1)
        )
        self.assertEqual(followup.interval([0, 0, 0])["ci95"], [0, 0])

    def test_d017_initial_due_and_successful_review_transition(self):
        # Find a seed where the first review passes; then it must be due 3 days later.
        for seed in range(100):
            r = followup.run_arm("d017", seed, "no_learning", "power", 1, "due_only", skills=1, days=3, budget=1)
            if r["remediation"] == 0:
                self.assertEqual([d["spent"] for d in r["daily"]], [1, 0, 0])
                break
        else:
            self.fail("no successful initial review found")


if __name__ == "__main__":
    unittest.main()
