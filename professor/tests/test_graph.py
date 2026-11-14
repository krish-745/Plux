"""Graph lookups on a tiny built graph in stream 4's file shape (kg/<programme>/out/graph.json)."""
import json

import pytest
from fastapi.testclient import TestClient

from professor.graph import Graph
from professor.server import create_app
from professor.store import Store

TINY = {
    'program': {'program_id': 'cse', 'program_name': 'Test programme'},
    'courses': [{'course_id': 'CSX01', 'course_name': 'Programming', 'course_type': 'Core', 'semester': 1}],
    'nodes': [
        {'id': 'basics', 'name': 'Basics', 'source': 'syllabus', 'course_id': 'CSX01', 'is_leaf': False},
        {'id': 'loops', 'name': 'Loops', 'source': 'syllabus', 'course_id': 'CSX01', 'is_leaf': False},
        {'id': 'variables', 'name': 'Variables', 'course_id': 'CSX01', 'is_leaf': True},
        {'id': 'for_loop', 'name': 'For loop', 'course_id': 'CSX01', 'is_leaf': True},
        {'id': 'nested_loops', 'name': 'Nested loops', 'course_id': 'CSX01', 'is_leaf': True},
        {'id': 'goal_swe', 'type': 'goal', 'name': 'Software engineer', 'status': 'proposed'},
        {'id': 'q1', 'type': 'question', 'course_id': 'CSX01', 'source_kind': 'pyq', 'format': 'short'},
        {'id': 'n1', 'type': 'note', 'course_id': 'CSX01', 'title': 'Loop notes'},
        {'id': 'n1_d1', 'type': 'question', 'course_id': 'CSX01', 'source_kind': 'derived', 'format': 'mcq'},
    ],
    'edges': [
        {'from': 'basics', 'type': 'part_of', 'to': 'CSX01'},
        {'from': 'loops', 'type': 'part_of', 'to': 'CSX01'},
        {'from': 'variables', 'type': 'part_of', 'to': 'basics'},
        {'from': 'for_loop', 'type': 'part_of', 'to': 'loops'},
        {'from': 'nested_loops', 'type': 'part_of', 'to': 'loops'},
        {'from': 'for_loop', 'type': 'requires', 'to': 'basics'},  # a topic prerequisite means its leaves
        {'from': 'nested_loops', 'type': 'requires', 'to': 'for_loop'},
        {'from': 'goal_swe', 'type': 'needs', 'to': 'for_loop', 'w': 1.0},
        {'from': 'goal_swe', 'type': 'needs', 'to': 'variables', 'w': 0.5},
        {'from': 'q1', 'type': 'tests', 'to': 'for_loop', 'w': 0.7},
        {'from': 'n1', 'type': 'covers', 'to': 'for_loop', 'w': 1.0},
        {'from': 'n1_d1', 'type': 'derived_from', 'to': 'n1'},
    ],
}


@pytest.fixture
def kg_dir(tmp_path):
    out = tmp_path / 'kg' / 'cse' / 'out'
    out.mkdir(parents=True)
    (out / 'graph.json').write_text(json.dumps(TINY), encoding='utf-8')
    return tmp_path / 'kg'


@pytest.fixture
def graph(kg_dir):
    g = Graph(kg_dir)
    g.load()
    return g


def test_load_counts_kinds(graph):
    info = graph.info()
    assert info['loaded'] and info['error'] is None
    (p,) = info['programmes']
    assert p['id'] == 'cse'
    assert p['counts'] == {'course': 1, 'topic': 2, 'skill': 3, 'goal': 1, 'question': 2, 'note': 1}
    assert p['edges'] == len(TINY['edges'])


def test_missing_folder_is_an_error_not_a_crash(tmp_path):
    g = Graph(tmp_path / 'nope')
    info = g.load()
    assert not info['loaded'] and 'not found' in info['error']


def test_search_ranks_goals_first_and_skips_questions(graph):
    hits = graph.search('cse', 'loop')
    assert [h['id'] for h in hits] == ['loops', 'for_loop', 'nested_loops']
    assert graph.search('cse', 'software')[0]['kind'] == 'goal'
    assert graph.search('cse', 'loop', kind='skill')[0]['id'] == 'for_loop'


def test_skill_lookup(graph):
    r = graph.lookup('cse', 'nested_loops')
    assert [n['id'] for n in r['path']] == ['CSX01', 'loops']
    lists = r['lists']
    assert [i['id'] for i in lists['needs first']['items']] == ['for_loop']
    # nested_loops -> for_loop -> basics (topic) -> variables
    assert [(i['id'], i['depth']) for i in lists['all earlier skills']['items']] == [('for_loop', 1), ('variables', 2)]


def test_skill_lookup_shows_goals_notes_questions(graph):
    lists = graph.lookup('cse', 'for_loop')['lists']
    assert [i['id'] for i in lists['goals that need it']['items']] == ['goal_swe']
    assert lists['notes']['items'][0]['id'] == 'n1'
    assert lists['questions']['items'][0] == {'id': 'q1', 'kind': 'question', 'label': 'q1', 'course_id': 'CSX01',
                                              'source_kind': 'pyq', 'format': 'short', 'w': 0.7}
    assert [i['id'] for i in lists['needed by']['items']] == ['nested_loops']


def test_goal_lookup_sorts_by_weight_and_groups_by_course(graph):
    r = graph.lookup('cse', 'goal_swe')
    assert [i['id'] for i in r['lists']['skills it needs']['items']] == ['for_loop', 'variables']
    assert r['by_course'] == [{'course_id': 'CSX01', 'skills': 2}]


def test_course_and_note_lookups(graph):
    course = graph.lookup('cse', 'CSX01')['lists']
    assert course['skills under it']['count'] == 3
    assert {i['id'] for i in course['children']['items']} == {'basics', 'loops'}
    note = graph.lookup('cse', 'n1')['lists']
    assert note['covers skills']['items'][0]['id'] == 'for_loop'
    assert note['questions written from it']['items'][0]['id'] == 'n1_d1'


def test_unknown_node_and_programme(graph):
    with pytest.raises(KeyError):
        graph.lookup('cse', 'nope')
    with pytest.raises(KeyError):
        graph.search('aids', 'x')


def test_api_and_reset_reloads_graph(settings, kg_dir):
    store = Store(settings.data_dir)
    g = Graph(kg_dir)
    g.load()
    client = TestClient(create_app(settings=settings, store=store, graph=g))
    assert client.get('/api/lab/graph').json()['programmes'][0]['id'] == 'cse'
    assert client.get('/api/lab/graph/cse/search', params={'q': 'nested'}).json()['results'][0]['id'] == 'nested_loops'
    assert client.get('/api/lab/graph/cse/node/goal_swe').json()['node']['kind'] == 'goal'
    assert client.get('/api/lab/graph/cse/node/nope').status_code == 404
    assert client.get('/api/lab/graph/xyz/search', params={'q': 'a'}).status_code == 404
    # The files change on disk (a new offline build); reset everything picks it up, without rebuilding anything.
    changed = dict(TINY, nodes=TINY['nodes'] + [{'id': 'while_loop', 'name': 'While loop', 'is_leaf': True}])
    (kg_dir / 'cse' / 'out' / 'graph.json').write_text(json.dumps(changed), encoding='utf-8')
    done = client.post('/api/lab/reset', json={'scope': 'everything', 'confirm': True}).json()['done']
    assert {'step': 'graph reloaded from files (nodes)', 'count': 11} in done
    assert client.get('/api/lab/graph/cse/node/while_loop').status_code == 200
