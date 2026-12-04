import unittest

from experiments.knowledge_tracing_study.review import SM2, Ladder, Leitner, half_life_due, half_life_recall


class ReviewTest(unittest.TestCase):
    def test_failure_shortens_schedule(self):
        for policy in (Ladder(), Leitner(), SM2()):
            policy.observe(True, 0)
            prior = policy.observe(True, 0)
            self.assertLess(policy.observe(False, 0), prior)

    def test_half_life_schedule_inverts_recall(self):
        due = half_life_due(10, 5, 0.8)
        self.assertAlmostEqual(half_life_recall(due - 10, 5), 0.8)
