"""Memory guards, the memory index, the recent window and compaction: pure, no database, no model."""
from types import SimpleNamespace

import pytest

from professor import context as ctx
from professor import memory as mem


@pytest.mark.parametrize('desc', [
    'Prefers short answers with one example', 'Wants code before theory', 'Practises on leetcode150 lists',
    'Studies late at night', 'Aiming for product companies'])
def test_ordinary_facts_are_allowed(desc):
    clean, why = mem.check('learning', desc, desc, '')
    assert why is None and clean['name'] == mem.slug(desc) and clean['body'] == desc


@pytest.mark.parametrize('desc,what', [
    ('Email is a.b@example.com', 'email'), ('Call on +91 98765 43210', 'phone'), ('Roll 21CS10001', 'roll number'),
    ('My CGPA is 8.1', 'grades'), ('Scored 92 marks in DSA', 'grades'), ('My name is Riya', 'name'),
    ('Shared their api key', 'secret'), ('Has 5 semesters done', 'profile')])
def test_personal_data_and_profile_facts_are_refused(desc, what):
    clean, why = mem.check('about', 'x', desc, '')
    assert clean is None and what in why


def test_shape_rules():
    assert mem.check('mood', 'x', 'y', '')[1].startswith('type must be')
    assert 'one line' in mem.check('about', 'x', 'a\nb', '')[1]
    assert 'one fact' in mem.check('about', 'x', 'y', 'z' * 700)[1]
    assert mem.slug('  Prefers SHORT answers!! ') == 'prefers-short-answers'


def test_index_groups_by_type_and_recall_finds_by_words_or_id():
    ms = [{'id': 2, 'type': 'learning', 'name': 'short-answers', 'description': 'Prefers short answers', 'body': 'b2'},
          {'id': 1, 'type': 'about', 'name': 'night-owl', 'description': 'Studies at night', 'body': 'late study'}]
    assert mem.index(ms).splitlines() == ['- [about] night-owl (id 1): Studies at night',
                                          '- [learning] short-answers (id 2): Prefers short answers']
    assert mem.index([]) == '(no memories yet)'
    assert [m['id'] for m in mem.recall(ms, 'when do they study')] == [1]
    assert [m['id'] for m in mem.recall(ms, ids=[2])] == [2]
    assert len(mem.recall(ms)) == 2


def turns(*sizes):
    return [{'id': i + 1, 'role': 'student' if i % 2 == 0 else 'professor', 'text': 'x' * (n * 4), 'meta': {}}
            for i, n in enumerate(sizes)]


def test_recent_window_fits_the_budget_but_keeps_a_minimum():
    assert ctx.recent_window(turns(100, 100, 100, 100, 100), budget=250, min_turns=1) == 2
    assert ctx.recent_window(turns(1000, 1000, 1000, 1000, 1000), budget=250, min_turns=4) == 4
    assert ctx.recent_window(turns(10, 10), budget=3000, min_turns=4) == 2


class Door:
    def __init__(self, ok=True, text='They want SDE roles and took a placement check.'):
        self.ok, self.text, self.calls = ok, text, []

    def complete_text(self, **kw):
        self.calls.append(kw)
        return SimpleNamespace(ok=self.ok, fake=False, text=self.text if self.ok else '', call_id=7)


class Store:
    def __init__(self):
        self.saved = None

    def set_summary(self, cid, summary, upto):
        self.saved = (cid, summary, upto)


def test_compaction_folds_only_old_turns_and_only_over_the_trigger(monkeypatch):
    monkeypatch.setenv('CHAT_SUMMARY_TRIGGER', '500')
    monkeypatch.setenv('CHAT_RECENT_TOKENS', '250')
    monkeypatch.setenv('CHAT_RECENT_MIN_TURNS', '2')
    small = {'id': 1, 'turns': turns(100, 100), 'summary': '', 'summary_upto': 0}
    assert ctx.compact(Store(), Door(), small) is None
    conv = {'id': 1, 'turns': turns(200, 200, 200, 100, 100), 'summary': 'before', 'summary_upto': 0}
    store, door = Store(), Door()
    out = ctx.compact(store, door, conv)
    assert out['folded_turns'] == 3 and out['kept_turns'] == 2 and out['by'] == 'model'
    assert store.saved == (1, 'They want SDE roles and took a placement check.', 3)
    assert '"summary_so_far": "before"' in door.calls[0]['user']


def test_compaction_without_the_model_writes_a_plain_summary(monkeypatch):
    monkeypatch.setenv('CHAT_SUMMARY_TRIGGER', '10')
    monkeypatch.setenv('CHAT_RECENT_MIN_TURNS', '1')
    monkeypatch.setenv('CHAT_RECENT_TOKENS', '1')
    conv = {'id': 3, 'turns': [{'id': 1, 'role': 'student', 'text': 'plan for SDE ' * 10, 'meta': {}},
                               {'id': 2, 'role': 'professor', 'text': 'Which programme?', 'meta': {'kind': 'ask_back'}},
                               {'id': 3, 'role': 'student', 'text': 'cse', 'meta': {}}],
            'summary': '', 'summary_upto': 0}
    store = Store()
    out = ctx.compact(store, Door(ok=False), conv)
    assert out['by'] == 'code' and store.saved[2] == 2
    assert store.saved[1].splitlines()[1] == 'Professor (ask_back): Which programme?'


def test_context_block_has_profile_index_summary_and_state():
    block = ctx.student_context({'id': 'lab-1', 'goal_id': 'goal_software_engineer', 'programme': None,
                                 'semesters_done': 5},
                                [{'id': 1, 'type': 'learning', 'name': 'short', 'description': 'Prefers short answers'}],
                                'Earlier: asked for a plan.', {'asked': 'programme', 'placement_done': False})
    assert 'Missing for a plan: programme' in block and '- [learning] short (id 1)' in block
    assert 'Earlier: asked for a plan.' in block and 'You last asked for: programme.' in block
    assert 'No placement check yet.' in block


def test_the_fixed_instructions_hold_no_student_data():
    assert 'lab-' not in ctx.SYSTEM and '{' not in ctx.SYSTEM
