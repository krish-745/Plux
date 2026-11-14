"""The Professor's chat turn (lab version): guidance only. Every conversation is one test student.

During a check (placement or prove-it) each message is an answer, checked by code and saved as evidence; "skip"
stops the check. Otherwise:
1. Understand. The model fills a small form (intent, goal, programme, semesters finished) from the latest message
   and the conversation so far; only what the student said. If the model is faked or its reply doesn't fit,
   keyword rules fill it, and the trace says which.
2. Save what changed to the student's profile (finished semesters become finished courses).
3. Decide:
   - plan, something missing  -> ask for the first missing thing (a fixed question, written by code);
   - plan, complete           -> placement check first if they finished a semester and haven't had one;
                                 otherwise plan from saved evidence, save the plan, the model tells it;
   - check ("test me")        -> a prove-it on the plan's first step (the engine's test_out);
   - question                 -> answered from the notes (ask.py);
   - anything else            -> a short fixed reply.
Every turn is saved with its trace.
"""
from __future__ import annotations

import json
import re
import time
from typing import Any, Literal

from pydantic import BaseModel, Field

from .ask import ask
from .guidance import render_question

GOALS = {'software_engineer': 'goal_software_engineer', 'ai_engineer': 'goal_ai_engineer'}
GOAL_SLOT = {v: k for k, v in GOALS.items()}
PROGRAMME_NAMES = {'cse': 'CSE', 'aids': 'AI and data science'}
REQUIRED = ('goal', 'programme', 'semesters_done')
ASK_FOR = {
    'goal': 'What kind of role are you preparing for: software engineering or AI engineering?',
    'programme': 'Which programme are you in: CSE or AI and data science?',
    'semesters_done': 'How many semesters have you finished so far (0 to 8)?',
}
OTHER_REPLY = ('I can make you a study plan for a role (software or AI engineering), check what you already know, '
               'or answer a question from your course notes. What would you like?')
PLAN_STEPS = 8
RECENT = 8
SKIP = re.compile(r'^\s*(skip|stop|later|quit|exit|cancel|no more|enough)\b', re.I)


class Understanding(BaseModel):
    intent: Literal['plan', 'check', 'question', 'other']
    goal: Literal['software_engineer', 'ai_engineer'] | None = None
    programme: Literal['cse', 'aids'] | None = None
    semesters_done: int | None = Field(default=None, ge=0, le=8)


UNDERSTAND_SYSTEM = (
    "You read a college student's latest chat message to Funda's Professor and fill a small form. Fill a field "
    "only from what the student actually said in this conversation; otherwise null. Never guess.\n"
    "- intent: 'plan' if they want a study or preparation plan or their next step, or are answering a question the "
    "Professor asked about their plan; 'check' if they want to be tested now ('test me', 'start', 'I'm ready'); "
    "'question' if they ask about a subject or concept; 'other' otherwise.\n"
    "- goal: 'software_engineer' for software, SDE, developer or backend roles; 'ai_engineer' for AI, ML or data "
    "science roles.\n"
    "- programme: 'cse' for computer science (and engineering); 'aids' for AI and data science.\n"
    "- semesters_done: how many semesters they have finished (0 to 8). 'In third year' means 4; 'in 3rd sem' means 2."
)

