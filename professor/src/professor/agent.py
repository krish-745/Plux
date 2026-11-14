"""The Professor as a Claude-style agent (agreed 2026-11-14): the model reads its context (context.py) and calls
tools; code runs every tool and checks its inputs; the model words the reply; code checks the wording.

Who decides what (engineering skill, "model proposes, code checks"):
- the model: which tool to call, and the words of the reply;
- code: profile values (enums), the plan (engine), checks and grading (guidance.py, checker.py), memory rules
  (memory.py), placement-before-plan, citations and numbers in the reply, and the check question itself, which is
  shown exactly as stored and never sent to the model (past papers never leave the server).

A turn is at most MAX_ROUNDS tool rounds. With the fake model, or if the model fails at any point, the turn falls
back to the code-led flow in chat.py, so the chat always works.
"""
from __future__ import annotations

import json
import time
from typing import Any

from . import context as ctx
from . import memory as mem
from .chat import GOALS, REQUIRED, Turn, _call
from .ask import check_citations

MAX_ROUNDS = 4
TOOL_RESULT_CHARS = 6000

TOOLS: list[dict[str, Any]] = [
    {'type': 'function', 'function': {
        'name': 'update_profile',
        'description': "Save what the student told you about their goal, programme or semesters finished.",
        'parameters': {'type': 'object', 'properties': {
            'goal': {'type': 'string', 'enum': list(GOALS), 'description': 'software or AI engineering roles'},
            'programme': {'type': 'string', 'enum': ['cse', 'aids'], 'description': 'CSE or AI and data science'},
            'semesters_done': {'type': 'integer', 'minimum': 0, 'maximum': 8}}}}},
    {'type': 'function', 'function': {
        'name': 'make_plan',
        'description': "Make the student's plan with the engine from everything they have shown. Needs a complete "
                       "profile and, if they finished a semester, a placement check first.",
        'parameters': {'type': 'object', 'properties': {}}}},
    {'type': 'function', 'function': {
        'name': 'start_check',
        'description': "Test what the student knows. 'placement': a few questions on finished courses, before the "
                       "first plan. 'prove_it': up to 3 questions on the plan's next step. The question is shown to "
                       "the student as is; your turn ends there.",
        'parameters': {'type': 'object', 'properties': {
            'kind': {'type': 'string', 'enum': ['placement', 'prove_it']}}, 'required': ['kind']}}},
    {'type': 'function', 'function': {
        'name': 'search_notes',
        'description': 'Find course notes on a subject. Answer subject questions only from these, citing [N1].',
        'parameters': {'type': 'object', 'properties': {'query': {'type': 'string'}}, 'required': ['query']}}},
    {'type': 'function', 'function': {
        'name': 'remember',
        'description': 'Save one durable fact about the student. Saving an existing name updates it.',
        'parameters': {'type': 'object', 'properties': {
            'type': {'type': 'string', 'enum': list(mem.TYPES)},
            'name': {'type': 'string', 'description': 'short-kebab-case'},
            'description': {'type': 'string', 'description': 'one line, shown in the index'},
            'body': {'type': 'string', 'description': 'the fact in full (one fact)'}},
            'required': ['type', 'name', 'description']}}},
    {'type': 'function', 'function': {
        'name': 'recall',
        'description': 'Read the full text of memories, by id or by a few words.',
        'parameters': {'type': 'object', 'properties': {
            'ids': {'type': 'array', 'items': {'type': 'integer'}}, 'query': {'type': 'string'}}}}},
    {'type': 'function', 'function': {
        'name': 'forget',
        'description': 'Delete a memory that is wrong or that the student asked you to forget.',
        'parameters': {'type': 'object', 'properties': {'id': {'type': 'integer'}}, 'required': ['id']}}},
]


class AgentFailed(Exception):
    pass


