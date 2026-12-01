import json
from collections import Counter
from pathlib import Path

import pytest
from check import check, score
from generate import make

HERE = Path(__file__).parent
ROOT = HERE.parents[2]


def load(name):
    return json.loads((HERE / name).read_text(encoding='utf-8'))


def pairs(flags):
    return {(f['kind'], f['screen']) for f in flags}


def test_flaws_and_repairs():
    flawed, fixed = load('flows.json'), load('flows_fixed.json')
    assert len(flawed) == len(fixed) == 15
    assert Counter(f['level'] for f in flawed) == {'easy': 5, 'medium': 5, 'hard': 5}
    coverage = set()
    for flow, repair in zip(flawed, fixed):
        assert flow['id'] == repair['id']
        assert 2 <= len(flow['planted']) <= 4
        assert pairs(check(flow)) == pairs(flow['planted'])
        assert not check(repair)
        coverage.update(f['kind'] for f in flow['planted'])
        # A checker must not use the answer key.
        assert check({**flow, 'planted': []}) == check(flow)
    assert coverage == {'dead_end', 'missing_error_state', 'missing_empty_state', 'no_back_path', 'unreachable', 'destructive_without_confirm'}


def test_schema():
    skills = {s['id'] for s in json.loads((ROOT / 'seed_data/kg/design/kg_skills.json').read_text(encoding='utf-8'))}
    for flow in load('flows.json') + load('flows_fixed.json'):
        ids = [s['id'] for s in flow['screens']]
        assert len(ids) == len(set(ids)) and flow['start'] in ids
        assert flow['product'] and set(flow['skills']) <= skills and flow['skills']
        assert all(s['title'] and s['kind'] in {'form', 'list', 'detail', 'confirm', 'error', 'empty', 'success'} for s in flow['screens'])
        assert all(t['from'] in ids and t['to'] in ids and t['trigger'] for t in flow['transitions'])


def test_determinism():
    for name, data in zip(('flows.json', 'flows_fixed.json'), make()):
        assert (HERE / name).read_bytes() == (json.dumps(data, indent=2) + '\n').encode('utf-8')
        assert check(data[0]) == check(data[0])


def test_score():
    flow = load('flows.json')[0]
    flags = flow['planted']
    assert score(flow, flags) == {'found': 2, 'missed': 0, 'false_flags': 0, 'recall': 1.0, 'precision': 1.0}
    assert score(flow, []) == {'found': 0, 'missed': 2, 'false_flags': 0, 'recall': 0.0, 'precision': 0.0}
    assert score(flow, [flags[0], flags[0], {'kind': 'unreachable', 'screen': 'list'}]) == {'found': 1, 'missed': 1, 'false_flags': 1, 'recall': 0.5, 'precision': 0.5}
    assert score(load('flows_fixed.json')[0], [])['recall'] == 0.0
    with pytest.raises(ValueError):
        score(flow, [{'kind': 'unreachable', 'screen': 'unknown'}])
