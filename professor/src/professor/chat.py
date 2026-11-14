"""The Professor's chat turn (lab version): understand the message, ask back for what is missing, then plan or answer.

One turn:
1. Understand. The model fills a small form (intent, goal, programme, semesters finished) from the latest message
   and the conversation so far. Only what the student said; nothing guessed. If the model is faked or its reply
   does not fit the form, keyword rules fill it instead, and the trace says which one did.
2. Merge with what the conversation already knows (a later answer replaces an earlier one).
3. Decide:
   - a plan with something missing: ask for the first missing thing. The question is written by code, not the
     model, so it is always the same and always asks for exactly one thing;
   - a plan with everything known: courses of the finished semesters count as done, the engine plans, the
     notes and questions are fetched, and the model tells the plan in plain words;
   - a question about a subject: answered from the notes (ask.py);
   - anything else: a short fixed reply saying what the Professor can do.
Every turn is saved with its trace, so the lab can show the whole conversation and what happened at each step.
"""
from __future__ import annotations

import json
import re
import time
from typing import Any, Literal

from pydantic import BaseModel, Field

from .ask import ask

GOALS = {'software_engineer': 'goal_software_engineer', 'ai_engineer': 'goal_ai_engineer'}
PROGRAMME_NAMES = {'cse': 'CSE', 'aids': 'AI and data science'}
REQUIRED = ('goal', 'programme', 'semesters_done')
ASK_FOR = {
    'goal': 'What kind of role are you preparing for: software engineering or AI engineering?',
    'programme': 'Which programme are you in: CSE or AI and data science?',
    'semesters_done': 'How many semesters have you finished so far (0 to 8)?',
}
OTHER_REPLY = ('I can make you a study plan for a role (software or AI engineering), or answer a question from '
               'your course notes. What would you like?')
PLAN_STEPS = 8
RECENT = 8  # turns of history the model sees when understanding a message


class Understanding(BaseModel):
    intent: Literal['plan', 'question', 'other']
    goal: Literal['software_engineer', 'ai_engineer'] | None = None
    programme: Literal['cse', 'aids'] | None = None
    semesters_done: int | None = Field(default=None, ge=0, le=8)


UNDERSTAND_SYSTEM = (
    "You read a college student's latest chat message to Funda's Professor and fill a small form. Fill a field "
    "only from what the student actually said in this conversation; otherwise null. Never guess.\n"
    "- intent: 'plan' if they want a study or preparation plan, or are answering a question the Professor asked "
    "about their plan; 'question' if they ask about a subject or concept; 'other' otherwise.\n"
    "- goal: 'software_engineer' for software, SDE, developer or backend roles; 'ai_engineer' for AI, ML or data "
    "science roles.\n"
    "- programme: 'cse' for computer science (and engineering); 'aids' for AI and data science.\n"
    "- semesters_done: how many semesters they have finished (0 to 8). 'In third year' means 4; 'in 3rd sem' means 2."
)

EXPLAIN_SYSTEM = (
    "You are Funda's Professor. Tell the student their plan in plain, warm words, in under 160 words. Use only the "
    "facts in the JSON: what they told you, how many courses were counted as done, and the steps in order "
    "(test_out = they finished the course, so a quick check proves it; learn = new; practise = not at the bar yet; "
    "unblock = a prerequisite they are stuck on). Do not add topics, numbers or advice that are not in the facts."
)

_WORD_NUM = {'zero': 0, 'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8,
             'first': 1, 'second': 2, 'third': 3, 'fourth': 4, 'fifth': 5, 'sixth': 6, 'seventh': 7, 'eighth': 8}


