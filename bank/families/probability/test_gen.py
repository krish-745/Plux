import json
from fractions import Fraction
from pathlib import Path

from bank.common import check_item, check_spread
from bank.families.probability.gen import TOPICS, generate, problem


def test_all_items_are_checked_and_spread():
    items = generate(0)
    assert len(items) == 150
    assert not check_spread(items)
    assert len({item['question_text'] for item in items}) == len(items)
    for index, item in enumerate(items):
        topic = TOPICS[index // 15]
        level = (index % 15) // 5
        variant = index % 5
        stem, formula, enumeration, _ = problem(topic, level, variant)
        assert formula == enumeration
        assert item['question_text'] == stem + (' Give an exact value.' if item['format'] == 'numeric' else '')
        answer = item['answer'] if item['format'] == 'numeric' else item['options']['ABCD'.index(item['answer'])]
        assert Fraction(answer) == formula
        assert not check_item(item)


def test_deterministic_and_published_output():
    items = generate(0)
    lines = lambda rows: ''.join(json.dumps(i, ensure_ascii=False, sort_keys=True) + '\n' for i in sorted(rows, key=lambda x: x['id'])).encode()
    assert lines(items) == lines(generate(0))
    assert lines(items) == (Path('bank/out') / 'probability.jsonl').read_bytes()


def test_known_answers():
    assert problem('dice', 0, 0)[1] == Fraction(3, 16)
    assert problem('coin', 0, 0)[1] == Fraction(1, 2)
    assert problem('geometric', 0, 0)[1] == Fraction(1, 4)


def test_mcq_key_distribution():
    from collections import Counter
    keys = Counter(item['answer'] for item in generate(0) if item['format'] == 'mcq')
    total = sum(keys.values())
    assert total
    assert all(0.15 <= keys[key] / total <= 0.35 for key in 'ABCD')

def test_hard_composite_answers():
    assert problem('bayes', 2, 0)[1:3] == (Fraction(3, 31), Fraction(3, 31))
    assert problem('inclusion', 2, 0)[1:3] == (Fraction(10), Fraction(10))
    assert problem('expectation', 2, 0)[1:3] == (Fraction(1), Fraction(1))


def test_difficulty_distribution():
    from collections import Counter
    from bank.common import band
    items = generate(0)
    counts = Counter(item['difficulty_raw'] for item in items)
    assert all(count <= len(items) * 0.4 for count in counts.values())
    assert all(len({raw for raw in counts if band(raw) == group}) >= 3
               for group in ('easy', 'medium', 'hard'))


def test_difficulty_tracks_workload():
    from bank.families.probability.gen import difficulty
    short = difficulty('geometric', 0, 0)
    longer = difficulty('geometric', 0, 4)
    assert short['concepts'] == longer['concepts']
    assert short['calculation'] < longer['calculation']
