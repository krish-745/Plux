import json
import re
import subprocess
import sys
from pathlib import Path

import yaml
from engine import Game, scenarios

HERE = Path(__file__).parent
ROOT = HERE.parents[2]


def test_scenarios_reproducible():
    before = (HERE / 'scenarios.json').read_bytes()
    subprocess.run([sys.executable, str(HERE / 'generate.py')], check=True)
    assert (HERE / 'scenarios.json').read_bytes() == before
    assert json.loads(before) == scenarios()


def test_accounting_quotes_and_limits():
    for scenario in scenarios():
        game = Game(scenario)
        cash = inventory = 0
        for turn in range(scenario['turns']):
            bid, ask = 98 + turn % 3, 102 + turn % 3
            trades = game.quote(bid, ask, 3)
            for trade in trades:
                if trade['side'] == 'buy':
                    assert trade['price'] == ask
                    inventory -= trade['size']
                    cash += trade['size'] * ask
                else:
                    assert trade['price'] == bid
                    inventory += trade['size']
                    cash -= trade['size'] * bid
            assert (game.cash, game.inventory) == (cash, inventory)
            assert abs(inventory) <= scenario['limit']
            assert game.cash + game.inventory * 100 == cash + inventory * 100
        assert game.scores()['pnl'] == cash + inventory * game.history[-1]['fair']


def test_skew_reduces_total_inventory_risk():
    scores = [s['reference_scores'] for s in scenarios()]
    assert sum(s['skew']['mean_abs_inventory'] for s in scores) < sum(s['naive']['mean_abs_inventory'] for s in scores)


def test_notes():
    skills = {s['id'] for s in json.loads((ROOT / 'seed_data/kg/cs/kg_skills.json').read_text(encoding='utf-8'))}
    notes = list((ROOT / 'bank/notes/market_making').glob('*.md'))
    assert len(notes) == 5
    for note in notes:
        _, front, body = note.read_text(encoding='utf-8').split('---', 2)
        meta = yaml.safe_load(front)
        assert meta['id'] and meta['title'] and meta['graph'] == 'cs'
        assert all(c['skill'] in skills for c in meta['covers'])
        assert sum(c['w'] for c in meta['covers']) == 1
        assert meta['sources'][0] == {'title': 'our M20 game rules', 'url': 'bank/games/market_making/engine.py', 'licence': 'ours'}
        assert 400 <= len(re.findall(r"\b[\w]+(?:[-'][\w]+)*\b", body)) <= 900
        assert 'Worked example' in body
