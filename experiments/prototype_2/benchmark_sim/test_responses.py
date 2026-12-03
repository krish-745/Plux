"""Check the fixture interface before either comparison arm uses it."""

import unittest

from .build import BANK, RESPONSE_SEEDS, WORLDS
from .responses import Cohort, read_rows


class TestCohort(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cohort = Cohort()
        cls.practice = cls.cohort.practice_items()
        cls.bank = {q["id"]: q for q in read_rows(BANK / "questions.jsonl")}
        cls.student = cls.cohort.ids("evaluation")[0]

    def test_public_pool_and_private_probe(self):
        run = self.cohort.new_run(self.student, RESPONSE_SEEDS[0], WORLDS[0])
        public = run.public_profile()
        self.assertEqual(set(public), {"id", "course_self_ratings", "available_minutes_by_day"})
        self.assertEqual(len(self.practice), 720)
        self.assertTrue(all("answer" not in item for item in self.practice))
        self.assertEqual(len(self.cohort.heldout_ids()), 720)
        heldout = self.cohort.heldout_ids()[0]
        with self.assertRaises(ValueError):
            run.practice(heldout, 0)
        with self.assertRaises(ValueError):
            run.probe(self.practice[0]["id"], 0)

    def test_practice_is_reproducible_and_probes_do_not_teach(self):
        for seed in RESPONSE_SEEDS:
            for world in WORLDS:
                left = self.cohort.new_run(self.student, seed, world)
                right = self.cohort.new_run(self.student, seed, world)
                schedule = left.public_profile()["available_minutes_by_day"]
                days = [day for day, budget in enumerate(schedule) if budget][:8]
                question = self.practice[0]
                heldout = next(qid for qid in self.cohort.heldout_ids()
                               if self.bank[qid]["skill_id"] == question["skill_id"])
                for day in days:
                    expected = left.expected_fresh_accuracy(question["skill_id"], day)
                    self.assertEqual(left.probe(heldout, day), left.probe(heldout, day))
                    self.assertEqual(expected, left.expected_fresh_accuracy(question["skill_id"], day))
                    self.assertEqual(left.practice(question["id"], day), right.practice(question["id"], day))
                with self.assertRaises(ValueError):
                    left.practice(question["id"], days[0])

    def test_unrelated_question_does_not_consume_this_items_noise(self):
        a = self.practice[0]
        b = next(q for q in self.practice if q["skill_id"] != a["skill_id"])
        left = self.cohort.new_run(self.student, RESPONSE_SEEDS[0], WORLDS[0])
        right = self.cohort.new_run(self.student, RESPONSE_SEEDS[0], WORLDS[0])
        day = next(day for day, budget in enumerate(left.public_profile()["available_minutes_by_day"]) if budget)
        left.practice(b["id"], day)
        self.assertEqual(left.practice(a["id"], day), right.practice(a["id"], day))

    def test_responses_use_the_authored_key_for_each_format(self):
        for world in WORLDS:
            for seed in RESPONSE_SEEDS:
                run = self.cohort.new_run(self.student, seed, world)
                for item_id in self.cohort.heldout_ids():
                    item = self.bank[item_id]
                    response = run.probe(item_id, 120)
                    expected = item["answer"][0] if item["format"] == "mcq" else item["answer"]
                    self.assertEqual(response.correct, response.answer == expected)
                    self.assertGreater(response.minutes, 0)
