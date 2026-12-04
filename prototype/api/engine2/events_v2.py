"""R-030 event schema v2 and R-031 confidence tap (the weight side).

One row per answered item in `p2_attempt_events`. Every measured field is non-null or the explicit string "n/a"
(stored as jsonb, so a number stays a number). The client sends `seconds`, `hints` and `confidence` today; first
action, answer changes and the language are "n/a" until the screen sends them (tech-pm's frontend). Writing a row
never raises, so it can't break an answer (same rule as behaviour.record).

R-031: confidence changes how much a *right* answer counts: right and not sure (1) counts 0.6, everything else 1.0, and
a missing tap is 1.0, so today's behaviour is unchanged. The factor is the same f_conf as docs/prd_v2/04e section 4
and engine2/evidence.py. Prototype 1's evidence path lives in experiments/prototype_1_3 (outside this lane) and is not
touched: this file records the factor with the row for the admin lab's `/api/admin/engine2/{sid}/evidence` view.
Engine2's shadow belief uses the same factor.
"""

from __future__ import annotations

import logging
import math
import threading
from typing import Any

from psycopg.errors import UndefinedTable

from prototype.api import db

log = logging.getLogger("funda.events_v2")

NA = "n/a"
NOT_SURE_FACTOR = 0.6  # 04e section 4 f_conf [untested value]
FIELDS = ("time_to_first_action_s", "time_to_answer_s", "hint_rungs", "answer_changes", "confidence", "modality",
          "language", "abandon_point")

SCHEMA = """
CREATE TABLE IF NOT EXISTS p2_attempt_events (
  id bigserial PRIMARY KEY,
  student_id text NOT NULL,
  session_id text,
  item_id text NOT NULL,
  question_id text NOT NULL,
  topic text NOT NULL,
  correct boolean,                           -- null: not graded or the answer was shown
  band text NOT NULL DEFAULT 'n/a',          -- easy | medium | hard (levels.band_from_difficulty)
  time_to_first_action_s jsonb NOT NULL DEFAULT '"n/a"',
  time_to_answer_s jsonb NOT NULL DEFAULT '"n/a"',
  hint_rungs jsonb NOT NULL DEFAULT '"n/a"',
  answer_changes jsonb NOT NULL DEFAULT '"n/a"',
  confidence jsonb NOT NULL DEFAULT '"n/a"',  -- 1 | 2 | 3, or "n/a" when not asked
  modality jsonb NOT NULL DEFAULT '"n/a"',    -- practice | mock | timed | mixed
  language jsonb NOT NULL DEFAULT '"n/a"',
  abandon_point jsonb NOT NULL DEFAULT '"n/a"', -- "none" when answered
  weight_factor double precision NOT NULL DEFAULT 1.0,
  note text NOT NULL DEFAULT '',
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS p2_attempt_events_student ON p2_attempt_events (student_id, id);
"""

_ready = False
_lock = threading.Lock()


def ensure_schema(force: bool = False) -> None:
    """Idempotent (IF NOT EXISTS); once per process unless forced."""
    global _ready
    with _lock:
        if _ready and not force:
            return
        with db.cursor() as cur:
            cur.execute(SCHEMA)
        _ready = True


def confidence_factor(correct: bool | None, confidence: int | None) -> float:
    """Right and not sure counts 0.6 of a right and sure answer. A missing tap is today's weight, exactly."""
    return NOT_SURE_FACTOR if correct is True and confidence == 1 else 1.0


def note_for(correct: bool | None, confidence: int | None) -> str:
    if correct is False and confidence == 3:
        return "misconception"  # sure and wrong: a review in 1 day (04e section 4)
    if correct is True and confidence == 1:
        return "not sure: counts 60%"
    return ""


def belief_move(prior: float, correct: bool, factor: float = 1.0, step: float = math.log(3)) -> float:
    """How far one answer moves a belief: a weighted log-odds step. Shows the effect; it does not replace the engine."""
    logit = math.log(prior / (1 - prior)) + (step if correct else -step) * factor
    return 1 / (1 + math.exp(-logit)) - prior


