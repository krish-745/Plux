"""Ported unchanged from 6.1-integration professor/memory.py.

The Professor's memory of a student, built like Claude's own memory (agreed 2026-11-14).

- One durable fact per memory, with a type, a short kebab-case name, a one-line description and a body.
- Every turn the model sees the INDEX (type, name, description, id); it reads bodies with `recall` only when needed.
- It saves with `remember`, which updates a memory with the same name instead of duplicating it, and deletes with
  `forget`. The student sees, edits and deletes every memory in the app; the Professor says when it saved one.

Types (Claude's four, renamed):
- about     who the student is: background, interests, constraints ("works part time", "likes building apps")
- learning  how they like to learn, and feedback on the Professor ("prefers short answers", "wants code first")
- goals     targets, deadlines and decisions ("aiming for product companies by placement season")
- pointers  notes, courses or resources they rely on ("uses the Data Structure notes for revision")

What code refuses to save (the model only proposes): names, contact details, roll numbers, grades or marks, and
anything already held as data elsewhere (programme, semesters, goal: those live in the profile).
"""
from __future__ import annotations

import re
from typing import Any

TYPES = {
    'about': 'who the student is: background, interests, constraints',
    'learning': 'how they like to learn, and feedback on how the Professor teaches',
    'goals': 'targets, deadlines and decisions',
    'pointers': 'notes, courses or resources they rely on',
}
MAX_NAME, MAX_DESC, MAX_BODY = 60, 150, 600
MAX_MEMORIES = 40

BLOCKED = [
    (re.compile(r'[\w.+-]+@[\w-]+\.[\w.]+'), 'an email address'),
    (re.compile(r'(?<!\d)(?:\+?\d[\d\s-]{8,}\d)(?!\d)'), 'a phone number'),
    # Roll-number shapes: 21CS10001, 2021CSB1234, CS21B045. Not words with a number on the end ("leetcode150").
    (re.compile(r'\b(?:\d{2}|\d{4})[a-z]{1,4}\d{3,6}\b|\b[a-z]{2,4}\d{2}[a-z]{1,3}\d{3,5}\b', re.I),
     'something that looks like a roll number'),
    (re.compile(r'\b(c?gpa|sgpa|grade[sd]?|marks?|scored?|percentile|rank)\b', re.I), 'grades or marks'),
    (re.compile(r'\b(my name is|named|call me|roll\s*(no|number))\b', re.I), 'a name or roll number'),
    (re.compile(r'\b(password|api[ _-]?key|token|otp)\b', re.I), 'a secret'),
]
PROFILE_WORDS = re.compile(r'\b(semesters? (done|finished|completed)|programme is|in (cse|aids)\b|goal is)', re.I)


def slug(name: str) -> str:
    s = re.sub(r'[^a-z0-9]+', '-', (name or '').lower()).strip('-')
    return s[:MAX_NAME].rstrip('-')


def check(type_: str, name: str, description: str, body: str) -> tuple[dict[str, str] | None, str | None]:
    """Code's gate on a memory the model proposes: (clean fields, None) or (None, why it was refused)."""
    if type_ not in TYPES:
        return None, f"type must be one of {', '.join(TYPES)}"
    name, description, body = slug(name), (description or '').strip(), (body or '').strip() or (description or '').strip()
    if not name or not description:
        return None, 'a memory needs a name and a one-line description'
    if len(description) > MAX_DESC or '\n' in description:
        return None, f'the description must be one line under {MAX_DESC} characters'
    if len(body) > MAX_BODY:
        return None, f'the body must be under {MAX_BODY} characters: keep one fact per memory'
    text = f'{name} {description} {body}'
    for pattern, what in BLOCKED:
        if pattern.search(text):
            return None, f'it contains {what}, which Funda never stores'
    if PROFILE_WORDS.search(text):
        return None, 'programme, semesters and goal already live in the profile'
    return {'type': type_, 'name': name, 'description': description, 'body': body}, None


def index(memories: list[dict[str, Any]]) -> str:
    """The memory index for the model, one line each, grouped by type (like MEMORY.md)."""
    if not memories:
        return '(no memories yet)'
    lines = []
    for t in TYPES:
        for m in (x for x in memories if x['type'] == t):
            lines.append(f"- [{t}] {m['name']} (id {m['id']}): {m['description']}")
    return '\n'.join(lines)


def recall(memories: list[dict[str, Any]], query: str = '', ids: list[int] | None = None) -> list[dict[str, Any]]:
    """Bodies of the memories asked for: by id, else those sharing a word with the query, else all."""
    if ids:
        hits = [m for m in memories if m['id'] in set(ids)]
    else:
        words = {w for w in re.findall(r'[a-z0-9]+', (query or '').lower()) if len(w) > 2}
        hits = [m for m in memories if words & set(re.findall(r'[a-z0-9]+', f"{m['name']} {m['description']} {m['body']}".lower()))] if words else list(memories)
    return [{'id': m['id'], 'type': m['type'], 'name': m['name'], 'body': m['body']} for m in hits[:10]]
