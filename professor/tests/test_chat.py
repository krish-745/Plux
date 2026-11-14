"""The code-led chat (PROFESSOR_CHAT_MODE=code, and the fallback when the model fails) on a real student record: ask back, placement check, plan from saved evidence, prove-it.

The keyword rules run anywhere. The rest needs a database with the seed (PROFESSOR_TEST_DATABASE_URL; it WIPES the
student_* tables there, so point it at a test database, not the lab's) and the engine (PROFESSOR_ENGINE_DIR).
"""
import json
import os
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from professor.chat import check_plan_text, plan_text_by_code, rules
from professor.checker import key_letter, key_letters
from professor.llm import ModelDoor
from professor.pg_graph import PgGraph
from professor.plan import import_engine
from professor.server import create_app
from professor.students import Students

from .conftest import Recorder, fake_response

URL = os.environ.get('PROFESSOR_TEST_DATABASE_URL', '')
ENGINE_DIR = Path(os.environ['PROFESSOR_ENGINE_DIR']) if os.environ.get('PROFESSOR_ENGINE_DIR') else None


def live(fn):
    fn = pytest.mark.skipif(not URL, reason='set PROFESSOR_TEST_DATABASE_URL to a test database with the seed')(fn)
    return pytest.mark.skipif(import_engine(ENGINE_DIR)[1] is not None, reason='engine/ is not importable')(fn)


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


FACTS = {'student_said': {'goal': 'Software engineer', 'programme': 'CSE', 'semesters_finished': 5},
         'readiness_now_percent': 35,
         'steps': [{'n': 1, 'do': 'test_out', 'topic': 'Balanced tree', 'course': 'Data Structure', 'semester': 2},
                   {'n': 2, 'do': 'learn', 'topic': 'Graph traversal', 'course': 'Data Structure', 'semester': 2}]}


def test_plan_text_check():
    assert check_plan_text('First prove Balanced tree (semester 2), then graph traversal. You are 35% ready.', FACTS) == []
    assert check_plan_text('Start with graphs.', FACTS) == ['does not name step 1 (Balanced tree)']
    assert 'numbers not in the facts: 40' in check_plan_text('Balanced tree takes 40 minutes.', FACTS)[0]


def test_plan_text_by_code():
    t = plan_text_by_code(FACTS)
    assert t.startswith("You're 35% ready for Software engineer.\nNow: Prove you know Balanced tree (Data Structure).")
    assert check_plan_text(t, FACTS) == []


@pytest.mark.parametrize('msg', ['test me', "I'm ready", 'start'])
def test_rules_read_a_request_to_be_checked(msg):
    assert rules(msg, None)['intent'] == 'check'


@pytest.fixture
def lab(settings, store):
    st = Students(URL)
    st.migrate()
    st.wipe()
    g = PgGraph(URL)
    assert g.load()['loaded']

    def make(rec=None, mode='code'):
        door = ModelDoor(replace(settings, llm_daily_cap=100), store, completion_fn=rec or Recorder(),
                         sleep_fn=lambda s: None)
        app = create_app(settings=replace(settings, engine_dir=ENGINE_DIR, chat_mode=mode), store=store, door=door,
                         graph=g, students=st)
        return TestClient(app)
    return make, st


def say(client, cid, message, fake=True):
    r = client.post('/api/lab/chat', json={'conversation_id': cid, 'message': message, 'fake': fake})
    assert r.status_code == 200, r.text
    conv = r.json()['conversation']
    return conv, conv['turns'][-1]


def right_answer(st: Students, attempt_id: int) -> str:
    qid = st._one('SELECT question_id FROM student_attempts WHERE id = %s', (attempt_id,))['question_id']
    row = st._one('SELECT q.format, a.answer FROM kg_questions q JOIN kg_answers a ON a.question_id = q.id '
                  'WHERE q.id = %s', (qid,))
    if row['format'] == 'mcq':
        return key_letter(row['answer'])
    if row['format'] == 'msq':
        return ', '.join(sorted(key_letters(row['answer'])))
    return row['answer'].strip()


def wrong_answer(st: Students, attempt_id: int) -> str:
    qid = st._one('SELECT question_id FROM student_attempts WHERE id = %s', (attempt_id,))['question_id']
    row = st._one('SELECT q.format, a.answer FROM kg_questions q JOIN kg_answers a ON a.question_id = q.id '
                  'WHERE q.id = %s', (qid,))
    if row['format'] in ('mcq', 'msq'):
        return 'H'
    return '987654321'


