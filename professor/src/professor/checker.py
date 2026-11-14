"""Check a student's answer against the stored key. Code first; the model only where the rules allow.

- mcq: the key's option letter (A to E). The student may give the letter, "(b)", "option b", or the option's text.
- msq: the key's set of letters, e.g. {A,C}. Order and spacing don't matter; the set must match exactly.
- numeric: the key must be a plain number; the student's first number must match within 1% (or 1e-6 near zero).
- written (short, long, code, proof): the model judges against the key, but ONLY for questions written from our
  notes (source 'derived'). Past papers, tutorials and assignments are never sent to an outside service
  (CLAUDE.md "Never"), so for those the answer is recorded unchecked. Today every derived question is objective,
  so in practice code checks everything.

`checkable(q)` says up front whether a question can be checked, so the selector only picks ones that can.
"""
from __future__ import annotations

import json
import re
from typing import Any

from pydantic import BaseModel

OBJECTIVE = ('mcq', 'msq', 'numeric')
LETTERS = 'ABCDEFGH'
NUM = re.compile(r'-?\d+(?:\.\d+)?(?:[eE]-?\d+)?')
PLAIN_NUM = re.compile(r'^\s*-?\d+(?:\.\d+)?(?:[eE]-?\d+)?\s*$')


class Judgement(BaseModel):
    correct: bool
    reason: str


JUDGE_SYSTEM = ("You check a student's answer against the answer key for a question written from course notes. "
                "Say if it is correct in substance (wording may differ) and give a one-sentence reason.")


def key_letter(answer: str) -> str | None:
    m = re.match(r'\s*\(?\s*([A-Ha-h])\s*(?:[).:\s]|$)', answer or '')
    return m.group(1).upper() if m else None


def key_letters(answer: str) -> set[str] | None:
    inner = (answer or '').strip().strip('{}[]()')
    parts = [p.strip().strip('()').upper() for p in re.split(r'[,\s;/]+|\band\b', inner) if p.strip()]
    return set(parts) if parts and all(len(p) == 1 and p in LETTERS for p in parts) else None


def checkable(q: dict[str, Any]) -> bool:
    fmt, key = q.get('format'), q.get('answer') or ''
    if fmt == 'mcq':
        return key_letter(key) is not None
    if fmt == 'msq':
        return key_letters(key) is not None
    if fmt == 'numeric':
        return bool(PLAIN_NUM.match(key))
    return q.get('source') == 'derived' and bool(key)


def _student_letters(answer: str, options: list[str] | None) -> set[str]:
    a = answer.strip()
    if options:
        low = a.lower().strip(' .')
        for i, opt in enumerate(options):
            if low and low == str(opt).lower().strip(' .'):
                return {LETTERS[i]}
    # Only letters, separators and "and": "b", "(b)", "B.", "a, c", "A and C", "{A,C}".
    bare = re.sub(r'\b(option|options|answer|is|the|and|ans)\b|[(){}\[\],;/.:]', ' ', a, flags=re.I).split()
    if bare and all(len(t) == 1 and t.upper() in LETTERS for t in bare):
        return {t.upper() for t in bare}
    # "option b", "answer is (c)", "(d) because ..."
    found = re.findall(r'\b(?:option|answer(?:\s+is)?|ans)\s*[:\-]?\s*\(?([A-Ha-h])\b|^\s*\(([A-Ha-h])\)', a, flags=re.I)
    return {(x or y).upper() for x, y in found}


def check(q: dict[str, Any], answer: str, door=None, *, fake: bool | None = None) -> dict[str, Any]:
    """Returns {correct, checked_by, expected, got, reason[, call]}; correct is None when it could not be checked."""
    fmt, key = q.get('format'), q.get('answer') or ''
    answer = (answer or '').strip()
    if fmt == 'mcq':
        want = key_letter(key)
        got = _student_letters(answer, q.get('options'))
        ok = got == {want}
        return {'correct': ok, 'checked_by': 'code', 'expected': want, 'got': ''.join(sorted(got)) or answer[:40],
                'reason': 'matches the key' if ok else (f'key is {want}' if got else 'no option letter found')}
    if fmt == 'msq':
        want = key_letters(key) or set()
        got = _student_letters(answer, q.get('options'))
        ok = got == want
        return {'correct': ok, 'checked_by': 'code', 'expected': ','.join(sorted(want)), 'got': ','.join(sorted(got)),
                'reason': 'all the right options and no others' if ok else f"key is {','.join(sorted(want))}"}
    if fmt == 'numeric':
        want = float(NUM.search(key).group())
        m = NUM.search(answer.replace(',', ''))
        if not m:
            return {'correct': False, 'checked_by': 'code', 'expected': key.strip(), 'got': answer[:40],
                    'reason': 'no number in the answer'}
        got = float(m.group())
        ok = abs(got - want) <= max(1e-6, 0.01 * abs(want))
        return {'correct': ok, 'checked_by': 'code', 'expected': key.strip(), 'got': m.group(),
                'reason': 'within 1% of the key' if ok else f'key is {key.strip()}'}
    if q.get('source') != 'derived' or door is None:
        return {'correct': None, 'checked_by': None, 'expected': None, 'got': answer[:80],
                'reason': 'not checked: written answers to past-paper questions never leave the server'}
    call, j = door.complete_json(call_type='check_answer', system=JUDGE_SYSTEM, schema=Judgement, fake=fake,
                                 user=json.dumps({'question': q.get('text'), 'answer_key': key,
                                                  'student_answer': answer}, ensure_ascii=False))
    if j is None:
        return {'correct': None, 'checked_by': 'model', 'expected': None, 'got': answer[:80],
                'reason': f'the model could not judge it ({call.error or "reply did not fit"})', 'call_id': call.call_id}
    return {'correct': j.correct, 'checked_by': 'model', 'expected': None, 'got': answer[:80], 'reason': j.reason,
            'call_id': call.call_id}
