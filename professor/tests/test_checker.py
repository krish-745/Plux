"""Answer checking: code for objective questions; the model only for written answers to note-based questions."""
import pytest

from professor.checker import check, checkable

MCQ = {'id': 'q1', 'format': 'mcq', 'source': 'derived', 'answer': 'B',
       'options': ['Last in, first out', 'First in, first out', 'Random order', 'By weight']}
PYQ_MCQ = {'id': 'q2', 'format': 'mcq', 'source': 'pyq', 'answer': 'C) 11011001', 'options': None}


@pytest.mark.parametrize('answer,ok', [
    ('B', True), ('b', True), ('(b)', True), ('B.', True), ('option b', True), ('answer is (B)', True),
    ('First in, first out', True), ('first in, first out.', True),
    ('A', False), ('it is a stack', False), ('', False), ('a, b', False),
])
def test_mcq(answer, ok):
    assert check(MCQ, answer)['correct'] is ok


def test_pyq_mcq_key_with_text_after_the_letter():
    assert check(PYQ_MCQ, 'c')['correct'] and not check(PYQ_MCQ, 'd')['correct']


@pytest.mark.parametrize('answer,ok', [('A, C', True), ('c and a', True), ('{A,C}', True), ('A', False),
                                       ('A, C, D', False)])
def test_msq_needs_exactly_the_right_set(answer, ok):
    assert check({'format': 'msq', 'answer': '{A,C}', 'options': ['w', 'x', 'y', 'z']}, answer)['correct'] is ok


@pytest.mark.parametrize('answer,ok', [('3.2', True), ('about 3.21', True), ('3.3', False), ('three', False),
                                       ('1,200', False)])
def test_numeric_within_one_percent(answer, ok):
    assert check({'format': 'numeric', 'answer': '3.2'}, answer)['correct'] is ok


def test_checkable_only_with_a_clean_key():
    assert checkable(MCQ) and checkable(PYQ_MCQ)
    assert checkable({'format': 'numeric', 'answer': '-0.5'})
    assert not checkable({'format': 'numeric', 'answer': 'Machine B is faster by 1.002'})
    assert not checkable({'format': 'short', 'source': 'pyq', 'answer': 'a long key'})
    assert checkable({'format': 'short', 'source': 'derived', 'answer': 'a key'})


def test_written_past_paper_answers_never_reach_the_model():
    class Door:
        def complete_json(self, **_):
            raise AssertionError('a past-paper question was sent to the model')

    r = check({'format': 'long', 'source': 'pyq', 'answer': 'key', 'text': 'exam text'}, 'my answer', Door())
    assert r['correct'] is None and 'never leave the server' in r['reason']
