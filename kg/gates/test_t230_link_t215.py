import json

import pytest

from kg.gates import t230_answer_keys as overlay
from kg.gates.t230_link_t215 import link


def test_links_only_complete_candidates_and_preserves_existing_seed(tmp_path):
    graph = tmp_path / 'me'
    graph.mkdir()
    for name, rows in {'nodes': [], 'questions': [], 'answers': [], 'hints': [],
                       'edges': [], 'skills': [{'id': 'addition'}]}.items():
        (graph / f'kg_{name}.json').write_text(json.dumps(rows), encoding='utf-8')
    source = {'id': 'new', 'graph': 'me', 'exam': 'Tutorial', 'format': 'numeric',
              'question_text': 'What is 20 + 22?', 'options': None}
    draft = {'graph': 'me', 'origin': 't215_tier1', 'status': 'keyed', 'author': 'model',
             'confidence': 'high', 'numeric': 42, 'answer': '42', 'solution': '20 + 22 = 42.',
             'nudge': 'Use addition.', 'steps': ['Start at 20.']}
    from kg import release
    [row] = overlay.tier1_candidates(release, tmp_path, [source], {'new': (draft, 'run')})
    with pytest.raises(ValueError, match='matches must cover'):
        link(tmp_path, [row], {})
    link(tmp_path, [row], {'new': 'addition'})
    questions = json.loads((graph / 'kg_questions.json').read_text(encoding='utf-8'))
    edges = json.loads((graph / 'kg_edges.json').read_text(encoding='utf-8'))
    assert questions[0]['id'] == 'new'
    assert edges == [{'src': 'new', 'dst': 'addition', 'type': 'tests', 'w': 1.0}]
    with pytest.raises(ValueError, match='duplicate item'):
        link(tmp_path, [row], {'new': 'addition'})
