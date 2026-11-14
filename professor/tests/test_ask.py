"""Ask the Professor: notes found, only notes sent to the model, citations checked, every step in the trace.

Needs the seed in a database (PROFESSOR_TEST_DATABASE_URL); skips otherwise. Reads only. The model is faked.
"""
import os

import pytest
from fastapi.testclient import TestClient

from professor.ask import check_citations
from professor.llm import ModelDoor
from professor.pg_graph import PgGraph
from professor.server import create_app

from .conftest import Recorder, fake_response

URL = os.environ.get('PROFESSOR_TEST_DATABASE_URL', '')
db = pytest.mark.skipif(not URL, reason='set PROFESSOR_TEST_DATABASE_URL to a database with the seed loaded')


@pytest.fixture
def lab(settings, store):
    g = PgGraph(URL)
    assert g.load()['loaded']
    rec = Recorder(fake_response('Recursion is a function calling itself [N1], with a base case [N2] [N9].', 300, 20))
    door = ModelDoor(settings, store, completion_fn=rec, sleep_fn=lambda s: None)
    return TestClient(create_app(settings=settings, store=store, door=door, graph=g)), rec


def test_citations_are_checked_against_the_notes_given():
    notes = [{'ref': 'N1'}, {'ref': 'N2'}, {'ref': 'N3'}]
    c = check_citations('a [N1] b [N2] c [N1] d [N7]', notes)
    assert c == {'cited': ['N1', 'N2'], 'unknown': ['N7'], 'not_cited': ['N3'], 'count': 4}


@db
def test_answer_comes_with_sources_trace_and_only_notes_sent(lab):
    client, rec = lab
    r = client.post('/api/lab/ask', json={'question': 'Explain recursion to a second-year student in three sentences.'}).json()
    assert r['ok'] and r['grounded']
    assert [t['step'] for t in r['trace']] == ['search', 'prompt', 'model', 'check']
    search = r['trace'][0]['detail']
    assert search['words'] == ['recurs'] and 'student' in search['dropped']
    assert 1 <= len(r['sources']) <= 4 and all('recurs' in n['matched'] for n in r['sources'])
    assert r['citations']['cited'] == ['N1', 'N2'] and r['citations']['unknown'] == ['N9']
    assert r['sources'][0]['cited'] and r['sources'][0]['text']
    sent = rec.calls[-1]['messages'][-1]['content']
    assert sent.startswith('Notes:') and '[N1]' in sent
    assert 'q_' not in sent  # no exam question ids or text


@db
def test_no_matching_notes_says_so(lab):
    client, rec = lab
    r = client.post('/api/lab/ask', json={'question': 'what is a deadlock'}).json()
    assert not r['grounded'] and r['sources'] == []
    assert 'nothing on this question' in rec.calls[-1]['messages'][0]['content']
