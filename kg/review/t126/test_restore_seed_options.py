import unittest

from kg.review.t126.restore_seed_options import eligible


class RestoreOptionsTests(unittest.TestCase):
    def setUp(self):
        self.q = {'kind': 'question', 'source': 'pyq', 'format': 'mcq', 'question_text': 'Question', 'stem_id': None}
        self.source = {'sha256': 'a' * 64, 'exam': 'exam', 'year': 2020, 'number': '1', 'marks': 1, 'paper_marks': 10}
        self.answer = {'answer': 'A', 'options': ['A', 'B']}
        self.current = {**self.q, **self.source, 'has_answer': 'q', 'answer': 'A', 'options': None}

    def test_exact_identity_allows_only_missing_options(self):
        self.assertTrue(eligible(self.q, self.source, self.answer, self.current))
        self.assertFalse(eligible(self.q, self.source, self.answer, {**self.current, 'options': ['X']}))

    def test_ambiguous_provenance_or_answer_is_refused(self):
        for changed in ({'sha256': 'b' * 64}, {'question_text': 'Changed'}, {'answer': 'B'},
                        {'stem_id': 'stem'}, {'source': 'derived'}, {'has_answer': None}, {'question_text': None}):
            with self.subTest(changed=changed):
                self.assertFalse(eligible(self.q, self.source, self.answer, {**self.current, **changed}))
        self.assertFalse(eligible(self.q, None, self.answer, self.current))
        self.assertFalse(eligible(self.q, {**self.source, 'sha256': None}, self.answer, self.current))


if __name__ == '__main__':
    unittest.main()