EXPLAIN_SYSTEM = (
    "You are Funda's Professor. Tell the student their plan in plain, warm words, in under 160 words. Use only the "
    "facts in the JSON: what they told you, what the checks showed, and the steps in order (test_out = they "
    "finished the course, so a quick check proves it; learn = new; practise = not at the bar yet; unblock = a "
    "prerequisite they are stuck on). Step 1 is what to do now; later steps are the order if each goes well. Do not "
    "add topics, numbers or advice that are not in the facts."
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
    if re.search(r'\b(test me|quiz me|check me|i\'?m ready|ready|start|begin|let\'?s go)\b', t) and not re.search(
            r'\bplan\b', t):
        out['intent'] = 'check'
    elif re.search(r'\b(plan|prepare|preparation|roadmap|placement|interview|next step|what next|what\'?s next)\b', t) \
            or any(out[k] is not None for k in REQUIRED):
        out['intent'] = 'plan'
    elif '?' in t or re.match(r'\s*(what|how|why|explain|define|when)\b', t):
        out['intent'] = 'question'
    if out['semesters_done'] is not None and not 0 <= out['semesters_done'] <= 8:
        out['semesters_done'] = None
    return out


def clear_without_model(message: str, state: dict) -> dict[str, Any] | None:
    """Short messages the rules read for certain: the answer to what was just asked ("cse", "5", "AI roles"),
    or a bare command ("test me", "plan", "what next"). These skip the model call. Anything longer goes to it."""
    if len(message.split()) > 4:
        return None
    r = rules(message, state.get('asked'))
    asked = state.get('asked')
    if asked and r.get(asked) is not None and r['intent'] == 'plan':
        return r
    if r['intent'] == 'check' and not any(r[k] is not None for k in REQUIRED):
        return r
    if re.fullmatch(r"\s*(plan|my plan|next|what next|what'?s next|next step)\s*[?.!]*\s*", message.lower()):
        return {**r, 'intent': 'plan'}
    return None


def understand(door, message: str, history: list[dict], state: dict, *, model: str | None, fake: bool | None,
               use_cache: bool) -> tuple[dict[str, Any], dict[str, Any]]:
    sure = clear_without_model(message, state)
    if sure is not None:
        return sure, {'by': 'rules (a clear short reply, so no model call)', 'model_reply': '', 'call': {},
                      'sent': None}
    facts = {'professor_asked_for': state.get('asked'), 'already_known': state.get('slots', {}),
             'recent_turns': [{'who': h['role'], 'text': h['text'][:600]} for h in history[-RECENT:]],
             'latest_message': message}
    call, parsed = door.complete_json(call_type='chat_understand', system=UNDERSTAND_SYSTEM,
                                      user=json.dumps(facts, ensure_ascii=False), schema=Understanding,
                                      model=model, fake=fake, use_cache=use_cache)
    if call.fake or parsed is None:
        result = rules(message, state.get('asked'))
        by = ('rules (model faked)' if call.fake else f'rules (model failed: {call.error})' if not call.ok
              else 'rules (model reply did not fit)')
    else:
        result, by = parsed.model_dump(), 'model'
    return result, {'by': by, 'model_reply': call.text[:800], 'call': _call(call), 'sent': facts}


NUMBER = re.compile(r'(?<![\w.])\d+(?:\.\d+)?(?![\w.])')


def check_plan_text(text: str, facts: dict[str, Any]) -> list[str]:
    """What is wrong with the model's wording of the plan, by code: it must name step 1's topic, and every number
    it uses must come from the facts (step numbers, semesters, readiness, numbers inside names)."""
    problems = []
    steps = facts.get('steps') or []
    if steps and steps[0].get('topic') and steps[0]['topic'].lower() not in (text or '').lower():
        problems.append(f"does not name step 1 ({steps[0]['topic']})")
    allowed = set(NUMBER.findall(json.dumps(facts, ensure_ascii=False)))
    allowed |= {str(i) for i in range(len(steps) + 1)}
    extra = sorted({n for n in NUMBER.findall(text or '') if n not in allowed})
    if extra:
        problems.append('uses numbers not in the facts: ' + ', '.join(extra[:5]))
    return problems


def plan_text_by_code(facts: dict[str, Any]) -> str:
    """The plan in plain words without the model: used when the model fails or its wording does not check out."""
    steps = facts['steps']
    verb = {'test_out': 'Prove you know', 'learn': 'Learn', 'practise': 'Practise', 'unblock': 'Go back to',
            'review': 'Review'}
    lines = [f"You're {facts['readiness_now_percent']}% ready for {facts['student_said']['goal']}."]
    if steps:
        s0 = steps[0]
        lines.append(f"Now: {verb.get(s0['do'], s0['do'])} {s0['topic']}" + (f" ({s0['course']})." if s0.get('course') else '.'))
        if len(steps) > 1:
            lines.append('If that goes well, then: ' + '; '.join(
                f"{verb.get(s['do'], s['do']).lower()} {s['topic']}" for s in steps[1:]) + '.')
    return '\n'.join(lines)


def _call(c) -> dict[str, Any]:
    return {'model': c.model, 'ok': c.ok, 'ms': c.latency_ms, 'input_tokens': c.input_tokens,
            'output_tokens': c.output_tokens, 'cost_usd': c.cost_usd, 'cached': c.cached, 'fake': c.fake,
            'call_id': c.call_id, 'error': c.error}


class Turn:
    """One student message in, one Professor reply out. Holds the services and the trace for this turn."""

    def __init__(self, *, students, door, planner, notes_index, guide, model=None, fake=None, use_cache=True):
        self.students, self.door, self.planner = students, door, planner
        self.notes_index, self.guide = notes_index, guide
        self.model, self.fake, self.use_cache = model, fake, use_cache
        self.trace: list[dict[str, Any]] = []
        self.meta: dict[str, Any] = {}

    def step(self, step: str, label: str, t0: float, detail: dict[str, Any]) -> None:
        self.trace.append({'step': step, 'label': label, 'ms': round((time.perf_counter() - t0) * 1000, 1),
                           'detail': detail})

    # -- entry -----------------------------------------------------------------------------------------------------
    def run(self, conversation_id: int | None, message: str) -> dict[str, Any]:
        if conversation_id is None:
            profile = self.students.create_profile()
            cid = self.students.new_conversation(profile['id'])
            state: dict[str, Any] = {'student_id': profile['id']}
            history: list[dict] = []
        else:
            conv = self.students.conversation(conversation_id)
            if conv is None:
                raise KeyError(f'No conversation {conversation_id}')
            cid, state, history = conv['id'], conv['state'] or {}, conv['turns']
            profile = self.students.profile(state['student_id'])
        self.students.add_turn(cid, 'student', message)
        self.cid = cid

        if state.get('mode') in ('placement', 'test_out') and state.get('attempt_id'):
            reply, state = self.answer(profile, state, message)
        else:
            reply, state = self.converse(profile, state, history, message)

        self.meta['trace'] = self.trace
        self.meta['student_id'] = profile['id']
        self.students.set_state(cid, state)
        self.students.add_turn(cid, 'professor', reply, self.meta)
        return {'conversation': self.students.conversation(cid)}

    # -- a message that is an answer -------------------------------------------------------------------------------
    def answer(self, profile: dict, state: dict, message: str) -> tuple[str, dict]:
        session = self.students.session(state['session_id'])
        if SKIP.match(message):
            t0 = time.perf_counter()
            result = self.guide.finish(profile, session, status='stopped')
            self.step('stop_check', 'Stop the check', t0, {'session_id': session['id'], 'result': result})
            state = {**state, 'mode': None, 'session_id': None, 'attempt_id': None}
            self.meta.update({'kind': 'check_stopped', 'session': {'id': session['id'], 'kind': session['kind'],
                                                                   'result': result}})
            text, state = self.plan(profile, state, lead=f'Stopped the check after {result["asked"]} answers.')
            return text, state
        t0 = time.perf_counter()
        res = self.guide.answer(profile, session, state['attempt_id'], message)
        v = res['verdict']
        self.step('check_answer', 'Check the answer', t0, {
            'question_id': res['question']['id'], 'format': res['question']['format'],
            'source': res['question']['source'], **v, 'key': res['key_text']})
        feedback = ('Right.' if v['correct'] else f"Not quite: the answer is {res['key_text']}." if v['correct'] is False
                    else 'Noted (this one could not be checked).')
        self.meta.update({'kind': 'checked', 'verdict': v, 'session': {'id': session['id'], 'kind': session['kind']}})
        if res['next']:
            q = res['next']
            self.meta['question'] = q
            return f'{feedback}\n\n{render_question(q)}', {**state, 'attempt_id': q['attempt_id']}
        fin = res['finished']
        self.step('finish_check', 'Finish the check', time.perf_counter(), fin)
        self.meta['session']['result'] = fin
        state = {**state, 'mode': None, 'session_id': None, 'attempt_id': None}
        lead = self._summary(profile, session['kind'], fin)
        return self.plan(profile, state, lead=f'{feedback}\n\n{lead}')

    def _summary(self, profile: dict, kind: str, fin: dict) -> str:
        _, data, cmap = self.planner.context(profile['programme'], profile['goal_id'])
        name = lambda t: cmap.cards[t].name if t in cmap.cards else t  # noqa: E731
        if kind == 'placement':
            s = f"Placement done: {len(fin['right'])} of {fin['asked']} right."
            if fin.get('topics_proven_by_course'):
                s += (f" You got everything right in {len(fin['courses_passed'])} course(s), so "
                      f"{len(fin['topics_proven_by_course'])} more topics from them count as known.")
            if fin['wrong']:
                s += ' To work on: ' + ', '.join(name(t) for t in fin['wrong']) + '.'
            return s
        topic = name(fin['right'][0] if fin['right'] else fin['wrong'][0]) if fin['asked'] else 'this topic'
        return (f'Proven: {topic}.' if fin.get('proven') else
                f'{topic} is not proven yet, so it stays in your plan.' if fin['asked'] else 'No questions left for this topic.')

    # -- any other message -----------------------------------------------------------------------------------------
    def converse(self, profile: dict, state: dict, history: list[dict], message: str) -> tuple[str, dict]:
        t0 = time.perf_counter()
        got, how = understand(self.door, message, history, state, model=self.model, fake=self.fake,
                              use_cache=self.use_cache)
        before = dict(state.get('slots', {}))
        slots = dict(before)
        for k in REQUIRED:
            if got.get(k) is not None:
                slots[k] = got[k]
        filled_asked = state.get('asked') is not None and got.get(state['asked']) is not None
        intent = got['intent']
        if filled_asked or (intent not in ('question', 'check') and state.get('pending') == 'plan'
                            and any(got.get(k) is not None for k in REQUIRED)):
            intent = 'plan'
        changed = {k: slots[k] for k in REQUIRED if slots.get(k) != before.get(k)}
        self.step('understand', 'Understand the message', t0, {
            **how, 'read': got, 'intent': intent, 'known_before': before, 'known_after': slots, 'changed': changed})
        self.meta.update({'intent': intent, 'slots': slots})
        state = {**state, 'slots': slots}
        if changed:
            profile = self.save_profile(profile, slots, changed)

        if intent == 'plan':
            missing = [k for k in REQUIRED if slots.get(k) is None]
            if missing:
                t0 = time.perf_counter()
                self.step('ask_back', 'Ask for what is missing', t0, {
                    'missing': missing, 'asking_for': missing[0], 'written_by': 'code (fixed question)'})
                self.meta.update({'kind': 'ask_back', 'asking_for': missing[0], 'missing': missing})
                return ASK_FOR[missing[0]], {**state, 'pending': 'plan', 'asked': missing[0]}
            state = {**state, 'pending': None, 'asked': None}
            if profile['semesters_done'] and not any(s['kind'] == 'placement' for s in
                                                     self.students.sessions(profile['id'])):
                started = self.start_placement(profile, state)
                if started:
                    return started
            return self.plan(profile, state)
        if intent == 'check':
            return self.start_check(profile, state)
        if intent == 'question':
            r = ask(self.notes_index, self.door, message, model=self.model, fake=self.fake, use_cache=self.use_cache)
            self.trace.extend(r['trace'])
            self.meta.update({'kind': 'answer', 'citations': r['citations'], 'grounded': r['grounded'],
                              'sources': [{**n, 'text': n['text'][:1500]} for n in r['sources']]})
            return (r['answer'] if r['ok'] else f"Sorry, I couldn't answer that just now ({r['error']})."), state
        t0 = time.perf_counter()
        self.step('reply', 'Say what I can do', t0, {'written_by': 'code (fixed reply)'})
        self.meta['kind'] = 'other'
        return OTHER_REPLY, state

    def save_profile(self, profile: dict, slots: dict, changed: dict) -> dict:
        t0 = time.perf_counter()
        fields = {}
        if 'programme' in changed:
            fields['programme'] = slots['programme']
        if 'goal' in changed:
            fields['goal_id'] = GOALS[slots['goal']]
        if 'semesters_done' in changed:
            fields['semesters_done'] = slots['semesters_done']
        profile = self.students.update_profile(profile['id'], **fields)
        courses: list[str] = []
        if profile['programme'] and profile['semesters_done'] is not None and (
                'semesters_done' in changed or 'programme' in changed):
            opts = self.planner.options()
            courses = [c['id'] for c in opts.get('courses', []) if profile['programme'] in c['programmes']
                       and c['semester'] is not None and c['semester'] <= profile['semesters_done']]
            self.students.set_courses_done(profile['id'], courses, 'from_semesters')
        self.step('save_profile', 'Save the student', t0, {
            'student_id': profile['id'], 'saved': fields, 'courses_done_from_semesters': len(courses)})
        return profile

    # -- checks ----------------------------------------------------------------------------------------------------
    def start_placement(self, profile: dict, state: dict) -> tuple[str, dict] | None:
        t0 = time.perf_counter()
        courses = self.students.courses_done(profile['id'])
        topics = self.guide.placement_topics(profile, courses)
        if not topics:
            self.step('placement', 'Placement check', t0, {'skipped': 'no checkable questions for the finished courses'})
            return None
        session, q = self.guide.start(profile, 'placement', topics)
        _, _, cmap = self.planner.context(profile['programme'], profile['goal_id'])
        self.step('placement', 'Start the placement check', t0, {
            'session_id': session['id'], 'topics': [cmap.cards[t].name for t in topics],
            'rule': 'goal topics from finished courses, core first, at most 2 per course and 10 in all'})
        self.meta.update({'kind': 'question', 'question': q, 'session': {'id': session['id'], 'kind': 'placement'}})
        intro = (f"Before your plan: {len(topics)} quick questions from courses you've finished, so I know what you "
                 'already know. A right answer counts that topic as known.')
        return f'{intro}\n\n{render_question(q)}', {**state, 'mode': 'placement', 'session_id': session['id'],
                                                    'attempt_id': q['attempt_id']}

    def start_check(self, profile: dict, state: dict) -> tuple[str, dict]:
        missing = [k for k in REQUIRED if state.get('slots', {}).get(k) is None]
        if missing:
            self.meta.update({'kind': 'ask_back', 'asking_for': missing[0], 'missing': missing})
            self.step('ask_back', 'Ask for what is missing', time.perf_counter(), {'missing': missing})
            return ('First I need to know you. ' + ASK_FOR[missing[0]],
                    {**state, 'pending': 'plan', 'asked': missing[0]})
        t0 = time.perf_counter()
        plan = self.planner.plan(programme=profile['programme'], goal=profile['goal_id'],
                                 done_courses=self.students.courses_done(profile['id']),
                                 evidence_rows=self.students.evidence(profile['id']), steps=PLAN_STEPS)
        steps = [s for s in (plan['steps'] if plan.get('ok') else []) if s['kind'] != 'none' and s.get('topic')]
        if not steps:
            self.step('prove_it', 'Prove it', t0, {'nothing_to_check': True})
            self.meta['kind'] = 'other'
            return 'Nothing to check right now: everything your goal needs is proven.', state
        # Check the first plan step that has checkable questions; say which steps had none (a gap in the bank).
        skipped, st = [], None
        for s in steps:
            if self.guide.has_questions(profile, s['topic']['id']):
                st = s
                break
            skipped.append(s['topic']['name'])
        if st is None:
            self.step('prove_it', 'Prove it', t0, {'no_questions_for': skipped})
            self.meta['kind'] = 'other'
            return ("I have no checkable questions yet for your next steps (" + ', '.join(skipped) +
                    '). Study them from your notes; I can check the ones after them later.'), state
        session, q = self.guide.start(profile, 'test_out', [st['topic']['id']])
        self.step('prove_it', 'Start a prove-it check', t0, {
            'session_id': session['id'], 'topic': st['topic']['name'], 'step_kind': st['kind'], 'step_n': st['n'],
            'skipped_no_questions': skipped,
            'rule': "the engine's test_out: up to 3 questions of rising difficulty, stops at the first miss"})
        self.meta.update({'kind': 'question', 'question': q, 'session': {'id': session['id'], 'kind': 'test_out'}})
        lead = (f"I have no questions yet for {', '.join(skipped)}, so let's check step {st['n']}, "
                f"{st['topic']['name']}" if skipped else f"Let's check {st['topic']['name']}")
        return (f"{lead}: up to 3 questions, each a little harder.\n\n{render_question(q)}",
                {**state, 'mode': 'test_out', 'session_id': session['id'], 'attempt_id': q['attempt_id']})

    # -- the plan --------------------------------------------------------------------------------------------------
    def make_plan(self, profile: dict, lead: str = '') -> tuple[dict | None, dict | None, str | None]:
        """The engine's plan from saved evidence, saved to plan history. Returns (plan, facts for wording, error)."""
        t0 = time.perf_counter()
        courses = self.students.courses_done(profile['id'])
        evidence = self.students.evidence(profile['id'])
        plan = self.planner.plan(programme=profile['programme'], goal=profile['goal_id'], done_courses=courses,
                                 evidence_rows=evidence, steps=PLAN_STEPS, minutes=profile['minutes_per_session'])
        if not plan.get('ok'):
            self.step('engine', 'Engine plans', t0, {'error': plan.get('error')})
            return None, None, plan.get('error')
        for st in plan['steps'][:3]:
            st['materials'] = self.planner.materials([k['id'] for k in st.get('skills', [])])
        saved = self.students.save_plan(profile['id'], profile['goal_id'], plan['journey']['readiness_now'],
                                        [{k: s.get(k) for k in ('n', 'kind', 'reason', 'topic', 'course', 'semester',
                                                                'weight', 'preview')} for s in plan['steps']],
                                        plan['graph_loaded_at'])
        plan['plan_id'] = saved['id']
        self.step('engine', 'Engine plans from saved evidence', t0, {
            'goal': plan['goal']['name'], 'journey': plan['journey'], 'courses_done': len(courses),
            'evidence_rows': len(evidence), 'evidence_used': plan['evidence_used'], 'plan_id': saved['id'],
            'steps': [f"{s['kind']}: {s.get('topic', {}).get('name')}" for s in plan['steps']], 'timing': plan['timing']})
        facts = {'student_said': {'goal': plan['goal']['name'], 'programme': PROGRAMME_NAMES[profile['programme']],
                                  'semesters_finished': profile['semesters_done']},
                 'checks_so_far': lead or None,
                 'readiness_now_percent': round(plan['journey']['readiness_now'] * 100),
                 'steps': [{'n': s['n'], 'do': s['kind'], 'topic': s.get('topic', {}).get('name'),
                            'course': s.get('course'), 'semester': s.get('semester')} for s in plan['steps']]}
        self.meta.update({'kind': 'plan', 'plan': plan, 'plan_id': saved['id']})
        return plan, facts, None

    def checked_wording(self, text: str, ok: bool, error: str | None, facts: dict) -> str:
        """The model's wording if it checks out against the plan's facts, else the code-written plan."""
        t0 = time.perf_counter()
        problems = check_plan_text(text, facts) if ok else [f'model failed: {error}']
        body = text if ok and not problems else plan_text_by_code(facts)
        self.step('check_text', 'Check the wording against the plan', t0, {
            'problems': problems, 'shown': 'model' if ok and not problems else 'code (fallback)'})
        return body

    @staticmethod
    def next_hint(plan: dict) -> str:
        first = plan['steps'][0]
        return ('\n\nSay "test me" to check step 1 now.' if first['kind'] in ('test_out', 'practise', 'unblock', 'review')
                else '\n\nWhen you have studied step 1, say "test me".' if first['kind'] == 'learn' else '')

    def plan(self, profile: dict, state: dict, lead: str = '') -> tuple[str, dict]:
        plan, facts, error = self.make_plan(profile, lead)
        if plan is None:
            self.meta['kind'] = 'error'
            return f"{lead}\n\nI couldn't make the plan: {error}".strip(), state
        t0 = time.perf_counter()
        call = self.door.complete_text(call_type='chat_plan', system=EXPLAIN_SYSTEM,
                                       user=json.dumps(facts, ensure_ascii=False), model=self.model, fake=self.fake,
                                       use_cache=self.use_cache)
        self.step('explain', 'Model tells the plan', t0, {**_call(call), 'sent': facts})
        body = self.checked_wording(call.text, call.ok, call.error, facts)
        return (f'{lead}\n\n{body}' if lead else body) + self.next_hint(plan), state

def turn(*, students, door, planner, notes_index, guide, conversation_id: int | None, message: str,
         model: str | None = None, fake: bool | None = None, use_cache: bool = True) -> dict[str, Any]:
    return Turn(students=students, door=door, planner=planner, notes_index=notes_index, guide=guide, model=model,
                fake=fake, use_cache=use_cache).run(conversation_id, message)
