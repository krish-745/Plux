import json
from collections import Counter
from fractions import Fraction
from pathlib import Path

from bank.common import band, check_item, check_spread
from bank.families.founder_mcq.gen import ITEMS, generate


def encoded(items):
    return ''.join(json.dumps(item, ensure_ascii=False, sort_keys=True) + '\n'
                   for item in sorted(items, key=lambda x: x['id'])).encode('utf-8')


def test_items_sources_and_independent_rice():
    items = generate(0)
    assert len(items) == len(ITEMS) == 48
    assert len({item['question_text'] for item in items}) == len(items)
    for item, original in zip(items, ITEMS):
        assert not check_item(item)
        assert item['format'] == 'mcq'
        source = item['source']
        assert all(source.get(field) for field in ('title', 'url', 'licence', 'anchor', 'attribution'))
        assert source['url'].startswith('https://') and source['quote'] is False
        selected = item['options']['ABCD'.index(item['answer'])]
        if original['rice']:
            # Exact cross-multiplication through Fraction, independent of the generator's winner check.
            scores = {name: Fraction(reach * impact * confidence, effort)
                      for name, reach, impact, confidence, effort in original['rice']}
            assert list(scores.values()).count(max(scores.values())) == 1
            assert selected == max(scores, key=scores.get)
            assert item['checked_by'] == 'anchor+code'
        else:
            assert selected == original['choices'][0][0]
            assert item['checked_by'] == 'anchor'


def test_difficulty_skills_and_key_distribution():
    items = generate(0)
    assert not check_spread(items)
    assert Counter(band(item['difficulty_raw']) for item in items) == {'easy': 16, 'medium': 16, 'hard': 16}
    raw = Counter(item['difficulty_raw'] for item in items)
    assert max(raw.values()) <= .4 * len(items)
    assert all(len({score for score in raw if lo <= score <= hi}) >= 3
               for lo, hi in ((4, 7), (8, 11), (12, 16)))
    assert Counter(item['answer'] for item in items) == dict.fromkeys('ABCD', 12)


def test_seed_and_committed_output():
    items = generate(0)
    assert encoded(items) == encoded(generate(0))
    assert encoded(items) == (Path(__file__).parents[2] / 'out/founder_mcq.jsonl').read_bytes()
