"""Guidance: the placement check and prove-it checks, asked in the chat and checked, saved as student evidence.

Questions come from the graph's bank and are only ones code can check (checker.checkable): objective questions with
a clean answer key. The engine's `diagnose` picks each question (its Elo pick for placement, rising difficulty for
a prove-it) and decides when a prove-it stops; this module only feeds it and records what happened.

Placement (agreed 2026-11-14):
- topics: the goal's topics taught in finished courses, core first, at most 2 per course and 10 in all;
- one question per topic, never one the student has seen;
- a right answer proves that topic (lenient; see plan.py); if every asked topic of a course is right, the
  course's other goal topics count as proven too ('placement_course' evidence); a miss leaves the topic to the plan.
Prove-it: the engine's test_out mode on one topic: up to 3 questions of rising difficulty, stops at the first miss.
"""
from __future__ import annotations

import threading
from typing import Any

from .checker import check, checkable

PER_COURSE = 2
MAX_PLACEMENT = 10
WEIGHT_RANK = {'core': 0, 'support': 1, 'stretch': 2}
LETTERS = 'ABCDEFGH'


class Guide:
    def __init__(self, graph, planner, students, door):
        self.graph, self.planner, self.students, self.door = graph, planner, students, door
        self._bank: dict[str, dict[str, Any]] | None = None
        self._bank_key: str | None = None
        self._lock = threading.Lock()

    # -- the question bank ------------------------------------------------------------------------------------------
    def bank(self) -> dict[str, dict[str, Any]]:
        key = getattr(self.graph, 'loaded_at', '')
        with self._lock:
            if self._bank is None or self._bank_key != key:
                rows = self.graph._rows(
                    "SELECT q.id, q.format, q.source, q.difficulty, a.answer, a.options "
                    "FROM kg_questions q JOIN kg_answers a ON a.question_id = q.id WHERE q.kind = 'question'")
                bank = {}
                for qid, fmt, src, diff, ans, opts in rows:
                    q = {'id': qid, 'format': fmt, 'source': src, 'difficulty': diff, 'answer': ans,
                         'options': list(opts) if opts else None, 'tests': {}}
                    if checkable(q):
                        bank[qid] = q
                for qid, skill, w in self.graph._rows("SELECT src, dst, coalesce(w, 1) FROM kg_edges WHERE type = 'tests'"):
                    if qid in bank:
                        bank[qid]['tests'][skill] = float(w)
                self._bank = {k: v for k, v in bank.items() if v['tests']}
                self._bank_key = key
            return self._bank

    def items_for(self, card, types, exclude: set[str], keep: set[str] = frozenset()) -> dict[str, Any]:
        """The card's checkable questions as engine Items. Questions written from our notes ('derived') come first:
        their text and options are clean, while past-paper text often carries scan noise. Past papers are used only
        when a topic has no note-based question left. `keep` are ids that must stay (already asked this session)."""
        mine = [q for q in self.bank().values() if set(q['tests']) & card.leaves]
        fresh = [q for q in mine if q['id'] not in exclude]
        derived = [q for q in fresh if q['source'] == 'derived']
        pick = {q['id'] for q in (derived or fresh)} | {q['id'] for q in mine if q['id'] in keep}
        out = {}
        for q in mine:
            if q['id'] in pick:
                d = q['difficulty'] if q['difficulty'] is not None else 5
                out[q['id']] = types.Item(id=q['id'], tests=q['tests'], difficulty=(d - 5.5) / 2)
        return out

    def question(self, qid: str) -> dict[str, Any]:
        q = dict(self.bank()[qid])
        rows = self.graph._rows("SELECT q.question_text, st.question_text FROM kg_questions q "
                                "LEFT JOIN kg_questions st ON st.id = q.stem_id WHERE q.id = %s", (qid,))
        q['text'], q['stem'] = rows[0] if rows else ('', None)
        return q

    def has_questions(self, profile: dict, topic_id: str) -> bool:
        mods, _, cmap = self.planner.context(profile['programme'], profile['goal_id'])
        card = cmap.cards.get(topic_id)
        return card is not None and bool(self.items_for(card, mods[2], self.students.seen_questions(profile['id'])))

    # -- choosing ---------------------------------------------------------------------------------------------------
    def placement_topics(self, profile: dict, courses_done: list[str]) -> list[str]:
        mods, data, cmap = self.planner.context(profile['programme'], profile['goal_id'])
        types, seen, done = mods[2], self.students.seen_questions(profile['id']), set(courses_done)
        rows = [(WEIGHT_RANK[m.weight], m.order, card.id) for card, m in cmap.journey(profile['goal_id'])
                if data.topic_course.get(card.id) in done]
        picked, per_course = [], {}
        for _, _, tid in sorted(rows):
            course = data.topic_course[tid]
            if per_course.get(course, 0) >= PER_COURSE:
                continue
            if not self.items_for(cmap.cards[tid], types, seen):
                continue
            picked.append(tid)
            per_course[course] = per_course.get(course, 0) + 1
            if len(picked) >= MAX_PLACEMENT:
                break
        return picked

    def _next(self, profile: dict, session: dict) -> tuple[str | None, str | None, Any]:
        """(topic, question id, diagnosis) for the session's next question, or (None, None, diagnosis) to stop."""
        mods, data, cmap = self.planner.context(profile['programme'], profile['goal_id'])
        cards_mod, _, types = mods
        from engine.diagnose import diagnose  # the engine's own picker (Elo for placement, rising for test_out)
        attempts = self.students.attempts(session_id=session['id'])
        seen = self.students.seen_questions(profile['id'])
        if session['kind'] == 'placement':
            asked_topics = {a['topic_id'] for a in attempts}
            for tid in session['topic_ids']:
                if tid in asked_topics:
                    continue
                card = cmap.cards[tid]
                d = diagnose(card, [], self.items_for(card, types, seen), 'placement')
                if d.next_item:
                    return tid, d.next_item, d
            return None, None, None
        tid = session['topic_ids'][0]
        card = cmap.cards[tid]
        mine = {a['question_id'] for a in attempts}
        answers = [types.Answer(item_id=a['question_id'], correct=bool(a['correct'])) for a in attempts
                   if a['answered_at'] is not None]
        bank = self.items_for(card, types, seen, keep=mine)
        d = diagnose(card, answers, bank, 'test_out')
        return (tid, d.next_item, d) if d.next_item else (None, None, d)

    # -- running a session ------------------------------------------------------------------------------------------
    def start(self, profile: dict, kind: str, topic_ids: list[str]) -> tuple[dict, dict | None]:
        session = self.students.open_session(profile['id'], kind, topic_ids)
        return session, self.ask_next(profile, session)

    def ask_next(self, profile: dict, session: dict) -> dict | None:
        tid, qid, _ = self._next(profile, session)
        if qid is None:
            return None
        attempt = self.students.ask_question(session['id'], profile['id'], qid, tid)
        q = self.question(qid)
        _, data, cmap = self.planner.context(profile['programme'], profile['goal_id'])
        n = len(self.students.attempts(session_id=session['id']))
        total = len(session['topic_ids']) if session['kind'] == 'placement' else 3
        return {'attempt_id': attempt['id'], 'question_id': qid, 'topic_id': tid, 'topic': cmap.cards[tid].name,
                'course': data.course_info.get(data.topic_course.get(tid), {}).get('name'),
                'format': q['format'], 'source': q['source'], 'difficulty': q['difficulty'],
                'text': q['text'], 'stem': q['stem'], 'options': q['options'], 'n': n, 'of': total}

    def answer(self, profile: dict, session: dict, attempt_id: int, text: str) -> dict[str, Any]:
        """Checks the answer, saves it and its evidence, then asks the next question or finishes the session."""
        attempt = next(a for a in self.students.attempts(session_id=session['id']) if a['id'] == attempt_id)
        q = self.question(attempt['question_id'])
        verdict = check(q, text, self.door)
        self.students.record_answer(attempt_id, text, verdict['correct'], verdict['checked_by'], verdict)
        _, data, cmap = self.planner.context(profile['programme'], profile['goal_id'])
        card = cmap.cards[attempt['topic_id']]
        src = 'placement' if session['kind'] == 'placement' else 'test_out'
        if verdict['correct'] is not None:
            self.students.add_evidence(profile['id'], [
                {'skill_id': s, 'item_id': q['id'], 'kind': 'check', 'passed': verdict['correct'], 'strength': 'strong',
                 'unseen': True, 'alone': True, 'source': src, 'session_id': session['id']}
                for s in sorted(set(q['tests']) & card.leaves)])
        session = self.students.session(session['id'])
        nxt = self.ask_next(profile, session)
        finished = None
        if nxt is None:
            finished = self.finish(profile, session)
        return {'verdict': verdict, 'question': q, 'next': nxt, 'finished': finished,
                'key_text': _key_text(q)}

    def finish(self, profile: dict, session: dict, status: str = 'done') -> dict[str, Any]:
        attempts = [a for a in self.students.attempts(session_id=session['id']) if a['answered_at'] is not None]
        _, data, cmap = self.planner.context(profile['programme'], profile['goal_id'])
        right = [a['topic_id'] for a in attempts if a['correct']]
        wrong = [a['topic_id'] for a in attempts if a['correct'] is False]
        result: dict[str, Any] = {'asked': len(attempts), 'right': right, 'wrong': wrong}
        if session['kind'] == 'placement':
            by_course: dict[str, list[bool]] = {}
            for a in attempts:
                by_course.setdefault(data.topic_course.get(a['topic_id'], '?'), []).append(bool(a['correct']))
            passed_courses = [c for c, oks in by_course.items() if oks and all(oks)]
            asked = {a['topic_id'] for a in attempts}
            extra = [card.id for card, _ in cmap.journey(profile['goal_id'])
                     if data.topic_course.get(card.id) in passed_courses and card.id not in asked]
            rows = [{'skill_id': leaf, 'kind': 'check', 'passed': True, 'strength': 'strong', 'unseen': False,
                     'alone': True, 'source': 'placement_course', 'session_id': session['id']}
                    for tid in extra for leaf in sorted(cmap.cards[tid].leaves)]
            self.students.add_evidence(profile['id'], rows)
            result.update({'courses_passed': passed_courses, 'topics_proven_by_course': extra})
        else:
            result['proven'] = bool(attempts) and all(a['correct'] for a in attempts) and len(attempts) >= 2
        self.students.update_session(session['id'], status=status, result=result)
        return result


def _key_text(q: dict) -> str:
    key = (q.get('answer') or '').strip()
    if q.get('format') in ('mcq', 'msq') and q.get('options'):
        from .checker import key_letter, key_letters
        letters = sorted(key_letters(key) or set()) if q['format'] == 'msq' else [key_letter(key)]
        return ', '.join(f"{x}) {q['options'][LETTERS.index(x)]}" for x in letters if x and LETTERS.index(x) < len(q['options']))
    return key


def render_question(q: dict) -> str:
    """The question as the student sees it in the chat."""
    lines = [f"Question {q['n']} of {q['of']} · {q['topic']}" + (f" ({q['course']})" if q.get('course') else '')]
    if q.get('stem'):
        lines.append(q['stem'].strip())
    lines.append((q.get('text') or '').strip())
    if q.get('options'):
        lines += [f'{LETTERS[i]}) {o}' for i, o in enumerate(q['options'])]
    lines.append({'mcq': 'Reply with one letter.', 'msq': 'Reply with every right letter, like "A, C".',
                  'numeric': 'Reply with a number.'}.get(q['format'], 'Reply with your answer.'))
    lines.append('(Say "skip" to stop the check.)')
    return '\n'.join(lines)
