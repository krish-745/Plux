"""Synthetic note corpus and independent graph-note reader for the side eval."""
from __future__ import annotations

import os
from collections.abc import Callable

from evals.plux.spec import Case
from evals.side_questions.questions import QUESTIONS

# Each span is draft gold. The actual note bodies are available to the runtime
# as ordinary synthetic graph data, never as expected output on a turn.
ANSWER_SPANS = (
    "maps keys to values by hashing each key",
    "keeps smaller keys in the left subtree and larger keys in the right subtree",
    "describes an algorithm using human-readable steps",
    "tends to access recently used or nearby memory locations",
    "calls itself on a smaller instance until a base case",
    "removes the most recently added item first",
    "removes items in the order they were added",
    "solves overlapping subproblems once and reuses their results",
    "finds the requested data in the cache",
    "overlaps stages of successive instructions",
    "converts a key into a fixed-range numeric value",
    "sorts two halves separately and merges the sorted halves",
    "computes a Boolean function of its inputs",
    "uses tests at internal nodes to choose branches",
    "describes how running time grows with input size",
    "uses a counter to control access to a shared resource",
    "lets one interface invoke different implementations",
    None,
    "uses address mapping to present each process with its own address space",
    None,
)

SYNTHETIC_NOTES = {
    f"t197_side_{n:02}": f"{q['q']} It {span}."
    for n, (q, span) in enumerate(zip(QUESTIONS, ANSWER_SPANS, strict=True), 1) if span
}
# Both donor profiles are set up by this eval as synthetic CS learners. CS
# programme visibility is CS plus common (retrieve.VISIBLE).
VISIBLE_GRAPHS = ("cs", "common")
NoteReader = Callable[[Case], dict[str, str]]


def fetch_visible_passages(row: Case) -> dict[str, str]:
    """Read only eval-owned synthetic note IDs with a recorded document."""
    dsn = os.environ.get("PLUX_EVAL_NOTES_DSN")
    if not dsn:
        raise NotImplementedError("independent side-note database is not configured")
    try:
        import psycopg
    except ImportError as exc:
        raise NotImplementedError("independent side-note database driver is unavailable") from exc

    try:
        with psycopg.connect(dsn, connect_timeout=5) as connection:
            records = connection.execute(
                """SELECT k.id, k.note_text FROM kg_notes k
                   JOIN kg_nodes n ON n.id = k.id
                   JOIN documents d ON d.id = k.document_id
                   WHERE k.id = ANY(%s) AND n.graph = ANY(%s)""",
                (list(SYNTHETIC_NOTES), list(VISIBLE_GRAPHS)),
            ).fetchall()
    except psycopg.OperationalError as exc:
        raise NotImplementedError("independent side-note database is unavailable") from exc
    notes = {note_id: text for note_id, text in records if text == SYNTHETIC_NOTES[note_id]}
    if row["expected"]["answer_span"] and f"t197_side_{row['id'][1:]}" not in notes:
        raise NotImplementedError(f"synthetic recorded passage missing for {row['id']}")
    return notes
