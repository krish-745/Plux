"""What the Professor's model sees each turn, built the way Claude's context is (agreed 2026-11-14):

1. Fixed instructions (SYSTEM): the same text on every call, so the provider can cache it. No student data in it.
2. The student context, rebuilt each turn like Claude's memory index and system reminders: the profile, the memory
   index (one line per memory), the running summary of older turns, and the live state ("in a placement check").
3. Recent turns word for word: as many of the newest as fit in CHAT_RECENT_TOKENS (default 3,000), never fewer
   than CHAT_RECENT_MIN_TURNS (default 4). Both are settings, to be tuned by evals rather than guessed.
4. Compaction: when the turns not yet summarized pass CHAT_SUMMARY_TRIGGER tokens (default 6,000), the oldest ones
   outside the recent window fold into the running summary (one cheap model call; code writes a plain summary if
   the model is down). Nothing is lost: every turn stays in the database; only what the model sees is shortened.

Tokens are estimated as characters / 4, which is close enough to budget with.
"""
from __future__ import annotations

import json
import os
import time
from typing import Any

from . import memory as mem

SYSTEM = """You are the Professor in Funda, a learning buddy for college students in computer science and AI.
You guide: you find out what the student wants to become, check what they already know, and tell them what to do
next. You do not decide plans or grade answers yourself: tools do that, and you explain what they return.

How you work:
- Use tools for anything with a right answer. make_plan for the plan; start_check to test what they know;
  search_notes before explaining a subject (answer only from the notes it returns, cite them like [N1], and say so
  if the notes do not cover it).
- To plan you need the goal (software or AI engineering), the programme (CSE or AI and data science) and how many
  semesters they finished. Save what they tell you with update_profile. If something is missing, ask for ONE thing.
- If they have finished at least one semester and have had no placement check, start one (start_check placement)
  before the first plan.
- Memory: the index below lists what you remember about this student. Read a memory's full text with recall when
  it matters. When you learn something durable that is not in the profile (how they like to learn, an interest, a
  constraint, a target), save it with remember: one fact per memory, a short name, a one-line description. Update a
  memory by saving the same name; delete one that turned out wrong with forget. Never store names, contact details,
  roll numbers, grades or marks. Do not save what only matters to this one message.
- Be warm, plain and short. Use only facts from tools, the profile and memory; never invent topics, numbers,
  dates or promises."""

TYPES_LINE = '; '.join(f'{k} = {v}' for k, v in mem.TYPES.items())