class AgentTurn(Turn):
    """A chat turn run by the model with tools. Answers to check questions still go through code (Turn.answer)."""

    def use_agent(self) -> bool:
        fake = self.door.s.llm_fake if self.fake is None else self.fake
        return not fake

    def converse(self, profile: dict, state: dict, history: list[dict], message: str) -> tuple[str, dict]:
        if not self.use_agent():
            return super().converse(profile, state, history, message)
        try:
            return self.agent(profile, state, message)
        except AgentFailed as e:
            self.step('fallback', 'Model unavailable: code-led turn', time.perf_counter(), {'why': str(e)})
            self.meta.pop('agent', None)
            return super().converse(profile, state, history, message)

    # -- the loop --------------------------------------------------------------------------------------------------
    def agent(self, profile: dict, state: dict, message: str) -> tuple[str, dict]:
        self.profile, self.state = profile, dict(state)
        self.used: list[str] = []
        self.plan_facts: dict | None = None
        self.plan_obj: dict | None = None
        self.notes: list[dict] = []
        self.remembered: list[str] = []
        self.forgotten: list[str] = []
        self.final: str | None = None

        conv = self.students.conversation(self.cid)
        conv['turns'] = conv['turns'][:-1]  # the message being answered is added below, once
        t0 = time.perf_counter()
        folded = ctx.compact(self.students, self.door, conv, model=self.model, fake=self.fake)
        if folded:
            self.step('compact', 'Fold older turns into the summary', t0, folded)
        has_placement = any(s['kind'] == 'placement' for s in self.students.sessions(profile['id']))
        if profile.get('semesters_done') and not has_placement:
            self.state['placement_done'] = False
        memories = self.students.memories(profile['id'])
        msgs, about = ctx.messages(profile, memories, conv, self.state, message)
        self.step('context', 'Build the context', time.perf_counter(), {
            **about, 'memory_index': mem.index(memories)})
        self.meta['agent'] = True

        text = ''
        for round_ in range(MAX_ROUNDS + 1):
            t0 = time.perf_counter()
            call, calls = self.door.complete_tools(call_type='turn', messages=msgs, tools=TOOLS, model=self.model,
                                                   fake=self.fake, use_cache=self.use_cache)
            self.step('model', f'Model, round {round_ + 1}', t0, {
                **_call(call), 'said': call.text[:400], 'tool_calls': [{'name': c['name'], 'arguments': c['arguments']}
                                                                       for c in calls]})
            if not call.ok:
                raise AgentFailed(call.error or 'model call failed')
            if not calls:
                text = call.text
                break
            if round_ == MAX_ROUNDS:
                text = ''  # still asking for tools after the cap: code writes the reply below
                self.step('cap', 'Tool rounds capped', time.perf_counter(), {'max_rounds': MAX_ROUNDS})
                break
            msgs.append({'role': 'assistant', 'content': call.text or None, 'tool_calls': [
                {'id': c['id'], 'type': 'function', 'function': {'name': c['name'], 'arguments': c['raw']}}
                for c in calls]})
            for c in calls:
                t0 = time.perf_counter()
                result = self.run_tool(c['name'], c['arguments'])
                self.used.append(c['name'])
                self.step('tool', f"Tool: {c['name']}", t0, {'arguments': c['arguments'], 'result': _brief(result)})
                if self.final is not None:  # a check question: shown as stored, the turn ends here
                    return self.final, self.state
                msgs.append({'role': 'tool', 'tool_call_id': c['id'],
                             'content': json.dumps(result, ensure_ascii=False, default=str)[:TOOL_RESULT_CHARS]})
        return self.finish(text), self.state

    def finish(self, text: str) -> str:
        """Code's checks on the model's reply before the student sees it."""
        t0 = time.perf_counter()
        problems: dict[str, Any] = {}
        if self.plan_facts is not None:
            text = self.checked_wording(text, bool(text.strip()), 'no reply text', self.plan_facts)
            text += self.next_hint(self.plan_obj)
        if self.notes:
            cites = check_citations(text, self.notes)
            problems['citations'] = cites
            self.meta.update({'kind': 'answer', 'sources': self.notes, 'citations': cites, 'grounded': True})
        if not text.strip():
            text = ("Sorry, I lost my thread there. Tell me what you'd like: a plan, a check of what you know, "
                    'or a question about a subject.')
            problems['empty'] = True
        notes = [f'I\'ll remember: {d}.' for d in self.remembered] + [f'Forgotten: {d}.' for d in self.forgotten]
        if notes:
            text = text.rstrip() + '\n\n' + ' '.join(notes)
        self.meta.setdefault('kind', 'plan' if self.plan_facts else 'agent')
        self.meta['tools_used'] = self.used
        self.step('check_reply', 'Check the reply', t0, {'problems': problems, 'tools_used': self.used})
        return text

    # -- tools: code runs and checks each one ------------------------------------------------------------------------
    def run_tool(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if '_unparsed' in args:
            return {'error': 'arguments were not valid JSON'}
        fn = getattr(self, f'tool_{name}', None)
        if fn is None:
            return {'error': f'no tool {name}'}
        try:
            return fn(**args)
        except TypeError as e:
            return {'error': f'bad arguments: {e}'}

    def _missing(self) -> list[str]:
        slots = self.state.get('slots', {})
        return [k for k in REQUIRED if slots.get(k) is None]

    def tool_update_profile(self, goal: str | None = None, programme: str | None = None,
                            semesters_done: int | None = None) -> dict[str, Any]:
        new = {}
        if goal is not None:
            if goal not in GOALS:
                return {'error': f'goal must be one of {list(GOALS)}'}
            new['goal'] = goal
        if programme is not None:
            if programme not in ('cse', 'aids'):
                return {'error': "programme must be 'cse' or 'aids'"}
            new['programme'] = programme
        if semesters_done is not None:
            if not isinstance(semesters_done, int) or not 0 <= semesters_done <= 8:
                return {'error': 'semesters_done must be 0 to 8'}
            new['semesters_done'] = semesters_done
        before = dict(self.state.get('slots', {}))
        slots = {**before, **new}
        changed = {k: v for k, v in slots.items() if before.get(k) != v}
        self.state = {**self.state, 'slots': slots, 'pending': 'plan', 'asked': None}
        if changed:
            self.profile = self.save_profile(self.profile, slots, changed)
        missing = self._missing()
        if self.profile.get('semesters_done') and not any(
                s['kind'] == 'placement' for s in self.students.sessions(self.profile['id'])):
            self.state['placement_done'] = False
        self.meta['slots'] = slots
        return {'saved': changed, 'missing_for_plan': missing,
                'placement_needed': self.state.get('placement_done') is False}

    def tool_make_plan(self) -> dict[str, Any]:
        missing = self._missing()
        if missing:
            return {'error': 'profile incomplete', 'missing': missing, 'do': 'ask the student for ONE of these'}
        if self.profile.get('semesters_done') and not any(
                s['kind'] == 'placement' for s in self.students.sessions(self.profile['id'])):
            return {'error': 'placement check first', 'do': "call start_check with kind 'placement'"}
        plan, facts, error = self.make_plan(self.profile)
        if plan is None:
            return {'error': error}
        self.plan_obj, self.plan_facts = plan, facts
        return {'readiness_percent': facts['readiness_now_percent'], 'steps': facts['steps'],
                'note': 'step 1 is what to do now; later steps are the order if each goes well'}

    def tool_start_check(self, kind: str) -> dict[str, Any]:
        if self._missing():
            return {'error': 'profile incomplete', 'missing': self._missing()}
        if kind == 'placement':
            if any(s['kind'] == 'placement' for s in self.students.sessions(self.profile['id'])):
                return {'error': 'placement already done; use prove_it or make_plan'}
            started = self.start_placement(self.profile, self.state)
            if started is None:
                return {'error': 'no checkable questions for the finished courses; make_plan instead'}
            self.final, self.state = started
            self.state.pop('placement_done', None)
            return {'started': 'placement'}
        if kind == 'prove_it':
            text, state = self.start_check(self.profile, self.state)
            if state.get('mode'):
                self.final, self.state = text, state
                return {'started': 'prove_it'}
            return {'error': text}
        return {'error': "kind must be 'placement' or 'prove_it'"}

    def tool_search_notes(self, query: str) -> dict[str, Any]:
        found = self.notes_index.search(query, k=4)
        start = len(self.notes)
        for i, n in enumerate(found['notes']):
            self.notes.append({**n, 'ref': f'N{start + i + 1}', 'text': n['text'][:1500]})
        return {'notes': [{'ref': n['ref'], 'name': n['name'], 'course': n['course'], 'text': n['text']}
                          for n in self.notes[start:]],
                'searched_for': found['words'],
                'note': 'answer only from these and cite them; if none fit, say the notes do not cover it'}

    def tool_remember(self, type: str, name: str, description: str, body: str = '') -> dict[str, Any]:  # noqa: A002
        clean, why = mem.check(type, name, description, body)
        if clean is None:
            return {'saved': False, 'refused': why}
        existing = {m['name'] for m in self.students.memories(self.profile['id'])}
        if clean['name'] not in existing and len(existing) >= mem.MAX_MEMORIES:
            return {'saved': False, 'refused': f'already {mem.MAX_MEMORIES} memories: update or forget one first'}
        row, created = self.students.save_memory(self.profile['id'], clean['type'], clean['name'],
                                                 clean['description'], clean['body'], 'professor')
        self.remembered.append(clean['description'].rstrip('.'))
        return {'saved': True, 'id': row['id'], 'created': created}

    def tool_recall(self, ids: list[int] | None = None, query: str = '') -> dict[str, Any]:
        return {'memories': mem.recall(self.students.memories(self.profile['id']), query, ids)}

    def tool_forget(self, id: int) -> dict[str, Any]:  # noqa: A002
        m = self.students.memory(int(id))
        if m is None or m['student_id'] != self.profile['id']:
            return {'error': 'no such memory for this student'}
        self.students.delete_memory(m['id'])
        self.forgotten.append(m['description'].rstrip('.'))
        return {'deleted': m['id']}


def _brief(result: dict[str, Any]) -> dict[str, Any]:
    """A tool result short enough for the trace."""
    out = {}
    for k, v in result.items():
        if k == 'notes':
            out[k] = [{'ref': n['ref'], 'name': n['name']} for n in v]
        elif k == 'steps':
            out[k] = [f"{s['do']}: {s['topic']}" for s in v]
        else:
            out[k] = v
    return out


def agent_turn(*, students, door, planner, notes_index, guide, conversation_id: int | None, message: str,
               model: str | None = None, fake: bool | None = None, use_cache: bool = True) -> dict[str, Any]:
    return AgentTurn(students=students, door=door, planner=planner, notes_index=notes_index, guide=guide,
                     model=model, fake=fake, use_cache=use_cache).run(conversation_id, message)
