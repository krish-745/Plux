import json
from collections import Counter
from fractions import Fraction
from pathlib import Path

from bank.common import band, check_item, check_spread
from bank.families.numbers_cases.gen import definitions, generate
from bank.families.numbers_cases.verify import answers


def encoded(items):
    return ''.join(json.dumps(x, ensure_ascii=False, sort_keys=True) + '\n'
                   for x in sorted(items, key=lambda x: x['id'])).encode('utf-8')


def test_independent_calculation_and_items():
    items = generate(0)
    rows = [row for k in (1, 2) for row in definitions(k)]
    assert len(items) == len(rows) == 74
    reference = [x for k in (1, 2) for x in answers(k)]
    assert len(reference) == len(rows)
    for item, (_, _, cells, independent, _, _), second in zip(items, rows, reference):
        assert not check_item(item)
        assert Fraction(cells[-1][1]) == independent
        selected = item['options']['ABCD'.index(item['answer'])] if item['format'] == 'mcq' else item['answer']
        assert Fraction(selected) == independent == second
        for name, value in cells:
            assert f'{name} = {value}' in item['solution']


def test_spread_and_formats():
    items = generate(0)
    assert not check_spread(items)
    counts = Counter(x['difficulty_raw'] for x in items)
    for lo, hi in ((4, 7), (8, 11), (12, 16)):
        in_band = {raw: n for raw, n in counts.items() if lo <= raw <= hi}
        assert len(in_band) >= 3
    assert max(counts.values()) <= .4 * len(items)
    assert all(0.4 <= n / len(items) <= 0.6 for n in Counter(x['format'] for x in items).values())
    keys = Counter(x['answer'] for x in items if x['format'] == 'mcq')
    assert max(keys.values()) - min(keys.values()) <= 1


def test_seed_and_written_bytes():
    items = generate(0)
    assert encoded(items) == encoded(generate(0))
    assert encoded(items) == (Path(__file__).parents[2] / 'out' / 'numbers_cases.jsonl').read_bytes()