def rules(message: str, asked: str | None) -> dict[str, Any]:
    """Keyword fallback when the model can't fill the form. Simple on purpose; the trace says when it was used."""
    t = message.lower()
    out: dict[str, Any] = {'intent': 'other', 'goal': None, 'programme': None, 'semesters_done': None}
    if re.search(r'\b(ai|ml|machine learning|data scien\w*)\b.{0,20}\b(engineer|role|job)', t) or 'ai engineer' in t:
        out['goal'] = 'ai_engineer'
    elif re.search(r'\b(software|sde|developer|backend|swe)\b', t):
        out['goal'] = 'software_engineer'
    if re.search(r'\b(aids|ai\s*(and|&)\s*ds|ai\s*(and|&)\s*data science|ai-ds)\b', t):
        out['programme'] = 'aids'
    elif re.search(r'\b(cse|cs|computer science)\b', t):
        out['programme'] = 'cse'
    m = re.search(r'(\d)\s*(?:sem|semester)', t) or re.search(r'(?:sem|semester)s?\s*(\d)', t) or \
        re.search(r'\b(' + '|'.join(_WORD_NUM) + r')\s+(?:sem|semester)', t)
    if m:
        v = m.group(1)
        out['semesters_done'] = int(v) if v.isdigit() else _WORD_NUM[v]
    elif asked == 'semesters_done' and re.fullmatch(r'\s*(\d)\s*', t):
        out['semesters_done'] = int(t.strip())
    if re.search(r'\b(plan|prepare|preparation|roadmap|placement|interview)\b', t) or any(
            out[k] is not None for k in REQUIRED):
        out['intent'] = 'plan'
    elif '?' in t or re.match(r'\s*(what|how|why|explain|define|when)\b', t):
        out['intent'] = 'question'
    if out['semesters_done'] is not None and not 0 <= out['semesters_done'] <= 8:
        out['semesters_done'] = None
    return out


def understand(door, message: str, history: list[dict], state: dict, *, model: str | None, fake: bool | None,
               use_cache: bool) -> tuple[dict[str, Any], dict[str, Any]]:
    facts = {'professor_asked_for': state.get('asked'), 'already_known': state.get('slots', {}),
             'recent_turns': [{'who': h['role'], 'text': h['text'][:600]} for h in history[-RECENT:]],
             'latest_message': message}
    call, parsed = door.complete_json(call_type='chat_understand', system=UNDERSTAND_SYSTEM,
                                      user=json.dumps(facts, ensure_ascii=False), schema=Understanding,
                                      model=model, fake=fake, use_cache=use_cache)
    by = 'model'
    if call.fake or parsed is None:
        result, by = rules(message, state.get('asked')), 'rules (model faked)' if call.fake else 'rules (model reply did not fit)'
    else:
        result = parsed.model_dump()
    return result, {'by': by, 'model_reply': call.text[:800], 'call': _call(call), 'sent': facts}


def _call(c) -> dict[str, Any]:
    return {'model': c.model, 'ok': c.ok, 'ms': c.latency_ms, 'input_tokens': c.input_tokens,
            'output_tokens': c.output_tokens, 'cost_usd': c.cost_usd, 'cached': c.cached, 'fake': c.fake,
            'call_id': c.call_id, 'error': c.error}


def _step(trace: list, step: str, label: str, t0: float, detail: dict[str, Any]) -> None:
    trace.append({'step': step, 'label': label, 'ms': round((time.perf_counter() - t0) * 1000, 1), 'detail': detail})


