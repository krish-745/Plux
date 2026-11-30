import json
import math
from fractions import Fraction
from pathlib import Path

from bank.common import check_item, check_spread
from bank.families.statistics.gen import TOPICS, generate, problem


def test_all_items_are_checked_and_spread():
    items = generate(0)
    assert len(items) == 90
    assert not check_spread(items)
    assert len({item['question_text'] for item in items}) == len(items)
    for index, item in enumerate(items):
        topic = TOPICS[index // 9]
        level = (index % 9) // 3
        variant = index % 3
        stem, value, _ = problem(topic, level, variant, 0)
        if item['format'] == 'mcq':
            assert item['question_text'] == stem.split(' Round to 3')[0].split(' Enter 1')[0]
            assert 'Round to 3' not in item['question_text'] and 'Enter 1' not in item['question_text']
        else:
            assert item['question_text'].startswith(stem)
        answer = item['answer'] if item['format'] == 'numeric' else item['options']['ABCD'.index(item['answer'])]
        assert math.isclose(float(Fraction(answer)), value, abs_tol=0.000501)
        assert not check_item(item)


def test_deterministic_and_published_output():
    items = generate(0)
    lines = lambda rows: ''.join(json.dumps(i, ensure_ascii=False, sort_keys=True) + '\n' for i in sorted(rows, key=lambda x: x['id'])).encode()
    assert lines(items) == lines(generate(0))
    assert lines(items) == (Path('bank/out') / 'statistics.jsonl').read_bytes()


def test_mean_is_independently_reproducible():
    stem, value, _ = problem('mean', 0, 0, 0)
    values = [int(s) for s in stem.split('[')[1].split(']')[0].split(', ')]
    assert value == sum(values) / len(values)


def test_mcq_key_distribution():
    from collections import Counter
    keys = Counter(item['answer'] for item in generate(0) if item['format'] == 'mcq')
    total = sum(keys.values())
    assert total
    assert all(0.15 <= keys[key] / total <= 0.35 for key in 'ABCD')

def test_multiple_seeds_have_unique_questions_and_numerical_options():
    for seed in range(20):
        items = generate(seed)
        assert not check_spread(items)
        assert len({item['question_text'] for item in items}) == len(items)
        for item in items:
            if item['format'] == 'mcq':
                assert len({float(option) for option in item['options']}) == 4

def test_difficulty_distribution():
    from collections import Counter
    from bank.common import band
    items = generate(0)
    counts = Counter(item['difficulty_raw'] for item in items)
    assert all(count <= len(items) * 0.4 for count in counts.values())
    assert all(len({raw for raw in counts if band(raw) == group}) >= 3
               for group in ('easy', 'medium', 'hard'))


def test_difficulty_tracks_sample_workload():
    from bank.families.statistics.gen import difficulty
    short = difficulty('variance', 0, 'Sample [1, 2, 3, 4]')
    longer = difficulty('variance', 1, 'Sample [1, 2, 3, 4, 5, 6, 7, 8, 9]')
    assert short['concepts'] == longer['concepts']
    assert short['calculation'] < longer['calculation']
