import unittest
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

from experiments.knowledge_tracing_study.memory_models import Event
from experiments.knowledge_tracing_study.retention_matrix import Config, benchmark, compare_observed, run_arm
from experiments.knowledge_tracing_study.review_benchmark import Scheduler
from experiments.knowledge_tracing_study.worlds import World


class RetentionMatrixTest(unittest.TestCase):
    def test_budget_due_backlog_and_reproducibility(self):
        config = Config(skills=3, days=8, budget_per_day=2, delay=5, assessment_items=2)
        args = dict(
            seeds=(1, 2),
            families=("continuous",),
            memories=("power",),
            policies=("round_robin", "reset_ladder", "fsrs"),
            config=config,
        )
        report = benchmark(**args)
        self.assertEqual(report, benchmark(**args))
        self.assertEqual(len(report["paired_differences"]), 4)
        for run in report["runs"]:
            self.assertEqual(run["available_budget"], 16)
            self.assertEqual(run["spent"] + run["unused"], 16)
            self.assertEqual(len(run["assessment"]), 6)
            self.assertTrue(all(x["due"] <= x["day"] for x in run["trace"]))
            for day in run["daily"]:
                self.assertEqual(day["backlog"], day["due_before"] - day["spent"])
                self.assertLessEqual(day["spent"], 2)
            self.assertEqual(run["daily"][0]["backlog"], 1)
        idle = run_arm("reset_ladder", 1, config=Config(skills=1, days=2, budget_per_day=3))
        self.assertGreater(idle["unused"], 0)
        self.assertEqual(idle["daily"][1]["spent"], 0)

    def test_assessments_are_fresh_nonmutating_and_not_observed(self):
        config = Config(skills=2, days=4, budget_per_day=1, delay=3, assessment_items=2)
        seen = []
        original = World.probe

        def probe(world, action):
            seen.append(action)
            return original(world, action)

        with (
            patch.object(World, "probe", probe),
            patch.object(Scheduler, "observe", autospec=True, wraps=Scheduler.observe) as observe,
        ):
            run = run_arm("sm2", 2, config=config)
            self.assertEqual(observe.call_count, run["spent"])
        self.assertEqual(len(seen), 4)
        self.assertTrue(
            all(a.time == 6 and not a.practice and not a.feedback and a.item.id.startswith("assessment-") for a in seen)
        )

    def test_no_learning_control(self):
        config = Config(skills=4, days=10, budget_per_day=1)
        runs = [run_arm(p, 7, "no_learning", config=config) for p in ("round_robin", "sm2", "fsrs")]
        self.assertEqual(len({r["fresh_expected_accuracy"] for r in runs}), 1)
        self.assertEqual(len({r["fresh_accuracy"] for r in runs}), 1)

    def test_real_observations_require_verified_times_and_disjoint_learners(self):
        start = datetime(2025, 1, 1, tzinfo=UTC)

        def history(learner):
            return [Event(learner, "item", start + timedelta(days=d), y) for d, y in ((0, 1), (2, 0), (5, 1))]

        train, test = [history("a"), history("b")], [history("c")]
        with self.assertRaises(ValueError):
            compare_observed(train, test)
        result = compare_observed(train, test, verified_time_provenance=True)
        self.assertEqual(result["train_repeats"], 4)
        self.assertEqual({s["n"] for s in result["scores"].values()}, {2})
        with self.assertRaises(ValueError):
            compare_observed(train, [history("a")], verified_time_provenance=True)
        naive = [[Event("z", "item", datetime(2025, 1, 1), 1)]]
        with self.assertRaises(ValueError):
            compare_observed(train, naive, verified_time_provenance=True)

    def test_axis_and_configuration_validation(self):
        with self.assertRaises(ValueError):
            Config(days=0)
        with self.assertRaises(ValueError):
            benchmark(seeds=(1, 1))
        with self.assertRaises(ValueError):
            benchmark(policies=("unknown",))


if __name__ == "__main__":
    unittest.main()
