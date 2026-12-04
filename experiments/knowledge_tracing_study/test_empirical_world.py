import json
import unittest
from decimal import Decimal
from pathlib import Path

from experiments.knowledge_tracing_study import empirical_world as ew
from experiments.knowledge_tracing_study import forget_se, replay


def learner_for(part):
    return next(str(i) for i in range(1000) if ew.split(str(i)) == part)


def event(learner, item, score, skill="s"):
    return forget_se.Event(99, learner, item, skill, 123, Decimal(score))


class EmpiricalWorldTest(unittest.TestCase):
    def test_split_matches_study_and_rejects_holdout(self):
        for i in range(1000):
            self.assertEqual(ew.split(str(i)), replay.split(str(i)))
        with self.assertRaises(ValueError):
            ew.EmpiricalWorld([event(learner_for("test"), "i", "1")])
        with self.assertRaises(ValueError):
            ew.EmpiricalWorld([event(learner_for("train"), "i", "1"), event(learner_for("development"), "i", "1")])

    def test_fit_conditional_exposure_and_reproducibility(self):
        student = learner_for("train")
        train = [event(student, "a", "0.3"), event(student, "a", "0.3"), event(student, "b", "1")]
        world = ew.EmpiricalWorld(train)
        self.assertEqual(world.exposure[("a", "s")], {2: 1})
        self.assertEqual(world.responses[("a", "s", 2)], {Decimal("0.3"): 2})
        generated = world.generate(20, 42)
        self.assertEqual(generated, world.generate(20, 42))
        self.assertTrue(
            all(
                e.learner.startswith("synthetic-") and e.source_row == 0 and e.source_order_token == 0
                for e in generated
            )
        )
        self.assertTrue(all(e.score == (Decimal("0.3") if e.item == "a" else 1) for e in generated))
        with self.assertRaises(ValueError):
            world.generate(0)

    def test_diagnostics_coverage_and_no_ids(self):
        ref = [event("private-learner", "private-item", "1")]
        other = [event("synthetic-0", "unseen-item", "0")]
        result = ew.diagnostics(ref, other)
        self.assertEqual(result["conditional_reference_events_covered"], 0)
        self.assertIsNone(result["conditional_score_mean_absolute_error"])
        self.assertNotIn("private", json.dumps(result))
        self.assertEqual(ew.diagnostics(ref, ref)["conditional_score_mean_absolute_error"], 0)

    def test_real_data_smoke_if_available(self):
        path = Path("/home/sarvesh/Downloads/forget_se.csv")
        if not path.exists():
            self.skipTest("supplied FORGET-SE file unavailable")
        report = ew.run(path, 17)
        self.assertGreater(report["counts"]["test"]["learners"], 0)
        self.assertGreater(report["test_vs_synthetic"]["conditional_reference_events_covered"], 0)
        self.assertIn("causal learning", " ".join(report["limitations"]))
        json.dumps(report, allow_nan=False)


if __name__ == "__main__":
    unittest.main()
