from pathlib import Path

from bank.common import check_item, check_spread, write_items
from bank.families.swe_numeric3.generate import FAMILY, generate


from bank.families.swe_numeric3.check import independently_solve


def test_all_items_and_independent_keys():
    items = generate(0)
    assert len(items) == 54 and len({t['skill'] for row in items for t in row['tests']}) == 16
    assert not check_spread(items)
    assert len({row['question_text'] for row in items}) == len(items)
    for i, row in enumerate(items):
        assert not check_item(row)
        answer = row['answer'] if row['format'] == 'numeric' else row['options']['ABCD'.index(row['answer'])]
        assert int(answer) == independently_solve(i, row['question_text'])


def test_deterministic_and_published():
    path = Path('bank/out') / f'{FAMILY}.jsonl'
    original = path.read_bytes()
    assert write_items(FAMILY, generate(0)).read_bytes() == original
    assert generate(7) == generate(7)
