"""Make a plan: the real graph through stream 5's engine, then retrieval and (optionally) the model.

Needs the seed in a database (PROFESSOR_TEST_DATABASE_URL) and engine/ importable (a tree with wbs/5.1 merged,
or PROFESSOR_ENGINE_DIR). Skips otherwise. Reads only.
"""
import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from professor.llm import ModelDoor
from professor.pg_graph import PgGraph
from professor.plan import import_engine
from professor.server import create_app

from .conftest import Recorder, fake_response

URL = os.environ.get('PROFESSOR_TEST_DATABASE_URL', '')
ENGINE_DIR = Path(os.environ['PROFESSOR_ENGINE_DIR']) if os.environ.get('PROFESSOR_ENGINE_DIR') else None
pytestmark = [
    pytest.mark.skipif(not URL, reason='set PROFESSOR_TEST_DATABASE_URL to a database with the seed loaded'),
    pytest.mark.skipif(import_engine(ENGINE_DIR)[1] is not None, reason='engine/ (wbs/5.1) is not importable'),
]


@pytest.fixture
def lab(settings, store):
    g = PgGraph(URL)
    assert g.load()['loaded']
    rec = Recorder(fake_response('Start with the basics, then functions.', 40, 12, 0.0001))
    door = ModelDoor(settings, store, completion_fn=rec, sleep_fn=lambda s: None)
    from dataclasses import replace
    app = create_app(settings=replace(settings, engine_dir=ENGINE_DIR), store=store, door=door, graph=g)
    return TestClient(app), rec


def test_options_list_both_goals_and_courses(lab):
    client, _ = lab
    o = client.get('/api/lab/plan/options').json()
    assert o['ok']
    assert {g['id'] for g in o['goals']} >= {'goal_software_engineer', 'goal_ai_engineer'}
    assert len(o['courses']) > 50 and set(o['programmes']) == {'cse', 'aids'}


@pytest.mark.parametrize('programme,goal', [('cse', 'goal_software_engineer'), ('aids', 'goal_ai_engineer')])
def test_fresh_student_gets_learn_steps_in_order_with_materials(lab, programme, goal):
    client, _ = lab
    r = client.post('/api/lab/plan', json={'programme': programme, 'goal': goal, 'steps': 6}).json()
    assert r['ok'], r
    assert r['journey']['topics'] > 50 and r['journey']['readiness_now'] == 0.0
    steps = r['steps']
    assert len(steps) == 6 and all(s['kind'] == 'learn' for s in steps)
    assert len({s['topic']['id'] for s in steps}) == 6  # each step moves on
    first = steps[0]
    assert first['skills'] and first['course']
    assert first['materials']['notes'] or first['materials']['questions']


def test_finished_courses_turn_into_test_outs(lab):
    client, _ = lab
    courses = client.get('/api/lab/plan/options').json()['courses']
    early = [c['id'] for c in courses if c['semester'] in (1, 2) and 'aids' in c['programmes']]
    r = client.post('/api/lab/plan', json={'programme': 'aids', 'goal': 'goal_ai_engineer',
                                            'done_courses': early, 'steps': 3}).json()
    assert r['claimed_topics'] > 0 and r['journey']['readiness_now'] > 0
    assert r['steps'][0]['kind'] == 'test_out'


def test_explain_sends_only_plan_facts_to_the_model(lab):
    client, rec = lab
    r = client.post('/api/lab/plan', json={'programme': 'cse', 'goal': 'goal_software_engineer', 'steps': 4,
                                            'explain': True}).json()
    assert r['explanation']['ok'] and 'basics' in r['explanation']['text']
    sent = json.loads(rec.calls[-1]['messages'][-1]['content'])
    assert set(sent) == {'goal', 'minutes_per_session', 'steps'} and len(sent['steps']) == 4
    assert all(set(s) == {'n', 'do', 'topic', 'course', 'why'} for s in sent['steps'])


def test_bad_programme_is_a_clear_error(lab):
    client, _ = lab
    r = client.post('/api/lab/plan', json={'programme': 'mech', 'goal': 'goal_software_engineer'}).json()
    assert not r['ok'] and 'programme' in r['error']
