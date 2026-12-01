import json
from collections import Counter
from pathlib import Path

import pytest

from score import score

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
SCRIPTS = json.loads((HERE / 'scripts.json').read_text(encoding='utf-8-sig'))
KINDS = {'leading', 'hypothetical', 'pitching', 'compound', 'closed'}


def test_scripts_schema_and_coverage():
    assert len(SCRIPTS) == 15
    assert [s['id'] for s in SCRIPTS] == [f'iscript_{i:02}' for i in range(1, 16)]
    assert Counter(s['level'] for s in SCRIPTS) == {'easy': 5, 'medium': 5, 'hard': 5}
    skill_ids = set()
    for area in ('founder', 'design'):
        skill_ids.update(s['id'] for s in json.loads((ROOT / f'seed_data/kg/{area}/kg_skills.json').read_text(encoding='utf-8')))
    questions = []
    coverage = Counter()
    for script in SCRIPTS:
        assert len(script['context'].split('. ')) in (2, 3)
        assert 8 <= len(script['questions']) <= 12
        assert all(isinstance(q, str) and q.strip() for q in script['questions'])
        questions.extend(script['questions'])
        assert 3 <= len(script['planted']) <= 5
        indexes = [p['index'] for p in script['planted']]
        assert len(indexes) == len(set(indexes))
        assert all(type(i) is int and 0 <= i < len(script['questions']) for i in indexes)
        assert all(p['kind'] in KINDS and p['why'].strip() and p['better'].strip() for p in script['planted'])
        coverage.update({p['kind'] for p in script['planted']})
        assert {'fnd_avoiding_leading_questions', 'des_avoiding_leading_questions'} <= set(script['skills']) <= skill_ids
        assert len(script['sources']) == 2
        assert all(s['title'] and s['url'].startswith('https://') and s['licence'] == 'cited, not quoted' for s in script['sources'])
    assert len(questions) == len(set(questions))
    assert all(coverage[kind] >= 8 for kind in KINDS)


def test_score():
    script = SCRIPTS[0]
    flags = [p['index'] for p in script['planted']]
    assert score(script, flags) == {'found': 5, 'missed': 0, 'false_flags': 0, 'recall': 1.0, 'precision': 1.0}
    assert score(script, []) == {'found': 0, 'missed': 5, 'false_flags': 0, 'recall': 0.0, 'precision': 0.0}
    assert score(script, [flags[0], flags[0], 0]) == {'found': 1, 'missed': 4, 'false_flags': 1, 'recall': 0.2, 'precision': 0.5}
    with pytest.raises(ValueError):
        score(script, [-1])
