import json
import unittest
from decimal import Decimal

from experiments.knowledge_tracing_study import empirical_world, forget_se
from experiments.knowledge_tracing_study import structured_empirical as se


def learners(split, count):
    return [str(i) for i in range(10000) if empirical_world.split(str(i)) == split][:count]


def event(learner, item, score):
    return forget_se.Event(91, learner, item, "skill", 33, Decimal(score))


class StructuredEmpiricalTest(unittest.TestCase):
    def test_training_only_and_determinism(self):
        ids = learners("train", 4)
        rows = [event(ids[0], "a", "0"), event(ids[1], "b", "1"), event(ids[2], "a", "0.5"), event(ids[3], "a", "0.5")]
        model = se.StructuredEmpirical(rows)
        self.assertEqual(set(model.strata), {0, 1, 2})
        generated = model.generate(50, 7)
        self.assertEqual(generated, model.generate(50, 7))
        self.assertNotEqual(generated, model.generate(50, 8))
        self.assertTrue(
            all(e.learner.startswith("synthetic-") and e.source_row == e.source_order_token == 0 for e in generated)
        )
        with self.assertRaises(ValueError):
            se.StructuredEmpirical(rows + [event(learners("development", 1)[0], "a", "1")])
        with self.assertRaises(ValueError):
            model.generate(0)

    def test_dependent_exposures_and_score_strata(self):
        ids = learners("train", 200)
        rows = []
        for i, learner in enumerate(ids):
            # Same score band and length, but two incompatible pair groups.
            for item in ("a", "b") if i < 100 else ("c", "d"):
                rows.append(event(learner, item, "0.5"))
        model = se.StructuredEmpirical(rows)
        bags = empirical_world._groups(model.generate(2000, 17))
        same = sum({e.item for e in bag} in ({"a", "b"}, {"c", "d"}) for bag in bags.values())
        self.assertGreater(same / len(bags), 0.9)
        self.assertTrue(all(e.score == Decimal("0.5") for bag in bags.values() for e in bag))

    def test_report_all_splits_aggregate_only_and_no_leakage(self):
        rows = []
        for part in ("train", "development", "test"):
            for learner in learners(part, 8):
                rows.extend([event(learner, "private-item", "1"), event(learner, "other-item", "0")])
        report = se.evaluate(rows, 11)
        self.assertEqual(report, se.evaluate(rows, 11))
        self.assertEqual(set(report["comparisons"]), {"train", "development", "test"})
        self.assertNotIn("private-item", json.dumps(report, allow_nan=False))
        self.assertEqual(se.diagnostics(rows, rows)["pair_cooccurrence_prevalence_mae"], 0)
        self.assertIn("causal", " ".join(report["limitations"]))
        changed = [event(e.learner, e.item, "0") if empirical_world.split(e.learner) == "test" else e for e in rows]
        self.assertEqual(report["comparisons"]["train"], se.evaluate(changed, 11)["comparisons"]["train"])
        with self.assertRaises(ValueError):
            se.evaluate([e for e in rows if empirical_world.split(e.learner) != "test"])


if __name__ == "__main__":
    unittest.main()