@live
def test_ask_back_then_placement_then_plan_from_evidence(lab):
    make, st = lab
    c = make()
    conv, prof = say(c, None, 'I need a plan to prepare for software roles and I have already cleared 5 semesters')
    assert prof['meta']['kind'] == 'ask_back' and prof['meta']['asking_for'] == 'programme'
    sid = prof['meta']['student_id']
    p = st.profile(sid)
    assert p['goal_id'] == 'goal_software_engineer' and p['semesters_done'] == 5 and p['programme'] is None

    conv, prof = say(c, conv['id'], 'CSE')
    assert prof['meta']['kind'] == 'question' and prof['meta']['session']['kind'] == 'placement'
    assert 'Question 1 of' in prof['text'] and 'skip' in prof['text']
    assert len(st.courses_done(sid)) > 20
    placement = st.sessions(sid)[0]
    assert placement['kind'] == 'placement' and 1 <= len(placement['topic_ids']) <= 10

    # Right on the first question, wrong on the second, then skip.
    conv, prof = say(c, conv['id'], right_answer(st, conv['state']['attempt_id']))
    assert prof['text'].startswith('Right.') and prof['meta']['verdict']['checked_by'] == 'code'
    conv, prof = say(c, conv['id'], wrong_answer(st, conv['state']['attempt_id']))
    assert prof['text'].startswith('Not quite')
    conv, prof = say(c, conv['id'], 'skip')
    assert prof['meta']['kind'] == 'plan' and 'Stopped the check after 2 answers' in prof['text']
    assert [t['step'] for t in prof['meta']['trace']] == ['stop_check', 'engine', 'explain', 'check_text']
    assert st.session(placement['id'])['status'] == 'stopped'

    ev = st.evidence(sid)
    assert {e['source'] for e in ev} == {'placement'} and {e['passed'] for e in ev} == {True, False}
    plan = prof['meta']['plan']
    assert plan['evidence_used'] == len(ev) and plan['steps'][1]['preview'] and not plan['steps'][0]['preview']
    assert len(st.plans(sid)) == 1

    detail = c.get(f'/api/lab/students/{sid}').json()
    states = {t['id']: t['proof'] for t in detail['topics']}
    first, second = st.attempts(sid=sid)[:2]
    assert states[first['topic_id']] == 'proven'
    assert states[second['topic_id']] == 'practising'
    assert detail['sessions'][0]['attempts'][0]['correct'] is True and detail['plans']


@live
def test_all_right_in_a_course_proves_its_other_topics(lab):
    make, st = lab
    c = make()
    conv, prof = say(c, None, 'plan for software roles, CSE, finished 2 semesters')
    assert prof['meta']['kind'] == 'question'
    sid = prof['meta']['student_id']
    while conv['state'].get('mode') == 'placement':
        conv, prof = say(c, conv['id'], right_answer(st, conv['state']['attempt_id']))
    fin = prof['meta']['session']['result']
    assert fin['wrong'] == [] and fin['courses_passed']
    assert fin['topics_proven_by_course'] and 'more topics from them count as known' in prof['text']
    assert any(e['source'] == 'placement_course' for e in st.evidence(sid))
    assert prof['meta']['plan']['journey']['readiness_now'] > 0.05


@live
def test_no_semesters_means_no_placement_and_test_me_runs_a_prove_it(lab):
    make, st = lab
    c = make()
    conv, prof = say(c, None, 'plan for software roles, CSE, 0 semesters done')
    assert prof['meta']['kind'] == 'plan' and prof['meta']['plan']['steps'][0]['kind'] == 'learn'
    assert 'test me' in prof['text']
    conv, prof = say(c, conv['id'], 'test me')
    assert prof['meta']['kind'] == 'question' and prof['meta']['session']['kind'] == 'test_out'
    conv, prof = say(c, conv['id'], wrong_answer(st, conv['state']['attempt_id']))
    assert prof['text'].startswith('Not quite') and 'not proven yet' in prof['text']
    sid = prof['meta']['student_id']
    assert {e['source'] for e in st.evidence(sid)} == {'test_out'}
    assert st.sessions(sid)[-1]['status'] == 'done'


