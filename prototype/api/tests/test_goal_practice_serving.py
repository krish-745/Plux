"""Copy into prototype/api/tests/ in a disposable integration checkout.

Use the existing client fixture (it resets the test DB). Example, with local Postgres up:
P1_TEST_DB_ADMIN=postgresql://funda:funda@127.0.0.1:5433/funda \
P1_TEST_DB=funda_goal_smoke_1 python -m pytest -rs -q prototype/api/tests/test_goal_practice_serving.py
"""
import os
import re
from urllib.parse import urlsplit

import pytest

ADMIN = os.environ.get('P1_TEST_DB_ADMIN', '')
TEST_NAME = os.environ.get('P1_TEST_DB', '')
if not re.fullmatch(r'funda_goal_smoke_[a-z0-9_]+', TEST_NAME) or urlsplit(ADMIN).hostname not in {'127.0.0.1', '::1'}:
    pytest.skip('Requires an explicitly selected disposable goal-smoke database on local Postgres', allow_module_level=True)

ANSWER_FIELDS = {'answer', 'solution', 'key', 'correct', 'answer_key', 'correct_answer', 'correct_option', 'correct_index'}
TRUSTED = {'machine-checked', 'person-checked', 'calibrated'}


def ok(response):
    assert response.status_code == 200, f'HTTP {response.status_code}'
    return response.json()


@pytest.mark.parametrize(('goal_id', 'seed_goal', 'graph'), [
    ('GOAL_DESIGNER', 'goal_designer', 'design'),
    ('GOAL_FOUNDER', 'goal_founder', 'founder'),
])
def test_goal_practice_serves_and_records_evidence(client, goal_id, seed_goal, graph):
    from prototype.api import db, kg_read
    from prototype.api.engine import world

    with db.cursor() as cur:
        cur.execute('SELECT current_database() AS name')
        assert cur.fetchone()['name'] == TEST_NAME
        cur.execute("SELECT column_name FROM information_schema.columns WHERE table_schema = current_schema() AND table_name = 'kg_questions'")
        assert {'trust', 'needs_figure'} <= {r['column_name'] for r in cur.fetchall()}, 'Load bank trust migration first'
        cur.execute('''SELECT DISTINCT q.id, q.trust, q.needs_figure FROM kg_questions q
                       JOIN kg_nodes n ON n.id = q.id
                       JOIN kg_edges t ON t.src = q.id AND t.type = 'tests'
                       JOIN kg_edges g ON g.dst = t.dst AND g.type = 'needs' AND g.src = %s
                       WHERE n.graph = %s AND q.kind = 'question' ''', (seed_goal, graph))
        tagged = {r['id']: r for r in cur.fetchall()}
    assert any(r['trust'] in TRUSTED and not r['needs_figure'] for r in tagged.values()), 'No eligible goal-tagged questions in the loaded seed'

    ok(client.post('/api/admin/reset'))
    sid = 'S028'  # synthetic profile already used by the integration API smoke tests
    base = f'/api/students/{sid}'
    ok(client.post(f'{base}/goal', json={'goal_id': goal_id}))
    week = ok(client.get(f'{base}/plan/week'))
    picked = None
    for block in week['blocks']:
        if not block.get('assessed'):
            continue
        route = f"{base}/blocks/{block['topic']}"
        for item in ok(client.get(route))['questions']:
            assert not ANSWER_FIELDS.intersection(item), 'Pre-answer payload exposes grading fields'
            qid = item['question_id']
            if qid not in tagged:
                continue
            meta = tagged[qid]
            assert not meta['needs_figure'], 'A goal question that needs a figure was served'
            if picked is None and not item.get('done') and item.get('gradable') and meta['trust'] in TRUSTED:
                picked = route, item
    assert picked is not None, 'The weekly plan did not serve unattempted, gradable, trusted practice for this goal'

    route, item = picked
    parsed = kg_read.key_for(item['question_id'])
    assert parsed is not None and parsed[0].gradable
    key = parsed[0]
    if key.format == 'mcq':
        answer = min(key.correct)
    elif key.format == 'msq':
        answer = sorted(key.correct)
    else:
        answer = str(key.correct)

    def evidence_count():
        return world().store.db.execute('SELECT count(*) FROM evidence_log WHERE student_id = ?', (sid,)).fetchone()[0]

    before = evidence_count()
    result = ok(client.post(route + '/answers', json={'answers': [
        {'item_id': item['item_id'], 'response': answer, 'seconds': 30},
    ]}))
    assert result['recorded'] == 1 and not result.get('invalid')
    assert len(result['results']) == 1 and result['results'][0]['correct'] is True
    assert result['results'][0]['answer'] is not None
    assert evidence_count() == before + 1, 'Graded answer did not persist exactly one evidence row'
