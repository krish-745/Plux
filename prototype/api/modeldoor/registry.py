"""The call registry (T008, PRD v2 04g §1): every model and embedding call names a registered call type, or the door
refuses it without a provider call. One row per call type says what it is for, whether its answer may be cached, and
whether the cache is private to one student.

Model, effort and token cap per call type stay in env (`LLM_MODEL_BY_CALL`, `LLM_EFFORT_BY_CALL`, set by the tune
plan); this file only says which call types exist and how they may be cached. Adding a call type = one row here.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CallType:
    name: str
    kind: str      # chat | embed
    cache: bool    # may the door reuse an identical earlier answer
    scope: str     # student: a cached answer is reused only for the same student; shared: for anyone
    purpose: str


_ROWS = [
    # The turn and its replies. A chat turn is never cached (04g §1: turn, side, role-play), so a student asking the
    # same thing twice gets a fresh answer built from what changed since.
    CallType("turn", "chat", False, "student", "the tool loop of a chat turn (path D)"),
    CallType("side_question", "chat", False, "student", "an aside or practice-screen doubt (path E)"),
    CallType("reply", "chat", True, "student", "wording a code-computed answer (paths B, C)"),
    CallType("explain", "chat", True, "student", "wording a plan change or a reason, after code decided it"),
    CallType("hint", "chat", True, "student", "a hint on a practice question"),
    CallType("route", "chat", True, "student", "reading what an unclear message means"),
    CallType("guard", "chat", True, "student", "the guard's classifier, only when the rules are unsure"),
    CallType("rerank", "chat", True, "student", "ordering passages (off by default)"),
    CallType("memory_extract", "chat", True, "student", "shaping a memory: 'remember that' and 'worth remembering'"),
    CallType("chat_summarize", "chat", True, "student", "the checked summary form when a chat folds or closes"),
    CallType("onboard_fill", "chat", True, "student", "turning onboarding free text into a step's value"),
    CallType("admin_digest", "chat", True, "shared", "plain-language summaries in the admin console"),
    CallType("course_draft", "chat", True, "shared", "drafting a course change from a syllabus (never applied)"),
    CallType("preflight", "chat", False, "shared", "the start-up probe: text, JSON, a tool call"),
    CallType("embed_query", "embed", False, "student", "the turn's message vector (memory and graph search)"),
    CallType("embed_rows", "embed", False, "shared", "memory rows, graph nodes and note parts, in jobs"),
    CallType("embed_backfill", "embed", False, "shared", "re-embedding after a model change"),
    CallType("kb_query", "embed", False, "student", "the graph search's question vector (kb, through the door)"),
    CallType("kb_rows", "embed", False, "shared", "graph rows and note parts: seed gaps and course changes"),
]

CALLS: dict[str, CallType] = {c.name: c for c in _ROWS}


def get(name: str) -> CallType | None:
    return CALLS.get(name)


def refusal(name: str) -> str:
    return (f"Call type '{name}' isn't in the call registry (prototype/api/modeldoor/registry.py); no call was made.")
