"""The Professor as a Claude-style agent: scripted tool calls (no real model), real student records.

Needs a test database with the seed (PROFESSOR_TEST_DATABASE_URL; it wipes student_* there) and the engine.
"""
import json

from .conftest import Recorder, fake_response, tool_reply
from .test_chat import lab, live, right_answer, say  # noqa: F401  (lab is a fixture)


def steps(prof, name):
    return [t for t in prof['meta']['trace'] if t['step'] == name]


@live
def test_ask_back_then_placement_through_tools(lab):
    make, st = lab
    rec = Recorder(
        tool_reply(('update_profile', {'goal': 'software_engineer', 'semesters_done': 5})),
        tool_reply(text='Which programme are you in: CSE or AI and data science?'),
        tool_reply(('update_profile', {'programme': 'cse'}), ('make_plan', {})),
        tool_reply(('start_check', {'kind': 'placement'})),
    )
    c = make(rec, mode='agent')
    conv, prof = say(c, None, 'I need a plan to prepare for software roles, cleared 5 semesters', fake=False)
    assert prof['text'] == 'Which programme are you in: CSE or AI and data science?'
    assert prof['meta']['agent'] and prof['meta']['tools_used'] == ['update_profile']
    sid = prof['meta']['student_id']
    assert st.profile(sid)['goal_id'] == 'goal_software_engineer' and st.profile(sid)['semesters_done'] == 5
    first = rec.calls[0]
    assert first['tools'] and first['messages'][0]['content'].startswith('You are the Professor')
    assert 'Missing for a plan: goal, programme, semesters_finished' in first['messages'][1]['content']

    conv, prof = say(c, conv['id'], 'cse', fake=False)
    second_turn = rec.calls[2]['messages']
    assert 'Missing for a plan: programme' in second_turn[1]['content']
    assert 'No placement check yet.' in second_turn[1]['content']
    assert [m['role'] for m in second_turn[2:5]] == ['user', 'assistant', 'user']  # recent turns, word for word
    tools = steps(prof, 'tool')
    assert [t['label'] for t in tools] == ['Tool: update_profile', 'Tool: make_plan', 'Tool: start_check']
    assert tools[1]['detail']['result']['error'] == 'placement check first'  # code enforces the order
    assert prof['meta']['kind'] == 'question' and conv['state']['mode'] == 'placement'
    assert 'Question 1 of' in prof['text']
    # The check question went to the student as stored, never to the model.
    assert prof['meta']['question']['text'] not in json.dumps(rec.calls[-1]['messages'])

    # Answers are checked by code, with no model call.
    calls_before = len(rec.calls)
    conv, prof = say(c, conv['id'], right_answer(st, conv['state']['attempt_id']), fake=False)
    assert prof['text'].startswith('Right.') and len(rec.calls) == calls_before


@live
def test_memory_is_saved_shown_refused_and_forgotten(lab):
    make, st = lab
    rec = Recorder(
        tool_reply(('remember', {'type': 'learning', 'name': 'short answers',
                                 'description': 'Prefers short answers with one example'}),
                   ('remember', {'type': 'about', 'name': 'cgpa', 'description': 'Has a CGPA of 9.1'})),
        tool_reply(text='Got it, I will keep things short.'),
    )
    c = make(rec, mode='agent')
    conv, prof = say(c, None, 'please keep answers short, one example is enough. my cgpa is 9.1', fake=False)
    sid = prof['meta']['student_id']
    results = [t['detail']['result'] for t in steps(prof, 'tool')]
    assert results[0]['saved'] and results[1] == {'saved': False, 'refused': 'it contains grades or marks, which Funda never stores'}
    assert prof['text'] == "Got it, I will keep things short.\n\nI'll remember: Prefers short answers with one example."
    (m,) = st.memories(sid)
    assert m['name'] == 'short-answers' and m['type'] == 'learning' and m['source'] == 'professor'

    # Next turn the index is in the context; the model forgets it on request.
    rec.replies += [tool_reply(('forget', {'id': m['id']})), tool_reply(text='Done.')]
    conv, prof = say(c, conv['id'], 'actually forget that, long answers are fine', fake=False)
    assert f"- [learning] short-answers (id {m['id']}): Prefers short answers" in rec.calls[2]['messages'][1]['content']
    assert st.memories(sid) == [] and prof['text'].endswith('Forgotten: Prefers short answers with one example.')


