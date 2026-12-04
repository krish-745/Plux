import csv
import tempfile
import unittest
import zipfile
from pathlib import Path

from experiments.knowledge_tracing_study.real_first_replay import audit, replay, run
from experiments.knowledge_tracing_study.replay import split

FIELDS = [
    "order_id",
    "user_id",
    "problem_id",
    "skill_id",
    "original",
    "correct",
    "first_action",
    "hint_count",
    "attempt_count",
]


def row(i, **changes):
    data = dict(
        order_id=str(i),
        user_id="u",
        problem_id="p" + str(i),
        skill_id="s",
        original="1",
        correct="1",
        first_action="0",
        hint_count="0",
        attempt_count="1",
    )
    data.update(changes)
    return data


def write(path, rows, fields=FIELDS):
    with path.open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


class RealFirstReplayTest(unittest.TestCase):
    def test_actions_ambiguity_duplicates_and_repeats(self):
        rows = [
            row(1),
            row(2, first_action="1", correct="0"),
            row(3, first_action="2"),
            row(4, first_action=""),
            row(5, first_action="9"),
            row(6, correct="0"),
            row(7, correct="0.5"),
            row(8),
            row(8, skill_id="s2"),
            row(9, problem_id="p2"),
            row(10, original="0"),
            row(11, hint_count="3", attempt_count="4"),
        ]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "data.csv"
            write(p, rows)
            events, provenance = audit(p, "2009-10")
        counts = provenance["counts"]
        self.assertEqual([e[3] for e in events], [1, 11])
        for key in (
            "hint_first",
            "scaffold_first",
            "no_action",
            "unknown_action",
            "ambiguous_incorrect",
            "nonbinary_correctness",
            "duplicate_or_multiskill_events",
            "repeated_item",
        ):
            self.assertEqual(counts[key], 1, key)
        self.assertEqual(counts["source_rows"], 12)
        self.assertEqual(len(provenance["input_sha256"]), 64)

    def test_unknown_order_contaminates_learner(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "data.csv"
            write(p, [row(1), row("", problem_id="other")])
            events, provenance = audit(p, "2009-10")
        self.assertEqual(events, [])
        self.assertEqual(provenance["counts"]["learner_with_unknown_order"], 1)

    def test_2012_action_audit_does_not_guess_correctness(self):
        fields = ["problem_log_id", "user_id", "problem_id", "skill_id", "original", "correct", "actions"]
        rows = [
            dict(
                problem_log_id="1",
                user_id="u",
                problem_id="p",
                skill_id="s",
                original="1",
                correct="0",
                actions="---\n- - start\n- - answer\n  - 1\n  - false\n",
            )
        ]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "data.csv"
            write(p, rows, fields)
            report = run(p, "2012-13")
        self.assertEqual(report["provenance"]["counts"]["answer_outcome_unverified"], 1)
        self.assertEqual(report["replay"]["metrics"], {})

    def test_replay_split_and_past_only(self):
        train = next(str(i) for i in range(1000) if split(str(i)) == "train")
        test = next(str(i) for i in range(1000) if split(str(i)) == "test")
        events = [
            (train, "p", "s", 1, "1", 1),
            (train, "q", "s", 2, "2", 0),
            (test, "a", "s", 3, "3", 1),
            (test, "b", "s", 4, "4", 0),
        ]
        result = replay(events)
        self.assertEqual(result["training_smoothed_base_rate"], 0.5)
        self.assertEqual(result["metrics"]["training_base_rate"]["brier"], 0.25)
        self.assertAlmostEqual(result["metrics"]["skill_history"]["brier"], (0.25 + (2 / 3) ** 2) / 2)
        changed = replay(events[:3] + [(*events[3][:-1], 1)])
        self.assertEqual(changed["training_smoothed_base_rate"], 0.5)
        self.assertEqual(result["train_learners"], 1)
        self.assertEqual(result["test_learners"], 1)

    def test_single_class_is_not_compared_and_zip_selection(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "one.csv"
            write(p, [row(1)])
            z = Path(d) / "data.zip"
            with zipfile.ZipFile(z, "w") as archive:
                archive.write(p, "one.csv")
                archive.writestr("two.csv", p.read_text())
            with self.assertRaises(ValueError):
                run(z, "2009-10")
            report = run(z, "2009-10", "one.csv")
        self.assertEqual(report["provenance"]["csv_member"], "one.csv")
        self.assertEqual(report["replay"]["metrics"], {})


if __name__ == "__main__":
    unittest.main()
