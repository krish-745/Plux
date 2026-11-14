"""Graph lookups on the real database (stream 4's kg_* tables loaded from the seed).

These run only when PROFESSOR_TEST_DATABASE_URL points at a database with the seed loaded, for example
`host=127.0.0.1 port=5433 dbname=kb user=kb password=kb`. They read; they never write.
"""
import os

import pytest

from professor.pg_graph import PROGRAMME, PgGraph

URL = os.environ.get('PROFESSOR_TEST_DATABASE_URL', '')
pytestmark = pytest.mark.skipif(not URL, reason='set PROFESSOR_TEST_DATABASE_URL to a database with the seed loaded')


@pytest.fixture(scope='module')
def graph():
    g = PgGraph(URL)
    info = g.load()
    assert info['loaded'], info['error']
    return g


def test_counts_cover_every_kind(graph):
    (p,) = graph.info()['programmes']
    assert p['id'] == PROGRAMME
    assert all(p['counts'][k] > 0 for k in ('course', 'topic', 'skill', 'goal', 'question', 'note'))
    assert p['edges'] > 10000


def test_search_finds_goals_first_and_matches_aliases(graph):
    assert graph.search(PROGRAMME, 'software engineer')[0]['id'] == 'goal_software_engineer'
    assert any(h['id'] == 'merge_sort' for h in graph.search(PROGRAMME, 'merge sort', kind='skill'))


def test_skill_lookup_walks_the_graph(graph):
    r = graph.lookup(PROGRAMME, 'merge_sort')
    assert r['node']['kind'] == 'skill'
    assert r['path'] and r['path'][0]['kind'] == 'course'
    lists = r['lists']
    assert lists['questions']['count'] > 0
    assert lists['all earlier skills']['count'] >= lists['needs first']['count']
    assert {i['id'] for i in lists['goals that need it']['items']} >= {'goal_software_engineer'}


def test_goal_lookup_groups_by_course_and_weight(graph):
    r = graph.lookup(PROGRAMME, 'goal_software_engineer')
    assert r['lists']['skills it needs']['count'] == sum(b['skills'] for b in r['by_weight'])
    assert r['by_course'][0]['skills'] >= r['by_course'][-1]['skills']


def test_question_detail_has_text_and_answer(graph):
    qid = graph.lookup(PROGRAMME, 'merge_sort')['lists']['questions']['items'][0]['id']
    d = graph.lookup(PROGRAMME, qid)['detail']
    assert d.get('text')
    assert d.get('answer') or d.get('unsolvable') or d.get('source') in ('pyq', 'tutorial', 'assignment')


def test_unknown_node(graph):
    with pytest.raises(KeyError):
        graph.lookup(PROGRAMME, 'no_such_node')
    with pytest.raises(KeyError):
        graph.search('cse', 'x')


def test_bad_database_is_reported_not_raised():
    g = PgGraph('host=127.0.0.1 port=1 dbname=x user=x password=x connect_timeout=1')
    info = g.load()
    assert not info['loaded'] and 'Could not read the graph database' in info['error']
