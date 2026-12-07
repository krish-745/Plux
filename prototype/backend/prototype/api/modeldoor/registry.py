"""The call registry (T008, PRD v2 04g §1): every model and embedding call names a registered call type, or the door
refuses it without a provider call. One row per call type says what it is for, whether its answer may be cached and
for whom, whether it follows the student's Quick / Balanced / Deep pick, how long its retries may wait, and its own
token cap when it has one.

Model and effort per call type stay in env (`LLM_MODEL_BY_CALL`, `LLM_EFFORT_BY_CALL`); the tune plan sets those and
`max_tokens` here. Adding a call type = one row here.
"""

from __future__ import annotations

from dataclasses import dataclass

CHAT_S, BACKGROUND_S, PROBE_S = 12.0, 60.0, 20.0  # 04c §1: a chat turn answers within 12 s


@dataclass(frozen=True)
class CallType:
    name: str
    kind: str      # chat | embed
    cache: bool    # may the door reuse an identical earlier answer
    scope: str     # student: a cached answer is reused only for the same student; shared: for anyone
    purpose: str
    student_effort: bool = False  # the student's effort pick applies (R-046): only what the student reads as the reply
    retry_s: float = BACKGROUND_S  # retries never wait past this, counted from the call's start (R-176)
    max_tokens: int | None = None  # this call type's own cap; None: the effort's default (config.max_tokens_for)


_ROWS = [
    # The turn and its replies. A chat turn is never cached (04g §1: turn, side, role-play), so a student asking the
    # same thing twice gets a fresh answer built from what changed since. Only these follow the student's effort pick:
    # routing, guarding, memory and summaries keep their own effort whatever the student chose.
    CallType("turn", "chat", False, "student", "the tool loop of a chat turn (path D)", True, CHAT_S),
    CallType("side_question", "chat", False, "student", "an aside or practice-screen doubt (path E)", True, CHAT_S),
    CallType("reply", "chat", True, "student", "wording a code-computed answer (paths B, C)", True, CHAT_S),
    CallType("explain", "chat", True, "student", "wording a plan change or a reason, after code decided it",
             retry_s=CHAT_S),
    CallType("hint", "chat", True, "student", "a hint on a practice question", retry_s=CHAT_S),
    CallType("route", "chat", True, "student", "reading what an unclear message means", retry_s=CHAT_S),
    CallType("guard", "chat", True, "student", "the guard's classifier, only when the rules are unsure", retry_s=CHAT_S),
    CallType("rerank", "chat", True, "student", "ordering passages (off by default)", retry_s=CHAT_S),
    CallType("onboard_fill", "chat", True, "student", "turning onboarding free text into a step's value",
             retry_s=CHAT_S),
    CallType("memory_extract", "chat", True, "student", "shaping a memory: 'remember that' and 'worth remembering'"),
    CallType("chat_summarize", "chat", True, "student", "the checked summary form when a chat folds or closes"),
    CallType("admin_digest", "chat", True, "shared", "plain-language summaries in the admin console"),
    CallType("course_draft", "chat", True, "shared", "drafting a course change from a syllabus (never applied)"),
    CallType("course_map", "chat", True, "shared", "linking new course topics to existing skills"),
    # a transcript photo page read as JSON rows; images are never cached (the key would hold the whole photo)
    CallType("transcript_read", "chat", False, "student", "reading a transcript photo into course rows", retry_s=CHAT_S,
             max_tokens=4000),
    # 04g §1: a Board lesson as NDJSON (one command per line), out 2,500, 20 s; cached and shared like any lesson
    CallType("scene", "chat", True, "shared", "a Board lesson script, one command per line (NDJSON)", retry_s=PROBE_S,
             max_tokens=2500),
    CallType("preflight", "chat", False, "shared", "the start-up probe: text, JSON, a tool call", retry_s=PROBE_S),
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
