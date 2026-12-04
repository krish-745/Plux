import csv
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from experiments.knowledge_tracing_study.assist_actions import first_action, run


class ActionTest(unittest.TestCase):
    def test_first_student_action_and_unverified_outcome(self):
        log = (
            "---\n- - start\n  - 123\n- - resume\n  - 456\n- - answer\n"
            "  - 7\n  - false\n  - hint\n- - hint\n  - 8\n- - end\n"
        )
        self.assertEqual(first_action(log).kind, "answer")
        self.assertIsNone(first_action(log).outcome)
        self.assertEqual(first_action("---\n- - start\n- - hint\n- - answer\n  - 2\n  - true\n").kind, "hint")

    def test_unknown_and_bad_logs_do_not_imply_answers(self):
        for log, status in [
            (None, "missing"),
            ("---\n- - end\n", "no_action"),
            ("---\n- - scaffold\n- - answer\n", "other_action"),
            ("---\n- - url\n- - hint\n", "other_action"),
            ("[broken", "invalid"),
            ("[answer]", "invalid"),
            ('!!python/object/apply:os.system ["false"]', "invalid"),
            ("---\n- &a [answer]\n- *a", "invalid"),
        ]:
            with self.subTest(log=log):
                self.assertEqual(first_action(log).status, status)
                self.assertIsNone(first_action(log).kind)

    def test_prefix_and_duplicate_rows(self):
        fields = [
            "problem_log_id",
            "user_id",
            "problem_id",
            "skill_id",
            "correct",
            "original",
            "hint_count",
            "attempt_count",
            "actions",
        ]
        data = io.StringIO(newline="")
        writer = csv.DictWriter(data, fieldnames=fields)
        writer.writeheader()
        for log in ["---\n- - start\n- - hint\n", "---\n- - answer\n  - 1\n  - true\n", "---\n- - end\n"]:
            writer.writerow(
                dict(
                    problem_log_id="1",
                    user_id="u",
                    problem_id="p",
                    skill_id="s",
                    correct="1",
                    original="1",
                    hint_count="0",
                    attempt_count="1",
                    actions=log,
                )
            )
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "data.zip"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("data.csv", data.getvalue())
            report = run(path, limit=2)
        self.assertEqual(report["source_rows_read"], 2)
        self.assertEqual(report["first_action_counts"]["hint"], 1)
        self.assertEqual(report["first_action_counts"]["answer"], 1)
        self.assertEqual(report["answer_outcome_counts"], {"known": 0, "missing": 1})


if __name__ == "__main__":
    unittest.main()