@live
def test_model_fills_the_form_and_its_wording_is_checked(lab):
    make, st = lab
    form1 = {'intent': 'plan', 'goal': 'ai_engineer', 'programme': None, 'semesters_done': 0}
    form2 = {'intent': 'plan', 'goal': None, 'programme': 'aids', 'semesters_done': None}
    rec = Recorder(fake_response(json.dumps(form1)), fake_response(json.dumps(form2)),
                   fake_response('Start with Introduction and programming basics, then keep going.'))
    c = make(rec)
    conv, prof = say(c, None, 'plan for AI jobs, just starting', fake=False)
    assert prof['meta']['trace'][0]['detail']['by'] == 'model' and prof['meta']['asking_for'] == 'programme'
    conv, prof = say(c, conv['id'], 'I am in the AI and data science programme', fake=False)
    assert prof['text'].startswith('Start with Introduction and programming basics')
    assert prof['meta']['plan']['programme'] == 'aids'
    check = next(t for t in prof['meta']['trace'] if t['step'] == 'check_text')['detail']
    assert check == {'problems': [], 'shown': 'model'}
    sent = json.loads(rec.calls[1]['messages'][-1]['content'])
    assert sent['professor_asked_for'] == 'programme'


@live
def test_clear_short_replies_skip_the_model(lab):
    make, st = lab
    form = {'intent': 'plan', 'goal': 'software_engineer', 'programme': None, 'semesters_done': 0}
    rec = Recorder(fake_response(json.dumps(form)), fake_response('Learn Introduction and programming basics first.'))
    c = make(rec)
    conv, prof = say(c, None, 'I want a plan for software developer roles', fake=False)
    assert len(rec.calls) == 1 and prof['meta']['asking_for'] == 'programme'
    conv, prof = say(c, conv['id'], 'cse', fake=False)
    understood = prof['meta']['trace'][0]['detail']
    assert understood['by'].startswith('rules (a clear short reply') and understood['changed'] == {'programme': 'cse'}
    assert len(rec.calls) == 2  # only the plan wording, no understanding call
    assert prof['meta']['kind'] == 'plan'


@live
def test_wording_that_invents_numbers_is_replaced(lab):
    make, st = lab
    form = {'intent': 'plan', 'goal': 'software_engineer', 'programme': 'cse', 'semesters_done': 0}
    rec = Recorder(fake_response(json.dumps(form)),
                   fake_response('Do Introduction and programming basics for 45 minutes a day, 99% guaranteed.'))
    c = make(rec)
    conv, prof = say(c, None, 'make me a plan for software engineering, CSE, first semester', fake=False)
    check = next(t for t in prof['meta']['trace'] if t['step'] == 'check_text')['detail']
    assert check['shown'] == 'code (fallback)' and '45' in check['problems'][0] and '99' in check['problems'][0]
    assert prof['text'].startswith("You're 0% ready for Software engineer.")


@live
def test_the_chat_works_with_the_model_down(lab):
    make, st = lab
    rec = Recorder(*[ValueError('provider down') for _ in range(20)])
    c = make(rec)
    conv, prof = say(c, None, 'I need a plan to prepare for software roles, cleared 2 semesters, CSE', fake=False)
    assert prof['meta']['trace'][0]['detail']['by'].startswith('rules (model failed')
    assert prof['meta']['kind'] == 'question'  # the placement check needs no model
    conv, prof = say(c, conv['id'], 'skip', fake=False)
    assert prof['meta']['kind'] == 'plan' and "% ready for Software engineer" in prof['text']
    check = next(t for t in prof['meta']['trace'] if t['step'] == 'check_text')['detail']
    assert check['shown'] == 'code (fallback)'


@live
def test_subject_question_and_reset(lab):
    make, st = lab
    c = make()
    conv, prof = say(c, None, 'How does Dijkstra find shortest paths?')
    assert prof['meta']['kind'] == 'answer' and prof['meta']['grounded']
    out = c.post('/api/lab/reset', json={'scope': 'students', 'confirm': True}).json()
    assert out['done'][0]['step'].startswith('students') and out['done'][0]['count'] == 1
    assert c.get('/api/lab/chats').json()['conversations'] == []
    assert st._one('SELECT count(*) AS n FROM kg_nodes')['n'] > 7000  # the graph is untouched


@live
def test_test_me_skips_steps_without_questions(lab):
    make, st = lab
    c = make()
    conv, prof = say(c, None, 'plan for software roles, CSE, finished 5 semesters')
    conv, prof = say(c, conv['id'], 'skip')
    assert prof['meta']['kind'] == 'plan'
    first = prof['meta']['plan']['steps'][0]['topic']['name']
    conv, prof = say(c, conv['id'], 'test me')
    assert prof['meta']['kind'] == 'question'
    step = next(t for t in prof['meta']['trace'] if t['step'] == 'prove_it')['detail']
    if step['skipped_no_questions']:
        assert step['skipped_no_questions'][0] == first and 'no questions yet' in prof['text']
    else:
        assert step['topic'] == first
