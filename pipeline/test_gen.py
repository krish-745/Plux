import json, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from check_gen import check  # noqa: E402

BATCH = "Course: X\n\n=== note id=n_1 title='t'\nbody\n=== question id=q_1 format=long marks=5\nProve it\n=== question id=q_2 format=mcq marks=1\nPick\n"
MCQ = {"format": "mcq", "text": "Q?", "options": ["a", "b", "c", "d"], "answer": "B", "solution": "because"}


def lines(*rows):
    return "\n".join(json.dumps(r) for r in rows)


class CheckGen(unittest.TestCase):
    def test_valid_batch(self):
        out = lines({"from": "n_1", **MCQ}, {"qid": "q_1", "answer": "x", "solution": "s"},
                    {"qid": "q_2", "answer": "C", "solution": "s"})
        self.assertEqual(check(BATCH, out), [])

    def test_skip_and_unsolvable_are_allowed(self):
        out = lines({"from": "n_1", "skip": "title slide"}, {"qid": "q_1", "unsolvable": "figure missing"},
                    {"qid": "q_2", "answer": "C", "solution": "s"})
        self.assertEqual(check(BATCH, out), [])

    def test_missing_items_and_empty_solution(self):
        errs = check(BATCH, lines({"qid": "q_1", "answer": "x", "solution": ""}))
        self.assertTrue(any("must not be empty" in e for e in errs))
        self.assertTrue(any("missing line for n_1" in e for e in errs))
        self.assertTrue(any("missing line for q_2" in e for e in errs))

    def test_bad_keys(self):
        bad = [{**MCQ, "answer": "E"}, {**MCQ, "format": "msq", "answer": []}, {**MCQ, "options": ["a", "a", "b", "c"]},
               {"format": "numeric", "text": "Q", "answer": "about 3", "solution": "s"}, {**MCQ, "format": "short"}]
        for o in bad:
            errs = check(BATCH, lines({"from": "n_1", **o}))
            self.assertTrue(any("line 1" in e for e in errs), o)

    def test_converting_a_question_and_unknown_id_fail(self):
        errs = check(BATCH, lines({"qid": "q_1", "answer": "x", "solution": "s", "objective": MCQ}, {"qid": "q_9", "answer": "x"}))
        self.assertTrue(any("never converted" in e for e in errs))
        self.assertTrue(any("not in the batch" in e for e in errs))


if __name__ == "__main__":
    unittest.main()
