import unittest
from unittest.mock import patch

from experiments.knowledge_tracing_study.review_benchmark import POLICIES, Config, Scheduler, benchmark, run_arm
from experiments.knowledge_tracing_study.worlds import World


class ReviewBenchmarkTest(unittest.TestCase):
    def setUp(self):
        self.config = Config(skills=3, days=8, slots_per_day=2, delay=5, assessment_items=2)

    def test_matched_slots_fresh_assessments_and_reproducibility(self):
        report = benchmark(seeds=(7,), families=("continuous",), memories=("power",), config=self.config)
        self.assertEqual(
            report, benchmark(seeds=(7,), families=("continuous",), memories=("power",), config=self.config)
        )
        runs = report["runs"]
        expected_slots = [(d, s) for d in range(8) for s in range(2)]
        for run in runs:
            self.assertEqual(run["review_time_units"], 16)
            self.assertEqual([(x["day"], x["slot"]) for x in run["trace"]], expected_slots)
            self.assertEqual(len(run["assessment"]), 6)
            self.assertTrue(all(x["item"].startswith("assessment-") for x in run["assessment"]))
        self.assertTrue(
            all([x["item"] for x in run["assessment"]] == [x["item"] for x in runs[0]["assessment"]] for run in runs)
        )
        self.assertEqual(len(report["paired_differences"]), len(POLICIES) - 1)

    def test_probes_are_delayed_non_practice_and_never_observed_by_scheduler(self):
        original = World.probe
        seen = []

        def probe(world, action):
            seen.append(action)
            return original(world, action)

        with (
            patch.object(World, "probe", probe),
            patch.object(Scheduler, "observe", autospec=True, wraps=Scheduler.observe) as observe,
        ):
            run_arm("ladder", 4, config=self.config)
            self.assertEqual(observe.call_count, 16)
        self.assertEqual(len(seen), 6)
        self.assertTrue(all(a.time == 12 and not a.practice and not a.feedback for a in seen))

    def test_feedback_changes_scheduler_and_world_controls(self):
        a, b = Scheduler("sm2", ("a",)), Scheduler("sm2", ("a",))
        a.observe("a", True, 0)
        a.observe("a", True, 1)
        b.observe("a", False, 0)
        b.observe("a", False, 1)
        self.assertGreater(a.due["a"], b.due["a"])
        runs = [run_arm(p, 3, "no_learning", config=self.config) for p in POLICIES]
        self.assertEqual(len({r["fresh_expected_accuracy"] for r in runs}), 1)
        self.assertEqual(len({r["fresh_accuracy"] for r in runs}), 1)

    def test_validation(self):
        with self.assertRaises(ValueError):
            Config(skills=2, slots_per_day=3)
        with self.assertRaises(ValueError):
            benchmark(seeds=(1, 1), config=self.config)
        with self.assertRaises(ValueError):
            Scheduler("bad", ("a",))


if __name__ == "__main__":
    unittest.main()