def setting(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def tokens(text: str) -> int:
    return (len(text or '') + 3) // 4


def recent_window(turns: list[dict[str, Any]], budget: int | None = None, min_turns: int | None = None) -> int:
    """How many of the newest turns to keep word for word: as many as fit in the budget, at least min_turns."""
    budget = setting('CHAT_RECENT_TOKENS', 3000) if budget is None else budget
    min_turns = setting('CHAT_RECENT_MIN_TURNS', 4) if min_turns is None else min_turns
    used, n = 0, 0
    for t in reversed(turns):
        cost = tokens(t['text'])
        if n >= min_turns and used + cost > budget:
            break
        used += cost
        n += 1
    return n


def student_context(profile: dict, memories: list[dict], summary: str, state: dict, plan_hint: str = '') -> str:
    """The per-turn context block: profile, memory index, running summary and live state."""
    known = {
        'goal': (profile.get('goal_id') or '').replace('goal_', '').replace('_', ' ') or None,
        'programme': profile.get('programme'),
        'semesters_finished': profile.get('semesters_done'),
    }
    parts = [
        f"Student {profile['id']}. Profile: {json.dumps(known)}. Missing for a plan: "
        + (', '.join(k for k, v in known.items() if v is None) or 'nothing'),
        f'Memory index ({len(memories)}; types: {TYPES_LINE}):\n{mem.index(memories)}',
        'Summary of earlier conversation:\n' + (summary or '(none: the whole conversation is below)'),
    ]
    live = []
    if state.get('asked'):
        live.append(f"You last asked for: {state['asked']}.")
    if state.get('placement_done') is False:
        live.append('No placement check yet.')
    if plan_hint:
        live.append(plan_hint)
    if live:
        parts.append('Now: ' + ' '.join(live))
    return '\n\n'.join(parts)


SUMMARY_SYSTEM = ("Summarize this part of a chat between a student and Funda's Professor for the Professor to read "
                  "later. Keep what matters for guiding them: what they asked for, what they said about themselves, "
                  "checks taken and how they went, plans given, open questions. Under 200 words. Facts only, no "
                  "names, roll numbers or grades.")


def summary_by_code(previous: str, turns: list[dict[str, Any]]) -> str:
    """A plain summary when the model can't write one: the previous summary plus one short line per turn."""
    lines = [previous] if previous else []
    for t in turns:
        who = 'Student' if t['role'] == 'student' else 'Professor'
        kind = (t.get('meta') or {}).get('kind')
        text = ' '.join((t['text'] or '').split())
        lines.append(f"{who}{f' ({kind})' if kind else ''}: {text[:160]}{'…' if len(text) > 160 else ''}")
    out = '\n'.join(lines)
    return out[-4000:]


def compact(students, door, conv: dict[str, Any], *, model=None, fake=None) -> dict[str, Any] | None:
    """Fold the oldest unsummarized turns into the running summary when they pass the trigger. Returns what it did."""
    trigger = setting('CHAT_SUMMARY_TRIGGER', 6000)
    pending = [t for t in conv['turns'] if t['id'] > (conv.get('summary_upto') or 0)]
    total = sum(tokens(t['text']) for t in pending)
    if total <= trigger:
        return None
    keep = recent_window(pending)
    fold = pending[:len(pending) - keep]
    if not fold:
        return None
    t0 = time.perf_counter()
    previous = conv.get('summary') or ''
    body = json.dumps({'summary_so_far': previous,
                       'turns': [{'who': t['role'], 'text': t['text'][:1500]} for t in fold]}, ensure_ascii=False)
    call = door.complete_text(call_type='chat_summarize', system=SUMMARY_SYSTEM, user=body, model=model, fake=fake)
    by_model = call.ok and not call.fake and call.text.strip()
    summary = call.text.strip() if by_model else summary_by_code(previous, fold)
    students.set_summary(conv['id'], summary, fold[-1]['id'])
    conv['summary'], conv['summary_upto'] = summary, fold[-1]['id']
    return {'folded_turns': len(fold), 'tokens_before': total, 'kept_turns': keep, 'by': 'model' if by_model else 'code',
            'summary_chars': len(summary), 'ms': round((time.perf_counter() - t0) * 1000, 1), 'call_id': call.call_id}


def messages(profile: dict, memories: list[dict], conv: dict[str, Any], state: dict, message: str,
             plan_hint: str = '') -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """The model's messages for this turn and a description of what went in (for the trace)."""
    history = [t for t in conv['turns'] if t['id'] > (conv.get('summary_upto') or 0)]
    keep = recent_window(history)
    recent = history[len(history) - keep:] if keep else []
    ctx = student_context(profile, memories, conv.get('summary') or '', state, plan_hint)
    msgs: list[dict[str, Any]] = [{'role': 'system', 'content': SYSTEM},
                                  {'role': 'system', 'content': ctx}]
    for t in recent:
        msgs.append({'role': 'user' if t['role'] == 'student' else 'assistant', 'content': t['text']})
    msgs.append({'role': 'user', 'content': message})
    about = {'system_tokens': tokens(SYSTEM), 'context_tokens': tokens(ctx), 'memories': len(memories),
             'summary_chars': len(conv.get('summary') or ''), 'recent_turns': len(recent),
             'recent_tokens': sum(tokens(t['text']) for t in recent),
             'older_turns_in_summary': len([t for t in conv['turns'] if t['id'] <= (conv.get('summary_upto') or 0)]),
             'total_tokens': sum(tokens(m['content']) for m in msgs)}
    return msgs, about
