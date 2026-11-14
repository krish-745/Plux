"""The Professor's chat: it asks back for what a plan needs, then plans; every turn is saved with its trace.

The keyword rules run anywhere. The conversation tests need the seed (PROFESSOR_TEST_DATABASE_URL) and the engine
(PROFESSOR_ENGINE_DIR or a tree with engine/), and skip otherwise.
"""
import json
import os
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from professor.chat import rules
from professor.llm import ModelDoor
from professor.pg_graph import PgGraph
from professor.plan import import_engine
from professor.server import create_app

from .conftest import Recorder, fake_response

URL = os.environ.get('PROFESSOR_TEST_DATABASE_URL', '')
ENGINE_DIR = Path(os.environ['PROFESSOR_ENGINE_DIR']) if os.environ.get('PROFESSOR_ENGINE_DIR') else None


def live(fn):
    fn = pytest.mark.skipif(not URL, reason='set PROFESSOR_TEST_DATABASE_URL to a database with the seed loaded')(fn)
    return pytest.mark.skipif(import_engine(ENGINE_DIR)[1] is not None, reason='engine/ (wbs/5.1) is not importable')(fn)


def test_rules_read_the_example_message():
    r = rules('I need a plan to prepare for software roles and I have already cleared 5 semesters', None)
    assert r == {'intent': 'plan', 'goal': 'software_engineer', 'programme': None, 'semesters_done': 5}


@pytest.mark.parametrize('msg,asked,key,value', [
    ('CSE', 'programme', 'programme', 'cse'),
    ('ai & ds', 'programme', 'programme', 'aids'),
    ('AI and data science', 'programme', 'programme', 'aids'),
    ('5', 'semesters_done', 'semesters_done', 5),
    ('finished three semesters', 'semesters_done', 'semesters_done', 3),
    ('AI engineer roles', 'goal', 'goal', 'ai_engineer'),
])
def test_rules_read_short_answers(msg, asked, key, value):
    r = rules(msg, asked)
    assert r[key] == value and r['intent'] == 'plan'


def _app(settings, store, rec=None):
    g = PgGraph(URL)
    assert g.load()['loaded']
    door = ModelDoor(replace(settings, llm_daily_cap=50), store, completion_fn=rec or Recorder(),
                     sleep_fn=lambda s: None)
    return TestClient(create_app(settings=replace(settings, engine_dir=ENGINE_DIR), store=store, door=door, graph=g))


@live
def test_missing_programme_is_asked_then_the_plan_is_made(settings, store):
    client = _app(settings, store)
    one = client.post('/api/lab/chat', json={
        'message': 'I need a plan to prepare for software roles and I have already cleared 5 semesters',
        'fake': True}).json()['conversation']
    prof = one['turns'][-1]
    assert prof['role'] == 'professor' and prof['meta']['kind'] == 'ask_back'
    assert prof['meta']['asking_for'] == 'programme' and 'CSE or AI and data science' in prof['text']
    assert one['state'] == {'slots': {'goal': 'software_engineer', 'semesters_done': 5}, 'pending': 'plan',
                            'asked': 'programme'}

    two = client.post('/api/lab/chat', json={'conversation_id': one['id'], 'message': 'CSE', 'fake': True}).json()
    conv = two['conversation']
    assert [t['role'] for t in conv['turns']] == ['student', 'professor', 'student', 'professor']
    last = conv['turns'][-1]['meta']
    assert last['kind'] == 'plan'
    assert [t['step'] for t in last['trace']] == ['understand', 'mark_done', 'engine', 'explain']
    assert last['trace'][0]['detail']['changed'] == {'programme': 'cse'}
    done = last['trace'][1]['detail']
    assert done['semesters_done'] == 5 and done['courses'] > 20
    assert all(int(n.split()[0][1:]) <= 5 for n in done['course_names'])
    plan = last['plan']
    assert plan['programme'] == 'cse' and plan['goal']['id'] == 'goal_software_engineer'
    assert plan['steps'][0]['kind'] == 'test_out' and plan['claimed_topics'] > 0

    listed = client.get('/api/lab/chats').json()['conversations']
    assert listed[0]['id'] == conv['id'] and listed[0]['turns'] == 4
    assert client.get(f"/api/lab/chats/{conv['id']}").json()['conversation']['turns'][2]['text'] == 'CSE'


@live
def test_model_fills_the_form_and_tells_the_plan(settings, store):
    form1 = {'intent': 'plan', 'goal': 'ai_engineer', 'programme': None, 'semesters_done': 2}
    form2 = {'intent': 'plan', 'goal': None, 'programme': 'aids', 'semesters_done': None}
    rec = Recorder(fake_response(json.dumps(form1)), fake_response(json.dumps(form2)),
                   fake_response('Start by proving what you know from your first year.'))
    client = _app(settings, store, rec)
    c = client.post('/api/lab/chat', json={'message': 'plan for AI jobs, done 2 sems'}).json()['conversation']
    assert c['turns'][-1]['meta']['trace'][0]['detail']['by'] == 'model'
    c = client.post('/api/lab/chat', json={'conversation_id': c['id'], 'message': 'AI and DS'}).json()['conversation']
    last = c['turns'][-1]
    assert last['text'] == 'Start by proving what you know from your first year.'
    assert last['meta']['plan']['programme'] == 'aids'
    sent = json.loads(rec.calls[1]['messages'][-1]['content'])
    assert sent['professor_asked_for'] == 'programme' and sent['recent_turns'][0]['text'] == 'plan for AI jobs, done 2 sems'
    told = json.loads(rec.calls[2]['messages'][-1]['content'])
    assert told['student_said'] == {'goal': 'AI engineer', 'programme': 'AI and data science', 'semesters_finished': 2}


@live
def test_a_subject_question_is_answered_from_notes(settings, store):
    client = _app(settings, store)
    c = client.post('/api/lab/chat', json={'message': 'How does Dijkstra find shortest paths?', 'fake': True}).json()
    last = c['conversation']['turns'][-1]['meta']
    assert last['kind'] == 'answer' and last['grounded'] and last['sources']
    assert [t['step'] for t in last['trace']] == ['understand', 'search', 'prompt', 'model', 'check']
