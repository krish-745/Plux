import csv
import json
import tempfile
import unittest
from pathlib import Path

from experiments.knowledge_tracing_study import exam_proxy, replay


def learner_for(split, start=0):
    return next(str(i) for i in range(start, start + 10000) if replay.split(str(i)) == split)


class ExamProxyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.quiz = Path(self.tmp.name) / "quiz.csv"
        self.exam = Path(self.tmp.name) / "exam.csv"
        self.train = learner_for("train", 1000)
        self.test = learner_for("test", 2000)
        self.duplicate = learner_for("test", 3000)

    def write(self, rows, exams):
        with self.quiz.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["user_id", "qid", "sequence_id", "log_id", "correct"])
            w.writerows(rows)
        with self.exam.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["user_id", *(f"KC{i}" for i in range(1, 11)), "OverallScorePercentage"])
            w.writerows(exams)

    def exam_row(self, learner, result):
        return [learner] + [str(result)] * 10 + ["0.7"]

    def test_duplicate_exclusion_frozen_baseline_and_privacy(self):
        self.write(
            [[self.test, "a", "1", 1, 1], [self.test, "b", "1", 2, 0], [self.duplicate, "a", "1", 1, 1]],
            [
                self.exam_row(self.train, 1),
                self.exam_row(self.test, 1),
                self.exam_row(self.duplicate, 0),
                self.exam_row(self.duplicate, 0),
            ],
        )
        report = exam_proxy.run(self.quiz, self.exam)
        self.assertEqual(report["denominators"]["duplicate_exam_rows_excluded"], 2)
        self.assertEqual(report["denominators"]["test_matched_learner_kc_pairs"], 1)
        self.assertAlmostEqual(report["metrics"]["quiz_rate_brier"], 0.25)
        self.assertAlmostEqual(report["metrics"]["training_kc_rate_brier"], 1 / 9)
        serialized = json.dumps(report)
        self.assertNotIn(self.test, serialized)
        self.assertNotIn(self.duplicate, serialized)
        # Changing a test outcome changes the score, never the frozen train baseline.
        self.write([[self.test, "a", "1", 1, 1]], [self.exam_row(self.train, 1), self.exam_row(self.test, 0)])
        report = exam_proxy.run(self.quiz, self.exam)
        self.assertAlmostEqual(report["metrics"]["training_kc_rate_brier"], 4 / 9)

    def test_filters_and_empty_match(self):
        self.write(
            [
                [self.test, "a", "01", 1, 1],
                [self.test, "b", "1", 2, ".5"],
                [self.test, "c", "1", 3, 1],
                [self.test, "d", "1", 3, 0],
            ],
            [self.exam_row(self.test, 1)],
        )
        result = exam_proxy.run(self.quiz, self.exam)
        self.assertEqual(result["denominators"]["unmapped_quiz_rows"], 1)
        self.assertEqual(result["denominators"]["quiz_rows_excluded_by_replay"]["tied_order"], 2)
        self.assertEqual(result["denominators"]["quiz_rows_excluded_by_replay"]["partial_score"], 1)
        self.assertEqual(result["denominators"]["test_matched_learner_kc_pairs"], 0)
        self.assertIsNone(result["metrics"]["quiz_rate_brier"])

    def test_bad_schema_and_invalid_exam_values(self):
        self.write([], [self.exam_row(self.test, "bad")])
        report = exam_proxy.run(self.quiz, self.exam)
        self.assertEqual(report["denominators"]["unique_invalid_exam_rows_excluded"], 1)
        self.exam.write_text("user_id,KC1\nx,1\n")
        with self.assertRaisesRegex(ValueError, "schema"):
            exam_proxy.run(self.quiz, self.exam)


if __name__ == "__main__":
    unittest.main()
