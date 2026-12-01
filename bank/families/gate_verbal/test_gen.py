import json
from collections import Counter
from pathlib import Path

from bank.common import band, check_item, check_spread
from bank.families.gate_verbal.gen import ITEMS, generate


def test_items():
    items = generate()
    assert len(items) == len(ITEMS) == 40
    assert len({x['question_text'] for x in items}) == len(items)
    assert not check_spread(items)
    for row, source in zip(items, ITEMS):
        assert not check_item(row)
        assert row['options']['ABCD'.index(row['answer'])] == source[1]
        assert row['source'] == dict(title='our own item', url='', licence='ours', quote=False, anchor=source[4], attribution='Funda')
        assert all(row['distractor_reasons'][i] for i in range(4) if i != 'ABCD'.index(row['answer']))
    assert all(10 <= count <= 16 for count in Counter(band(x['difficulty_raw']) for x in items).values())
    assert max(Counter(x['answer'] for x in items).values()) - min(Counter(x['answer'] for x in items).values()) <= 1
    for name in ('easy', 'medium', 'hard'):
        assert len({x['difficulty_raw'] for x in items if band(x['difficulty_raw']) == name}) >= 3


def test_deterministic_output():
    encode = lambda items: ''.join(json.dumps(x, ensure_ascii=False, sort_keys=True) + '\n' for x in sorted(items, key=lambda x: x['id'])).encode()
    assert encode(generate()) == encode(generate())
    assert encode(generate()) == Path('bank/out/gate_verbal.jsonl').read_bytes()


def test_round_two_keys():
    # Independently reviewed answers, in question order.
    expected = [
        'slippery', 'concise', 'inconclusive', 'cautious', 'qualified', 'unsubstantiated',
        'The extra room was full last Monday.',
        'The first new-room attendance exceeded the old room capacity.',
        'The amount in the first tank increased between the observations.',
        'Notebook sales rose, but the cause is not established.',
        'The observed changes differed between the two routes.',
        'Most survey respondents from this firm reported cycling.',
        'The new exhibit changed at the same time as the labels.',
        'This tag is numbered.', 'This form is not approved.',
        'Some cups on the shelf are not flexible.', 'Cube', 'The switch is off.',
        'P cannot be released under the rule.', 'Z',
    ]
    assert [row['options']['ABCD'.index(row['answer'])] for row in generate()[20:]] == expected