@live
def test_the_student_controls_their_memory_through_the_api(lab):
    make, st = lab
    c = make(Recorder(tool_reply(text='Hello!')), mode='agent')
    conv, prof = say(c, None, 'hi', fake=False)
    sid = prof['meta']['student_id']
    r = c.post(f'/api/lab/students/{sid}/memories', json={'type': 'goals', 'description': 'Targets product companies'})
    mid = r.json()['memory']['id']
    assert r.json()['memory']['source'] == 'student'
    assert c.post(f'/api/lab/students/{sid}/memories', json={'type': 'about', 'description': 'Roll 21CS10001'}).status_code == 400
    r = c.put(f'/api/lab/students/{sid}/memories/{mid}', json={'description': 'Targets product startups'})
    assert r.json()['memory']['description'] == 'Targets product startups'
    assert c.get(f'/api/lab/students/{sid}').json()['memories'][0]['id'] == mid
    assert c.delete(f'/api/lab/students/{sid}/memories/{mid}').json() == {'deleted': mid}
    assert st.memories(sid) == []


@live
def test_subject_answers_come_from_notes_with_citations_checked(lab):
    make, st = lab
    rec = Recorder(tool_reply(('search_notes', {'query': 'dijkstra shortest path'})),
                   tool_reply(text='Dijkstra keeps the closest unvisited node next [N1], and edges must not be '
                                   'negative [N7].'))
    c = make(rec, mode='agent')
    conv, prof = say(c, None, 'how does dijkstra work?', fake=False)
    tool_result = json.loads(rec.calls[1]['messages'][-1]['content'])
    assert tool_result['notes'][0]['ref'] == 'N1' and 'Dijkstra' in tool_result['notes'][0]['name']
    assert prof['meta']['kind'] == 'answer' and prof['meta']['citations']['cited'] == ['N1']
    assert prof['meta']['citations']['unknown'] == ['N7']


@live
def test_a_plan_by_the_agent_is_checked_like_any_other(lab):
    make, st = lab
    rec = Recorder(
        tool_reply(('update_profile', {'goal': 'software_engineer', 'programme': 'cse', 'semesters_done': 0}),
                   ('make_plan', {})),
        tool_reply(text='Spend 45 minutes a day on it and you will be 100% ready in a month.'))
    c = make(rec, mode='agent')
    conv, prof = say(c, None, 'plan for SDE, CSE, starting first semester', fake=False)
    check = steps(prof, 'check_text')[0]['detail']
    assert check['shown'] == 'code (fallback)' and prof['text'].startswith("You're 0% ready for Software engineer.")
    assert prof['meta']['kind'] == 'plan' and st.plans(prof['meta']['student_id'])


@live
def test_tool_rounds_are_capped(lab):
    make, st = lab
    rec = Recorder(*[tool_reply(('recall', {'query': 'x'})) for _ in range(10)])
    c = make(rec, mode='agent')
    conv, prof = say(c, None, 'what do you remember about me?', fake=False)
    assert len(steps(prof, 'model')) == 5 and steps(prof, 'cap')
    assert prof['text'].startswith('Sorry, I lost my thread')


@live
def test_model_down_falls_back_to_the_code_led_turn(lab):
    make, st = lab
    c = make(Recorder(*[ValueError('provider down') for _ in range(20)]), mode='agent')
    conv, prof = say(c, None, 'I need a plan for software roles, cleared 2 semesters, CSE', fake=False)
    assert steps(prof, 'fallback') and prof['meta']['kind'] == 'question'
    assert 'agent' not in prof['meta']


@live
def test_fake_model_uses_the_code_led_turn(lab):
    make, st = lab
    rec = Recorder()
    c = make(rec, mode='agent')
    conv, prof = say(c, None, 'plan for software roles, CSE, 0 semesters done', fake=True)
    assert prof['meta']['kind'] == 'plan' and rec.calls == []


@live
def test_long_conversations_are_compacted(lab, monkeypatch):
    monkeypatch.setenv('CHAT_SUMMARY_TRIGGER', '60')
    monkeypatch.setenv('CHAT_RECENT_TOKENS', '40')
    monkeypatch.setenv('CHAT_RECENT_MIN_TURNS', '2')
    make, st = lab
    rec = Recorder(tool_reply(text='Tell me more about what you want to build ' * 3),
                   tool_reply(text='Mobile apps are a good fit for software roles ' * 3),
                   fake_response('The student wants to build mobile apps.'),
                   tool_reply(text='Noted.'))
    c = make(rec, mode='agent')
    conv, _ = say(c, None, 'I like building things and want a good job', fake=False)
    conv, _ = say(c, conv['id'], 'mostly mobile apps for now, maybe games later on', fake=False)
    conv, prof = say(c, conv['id'], 'ok', fake=False)
    folded = steps(prof, 'compact')[0]['detail']
    assert folded['by'] == 'model' and folded['folded_turns'] >= 2
    sent = rec.calls[-1]['messages']
    assert 'The student wants to build mobile apps.' in sent[1]['content']
    context = steps(prof, 'context')[0]['detail']
    assert context['older_turns_in_summary'] == folded['folded_turns'] and context['recent_turns'] >= 2