def build_row(*, student_id: str, item_id: str, question_id: str, topic: str, session_id: str | None = None,
              correct: bool | None = None, band: str = NA, seconds: float | None = None, hints: int | None = None,
              confidence: int | None = None, modality: str = "practice", language: str | None = None,
              first_action_s: float | None = None, answer_changes: int | None = None,
              abandon_point: str | None = "none") -> dict[str, Any]:
    if confidence is not None and confidence not in (1, 2, 3):
        raise ValueError("confidence is 1, 2 or 3")

    def na(v: Any) -> Any:
        return NA if v is None else v

    return {
        "student_id": student_id, "session_id": session_id, "item_id": item_id, "question_id": question_id,
        "topic": topic, "correct": correct, "band": band,
        "time_to_first_action_s": na(first_action_s), "time_to_answer_s": na(seconds), "hint_rungs": na(hints),
        "answer_changes": na(answer_changes), "confidence": na(confidence), "modality": na(modality),
        "language": na(language), "abandon_point": na(abandon_point),
        "weight_factor": confidence_factor(correct, confidence), "note": note_for(correct, confidence),
    }


def record_answer(student_id: str, a: Any, *, topic: str, question_id: str, correct: bool | None,
                  modality: str = "practice") -> int | None:
    """The one call the submit routes make. `a` is main.Answer (item_id, seconds, hints, session, confidence).
    Never raises: a failed event row must not fail the student's answer."""
    try:
        from prototype.api import kg_read

        row_q = kg_read._row(question_id)
        band = NA
        if row_q and row_q.get("difficulty") is not None:
            from prototype.api.engine2.levels import band_from_difficulty

            band = band_from_difficulty(row_q["difficulty"])
        row = build_row(student_id=student_id, item_id=a.item_id, question_id=question_id, topic=topic,
                        session_id=(a.session or None) and a.session[:64], correct=correct, band=band,
                        seconds=a.seconds, hints=a.hints, confidence=a.confidence, modality=modality)
        return insert(row)
    except Exception as e:  # noqa: BLE001
        log.warning("events_v2.record_answer failed: %s", type(e).__name__)
        return None


def insert(row: dict[str, Any]) -> int:
    from psycopg.types.json import Jsonb

    ensure_schema()
    cols = ["student_id", "session_id", "item_id", "question_id", "topic", "correct", "band", *FIELDS,
            "weight_factor", "note"]
    vals = [Jsonb(row[c]) if c in FIELDS else row[c] for c in cols]
    with db.cursor() as cur:
        cur.execute(f"INSERT INTO p2_attempt_events ({', '.join(cols)}) VALUES ({', '.join(['%s'] * len(cols))}) "
                    "RETURNING id", vals)
        return cur.fetchone()["id"]


def rows(student_id: str) -> list[dict]:
    """Read telemetry if the writer has created its table."""
    try:
        with db.cursor() as cur:
            cur.execute("SELECT * FROM p2_attempt_events WHERE student_id=%s ORDER BY id", (student_id,))
            return [dict(r) for r in cur.fetchall()]
    except UndefinedTable:
        return []


def clear(student_id: str) -> None:
    """Forget one student's rows (tests, and a future reset hook)."""
    ensure_schema()
    with db.cursor() as cur:
        cur.execute("DELETE FROM p2_attempt_events WHERE student_id=%s", (student_id,))


def evidence_rows(student_id: str) -> list[dict]:
    """Lab view of each answer: whether it was right, the tap, and how much it counted."""
    out = []
    for r in rows(student_id):
        conf = r["confidence"]
        out.append({"item_id": r["item_id"], "topic": r["topic"], "correct": r["correct"], "confidence": conf,
                    "weight_factor": r["weight_factor"], "note": r["note"], "modality": r["modality"],
                    "line": _line(r["correct"], conf, r["weight_factor"])})
    return out


def _line(correct: bool | None, conf: Any, factor: float) -> str:
    if correct is None:
        return "Not graded"
    if factor < 1.0:
        return f"Right, not sure: counts {round(factor * 100)}% of a sure answer"
    if correct is False and conf == 3:
        return "Wrong, but you were sure: worth another look tomorrow"
    return "Right" if correct else "Wrong"
