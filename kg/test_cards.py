import json
import re
from pathlib import Path


def test_journey_cards():
    cards = json.loads((Path(__file__).parent / 'cards.json').read_text(encoding='utf-8'))
    assert len(cards) == len({card['id'] for card in cards}) == 53
    for card in cards:
        assert card['name'] and card['journeys'] and card['definition']
        assert set(card['levels']) == {'beginner', 'intermediate', 'advanced'}
        assert all(card['levels'].values()) and card['anchors']
        for anchor in card['anchors']:
            assert anchor['standard'] and anchor['label'] and anchor['match'] in {'exact', 'close', 'loose'}
            if anchor['standard'] == 'ESCO':
                assert re.fullmatch(r'http://data\.europa\.eu/esco/skill/[0-9a-f-]{36}', anchor['uri'])
            else:
                assert anchor['code']
        assert card['anchored'] == any(a['match'] in {'exact', 'close'} for a in card['anchors'])
    anchored = sum(card['anchored'] for card in cards)
    print(f'Anchored: {anchored}/{len(cards)} ({anchored / len(cards):.0%})')