def turn(*, store, door, planner, notes_index, conversation_id: int | None, message: str,
         model: str | None = None, fake: bool | None = None, use_cache: bool = True) -> dict[str, Any]:
    cid = conversation_id or store.new_conversation()
    conv = store.conversation(cid)
    if conv is None:
        raise KeyError(f'No conversation {cid}')
    state: dict[str, Any] = conv['state'] or {}
    history = conv['turns']
    store.add_turn(cid, 'student', message)
    trace: list[dict[str, Any]] = []

    t0 = time.perf_counter()
    got, how = understand(door, message, history, state, model=model, fake=fake, use_cache=use_cache)
    before = dict(state.get('slots', {}))
    slots = dict(before)
    for k in REQUIRED:
        if got.get(k) is not None:
            slots[k] = got[k]
    filled_asked = state.get('asked') is not None and got.get(state['asked']) is not None
    intent = 'plan' if filled_asked or (got['intent'] != 'question' and state.get('pending') == 'plan'
                                        and any(got.get(k) is not None for k in REQUIRED)) else got['intent']
    _step(trace, 'understand', 'Understand the message', t0, {
        **how, 'read': got, 'intent': intent, 'known_before': before, 'known_after': slots,
        'changed': {k: slots[k] for k in REQUIRED if slots.get(k) != before.get(k)}})

    meta: dict[str, Any] = {'intent': intent, 'slots': slots}
    if intent == 'plan':
        missing = [k for k in REQUIRED if slots.get(k) is None]
        if missing:
            t0 = time.perf_counter()
            reply = ASK_FOR[missing[0]]
            state = {'slots': slots, 'pending': 'plan', 'asked': missing[0]}
            _step(trace, 'ask_back', 'Ask for what is missing', t0, {
                'missing': missing, 'asking_for': missing[0], 'written_by': 'code (fixed question)'})
            meta.update({'kind': 'ask_back', 'asking_for': missing[0], 'missing': missing})
        else:
            reply, extra = _plan(planner, door, slots, trace, model=model, fake=fake, use_cache=use_cache)
            meta.update(extra)
            state = {'slots': slots, 'pending': None, 'asked': None}
    elif intent == 'question':
        r = ask(notes_index, door, message, model=model, fake=fake, use_cache=use_cache)
        for t in r['trace']:
            trace.append(t)
        reply = r['answer'] if r['ok'] else f"Sorry, I couldn't answer that just now ({r['error']})."
        meta.update({'kind': 'answer', 'sources': [{k: v for k, v in n.items() if k != 'text'} | {'text': n['text'][:1500]}
                                                    for n in r['sources']],
                     'citations': r['citations'], 'grounded': r['grounded'], 'prompt': r['prompt']})
        state = {**state, 'slots': slots}
    else:
        t0 = time.perf_counter()
        reply = OTHER_REPLY
        _step(trace, 'reply', 'Say what I can do', t0, {'written_by': 'code (fixed reply)'})
        meta['kind'] = 'other'
        state = {**state, 'slots': slots}

    meta['trace'] = trace
    store.set_state(cid, state)
    store.add_turn(cid, 'professor', reply, meta)
    return {'conversation': store.conversation(cid)}


def _plan(planner, door, slots: dict, trace: list, *, model, fake, use_cache) -> tuple[str, dict[str, Any]]:
    t0 = time.perf_counter()
    opts = planner.options()
    programme, n = slots['programme'], int(slots['semesters_done'])
    done = [c for c in opts.get('courses', []) if programme in c['programmes'] and c['semester'] is not None
            and c['semester'] <= n]
    _step(trace, 'mark_done', f'Count semesters 1–{n} as done' if n else 'No semesters done yet', t0, {
        'programme': programme, 'semesters_done': n, 'courses': len(done),
        'course_names': [f"S{c['semester']} {c['name']}" for c in done]})

    t0 = time.perf_counter()
    goal = GOALS[slots['goal']]
    plan = planner.plan(programme=programme, goal=goal, done_courses=[c['id'] for c in done], steps=PLAN_STEPS)
    if not plan.get('ok'):
        _step(trace, 'engine', 'Engine plans', t0, {'error': plan.get('error')})
        return f"I couldn't make the plan: {plan.get('error')}", {'kind': 'error'}
    for st in plan['steps'][:3]:
        st['materials'] = planner.materials([k['id'] for k in st.get('skills', [])])
    _step(trace, 'engine', 'Engine plans', t0, {
        'goal': plan['goal']['name'], 'journey': plan['journey'], 'claimed_topics': plan['claimed_topics'],
        'steps': [f"{s['kind']}: {s.get('topic', {}).get('name')}" for s in plan['steps']], 'timing': plan['timing']})

    t0 = time.perf_counter()
    facts = {'student_said': {'goal': plan['goal']['name'], 'programme': PROGRAMME_NAMES[programme],
                              'semesters_finished': n},
             'courses_counted_done': len(done), 'readiness_now_percent': round(plan['journey']['readiness_now'] * 100),
             'steps': [{'n': s['n'], 'do': s['kind'], 'topic': s.get('topic', {}).get('name'), 'course': s.get('course'),
                        'semester': s.get('semester')} for s in plan['steps']]}
    call = door.complete_text(call_type='chat_plan', system=EXPLAIN_SYSTEM, user=json.dumps(facts, ensure_ascii=False),
                              model=model, fake=fake, use_cache=use_cache)
    _step(trace, 'explain', 'Model tells the plan', t0, {**_call(call), 'sent': facts})
    if call.ok:
        reply = call.text
    else:
        reply = 'Here is your plan:\n' + '\n'.join(f"{s['n']}. {s['kind']}: {s.get('topic', {}).get('name')}"
                                                   for s in plan['steps'])
    return reply, {'kind': 'plan', 'plan': plan, 'done_courses': [c['name'] for c in done]}
