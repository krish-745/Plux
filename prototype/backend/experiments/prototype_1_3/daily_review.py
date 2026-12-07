"""T137: the daily review queue, the weak-to-checked capture, and the review log.

The queue comes only from the fixed ladder (D017: `next_review_day <= day`), ordered by (due day, topic).
Every answered review writes one log row with what a memory model needs later. Rows are derived from the
evidence log, so `Store.replay` rebuilds them exactly. No FSRS in the live path (it stays shadow).
"""

from __future__ import annotations

from pydantic import BaseModel

from experiments.prototype_1_3 import settings
from experiments.prototype_1_3.schemas import EvidenceEvent, SkillKTState

TABLES_SQL = """
CREATE TABLE IF NOT EXISTS review_log (student_id TEXT NOT NULL, event_id INTEGER NOT NULL, topic TEXT NOT NULL, item_id TEXT,
                         day DOUBLE PRECISION NOT NULL, outcome TEXT NOT NULL, elapsed_days REAL NOT NULL, due_day DOUBLE PRECISION NOT NULL,
                         step_before INTEGER NOT NULL, step_after INTEGER NOT NULL, PRIMARY KEY (student_id, event_id));
CREATE TABLE IF NOT EXISTS weak_to_checked (student_id TEXT NOT NULL, topic TEXT NOT NULL, weak_event_id INTEGER NOT NULL,
                              weak_day DOUBLE PRECISION NOT NULL, checked_event_id INTEGER, checked_day DOUBLE PRECISION,
                              PRIMARY KEY (student_id, weak_event_id));
"""
LOG_TABLES = ("review_log", "weak_to_checked")


class ReviewItem(BaseModel):
    topic: str
    due_day: float
    step: int  # the ladder step the student is on (review_k)
    overdue_days: float


class ReviewRow(BaseModel):
    student_id: str
    event_id: int
    topic: str
    item_id: str | None
    day: float
    outcome: str  # "pass" | "fail"
    elapsed_days: float  # since the last review, or since the topic was proven
    due_day: float
    step_before: int
    step_after: int


class WeakToChecked(BaseModel):
    student_id: str
    topic: str
    weak_event_id: int
    weak_day: float
    checked_event_id: int | None = None
    checked_day: float | None = None


def review_queue(store, student_id: str, day: float) -> list[ReviewItem]:
    """Proven topics whose ladder day has come, soonest due first, ties by topic. Empty without a ladder."""
    return due_reviews(store.states(student_id), day)


def due_reviews(states: dict[str, SkillKTState], day: float) -> list[ReviewItem]:
    """The one source of "what is due": the plan (micro.py) and the queue both call this."""
    if not settings.ACTIVE["review_ladder"]:
        return []
    items = [
        ReviewItem(topic=k, due_day=s.next_review_day, step=s.review_k, overdue_days=day - s.next_review_day)
        for k, s in states.items()
        if s.proficiency_demonstrated and s.next_review_day is not None and s.next_review_day <= day
    ]
    return sorted(items, key=lambda i: (i.due_day, i.topic))


def record(db, e: EvidenceEvent, prev: SkillKTState, new: SkillKTState) -> None:
    """Called once per applied event: one review row when a due review was answered, and the weak-to-checked capture."""
    ladder = settings.ACTIVE["review_ladder"]
    if not ladder:
        return
    day = e.timestamp_days
    if prev.proficiency_demonstrated and prev.next_review_day is not None and day >= prev.next_review_day:
        changed = new.next_review_day != prev.next_review_day or not new.proficiency_demonstrated
        if changed:  # a practice answer the proof rule ignores changes nothing, so it is not a review
            due = prev.next_review_day
            started = due - ladder[min(prev.review_k, len(ladder) - 1)]
            passed = new.proficiency_demonstrated
            db.execute("DELETE FROM review_log WHERE student_id=? AND event_id=?", (e.student_id, e.event_id))
            db.execute(
                "INSERT INTO review_log VALUES (?,?,?,?,?,?,?,?,?,?)",
                (e.student_id, e.event_id, e.node_id, e.item_id, day, "pass" if passed else "fail",
                 day - started, due, prev.review_k, new.review_k),
            )
    if prev.proficiency_demonstrated and not new.proficiency_demonstrated:
        db.execute("DELETE FROM weak_to_checked WHERE student_id=? AND weak_event_id=?", (e.student_id, e.event_id))
        db.execute(
            "INSERT INTO weak_to_checked (student_id, topic, weak_event_id, weak_day) VALUES (?,?,?,?)",
            (e.student_id, e.node_id, e.event_id, day),
        )
    elif new.proficiency_demonstrated and not prev.proficiency_demonstrated:
        db.execute(
            "UPDATE weak_to_checked SET checked_event_id=?, checked_day=? WHERE student_id=? AND topic=? "
            "AND checked_event_id IS NULL",
            (e.event_id, day, e.student_id, e.node_id),
        )


def clear(db, student_id: str) -> None:
    for t in LOG_TABLES:
        db.execute(f"DELETE FROM {t} WHERE student_id=?", (student_id,))


def review_log(store, student_id: str) -> list[ReviewRow]:
    rows = store.db.execute(
        "SELECT student_id, event_id, topic, item_id, day, outcome, elapsed_days, due_day, step_before, step_after "
        "FROM review_log WHERE student_id=? ORDER BY event_id",
        (student_id,),
    )
    return [ReviewRow(**dict(zip(ReviewRow.model_fields, r))) for r in rows]


def weak_to_checked(store, student_id: str) -> list[WeakToChecked]:
    rows = store.db.execute(
        "SELECT student_id, topic, weak_event_id, weak_day, checked_event_id, checked_day "
        "FROM weak_to_checked WHERE student_id=? ORDER BY weak_event_id",
        (student_id,),
    )
    return [WeakToChecked(**dict(zip(WeakToChecked.model_fields, r))) for r in rows]
