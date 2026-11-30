import json
import re
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
from pathlib import Path

from bank.common import band, check_item, check_spread
from bank.families.numbers_cases.gen import decimal, definitions, generate, rounding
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
    for index, (item, (_, _, cells, independent, _, _), second) in enumerate(zip(items, rows, reference)):
        assert not check_item(item)
        assert Fraction(cells[-1][1]) == independent
        selected = item['options']['ABCD'.index(item['answer'])] if item['format'] == 'mcq' else item['answer']
        places, rounding_description = rounding(index % 37)
        assert rounding_description in item['question_text']
        rounded = (Decimal(second.numerator) / Decimal(second.denominator)).quantize(
            Decimal('1').scaleb(-places), rounding=ROUND_HALF_UP)
        assert selected == format(rounded, f'.{places}f')
        assert independent == second
        assert 'fraction is acceptable' not in item['question_text']
        assert re.search(r'\d+/\d+', item['solution']) is None
        assert all(re.fullmatch(r'-?\d+' + (r'\.\d' if places else ''), v)
                   for v in item.get('options', [item['answer']]))
        if item['format'] == 'numeric':
            assert item['tolerance'] == 0.5 * 10 ** -places
            assert 'Round your answer' in item['question_text']
        else:
            assert 'Round your answer' not in item['question_text']
        for n, (name, value) in enumerate(cells):
            precision = places if n == len(cells)-1 else 4
            assert f'{name} = {decimal(value, precision)}' in item['solution']


def test_rounding_at_half_steps():
    assert decimal(Fraction(25, 4), 1) == '6.3'
    assert decimal(Fraction(-25, 4), 1) == '-6.3'
    assert decimal(Fraction(1, 20), 1) == '0.1'
    assert decimal(Fraction(-1, 100), 1) == '0.0'
    assert decimal(Fraction(5, 2), 0) == '3'


def test_spread_and_formats():
    items = generate(0)
    assert not check_spread(items)
    skills = {test['skill'] for item in items for test in item['tests']}
    assert {'fnd_metrics_activation', 'fnd_bottom_up_sizing'} <= skills
    assert len(skills) >= 13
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
