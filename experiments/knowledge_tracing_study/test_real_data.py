import csv
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from experiments.knowledge_tracing_study.real_data import (
    course_members,
    iter_assistments,
    iter_course_archive,
    sha256,
)


def archive(path, files):
    with zipfile.ZipFile(path, "w") as z:
        for name, content in files.items():
            z.writestr(name, content)


def table(rows):
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


class RealDataTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "data.zip"

    def test_assistments_duplicate_rows_and_unknown_assistance(self):
        base = dict(
            problem_log_id="10",
            user_id="u",
            problem_id="p",
            skill_id="s",
            correct="1",
            original="1",
            hint_count="0",
            attempt_count="1",
            start_time="unverified time",
            ms_first_response="1000",
        )
        rows = [
            base,
            dict(base, skill_id="t", original="0"),
            dict(base, problem_log_id="11", hint_count=""),
            dict(base, problem_log_id="12", attempt_count="2"),
            dict(base, problem_log_id="13", correct="0.5"),
        ]
        archive(self.path, {"observations.csv": table(rows)})
        events = list(iter_assistments(self.path))
        self.assertEqual([e.eligible_practice for e in events], [True, False, False, False, False])
        self.assertEqual(events[0].event_id, events[1].event_id)
        self.assertNotEqual(events[0].skills, events[1].skills)
        self.assertEqual(events[0].timestamp, "unverified time")
        self.assertIsNone(events[-1].outcome)
        self.assertTrue(all(not e.eligible_proof and not e.eligible_review for e in events))
        self.assertEqual(dict(events[0].raw_fields)["hint_count"], "0")
        self.assertEqual(events[0].source_row, 2)

    def test_course_score_and_ambiguity_preserved(self):
        base = dict(
            StudentId="1",
            Skill="x",
            Item="a",
            ArchievedPoints="1",
            TotalPoints="2",
            Attempt="1",
            Quiz="q",
            ItemType="MC",
        )
        name = "scripts/python/Lernstandquiz1Transform2023.csv"
        archive(
            self.path,
            {
                name: table([base, dict(base, ArchievedPoints="2"), dict(base, TotalPoints="0")]),
                "scripts/python/dataPFA.csv": "derived\n",
            },
        )
        self.assertEqual(course_members(self.path), (name,))
        events = list(iter_course_archive(self.path))
        self.assertEqual(str(events[0].score), "0.5")
        self.assertIsNone(events[0].outcome)
        self.assertEqual(events[1].outcome, 1)
        self.assertIsNone(events[2].score)
        self.assertTrue(all(not e.eligible_practice and not e.eligible_proof and not e.eligible_review for e in events))
        self.assertIn(name, events[0].learner)
        self.assertEqual(len(sha256(self.path)), 64)
        with self.assertRaises(ValueError):
            list(iter_course_archive(self.path, ["scripts/python/dataPFA.csv"]))

    def test_stream_and_missing_fields_fail_closed(self):
        archive(self.path, {"observations.csv": "problem_log_id,user_id\n1,u\n"})
        stream = iter_assistments(self.path)
        with self.assertRaises(ValueError):
            next(stream)

    def test_duplicate_id_original_flag_cannot_double_count(self):
        row = dict(
            problem_log_id="a",
            user_id="u",
            problem_id="i",
            skill_id="s",
            correct="0",
            original="1",
            hint_count="0",
            attempt_count="1",
        )
        archive(self.path, {"x.csv": table([row, row])})
        self.assertEqual([e.eligible_practice for e in iter_assistments(self.path)], [True, False])


if __name__ == "__main__":
    unittest.main()
