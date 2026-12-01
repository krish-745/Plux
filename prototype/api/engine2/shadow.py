"""Observe the live block's recorded events in an independent Postgres transaction."""

from datetime import UTC, datetime, timedelta

from psycopg.rows import tuple_row
from psycopg.types.json import Jsonb

from prototype.api import db, kg_read
from prototype.api.engine2 import mastery, store
from prototype.api.engine2.engine import Engine
from prototype.api.engine2.evidence import AnswerEvent

LIVE_EPOCH = datetime(2026, 1, 1, tzinfo=UTC)


def connect():
    conn = db.connect()
    conn.row_factory = tuple_row
    return conn


def ensure_ready(conn) -> None:
    ready = conn.execute("SELECT to_regclass('p2_shadow_verdicts_at') IS NOT NULL").fetchone()[0]
    if not ready:
        store.migrate(conn)


def open_engine(conn, *, read_only: bool = False) -> Engine:
    ensure_ready(conn)
    return Engine(conn, migrate=False, seed_all=False, read_only=read_only)


def live_at(day: float) -> datetime:
    return LIVE_EPOCH + timedelta(days=day)


def _v1_events(world, sid, topic, graded, since, held):
    """Replay the live rule in memory to obtain verdicts at individual event boundaries."""
    with world.lock:
        epoch = world.store.db.execute("PRAGMA schema_version").fetchone()[0]
        events = [e for e in world.store.events(sid) if e.node_id == topic]
        profile = world.profile(sid)
        initial = world.store.priors(profile)[topic]
        calib = world.store.calib
        _, plan = world.latest(sid)
    signatures = [(g["item"]["id"], 100.0 if g["correct"] else 0.0, g["attempts"], g["minutes"]) for g in graded]
    group = []
    for index, candidate in enumerate(events):
        if candidate.event_id <= since:
            continue
        match = events[index:index + len(signatures)]
        if [(e.item_id, e.raw_score, e.attempts, e.time_spent_mins) for e in match] == signatures:
            group = match
            break
    if not group:
        raise RuntimeError("live events for the submitted block were not found")

    ids = {e.event_id for e in group}
    previous = full = initial
    observations = []
    skipped = False
    for event in events:
        qid = kg_read.question_id(event.item_id)
        full = world.store._apply(full, event, calib)
        if qid in held:
            skipped = True
            continue
        new = world.store._apply(previous, event, calib) if skipped else full
        proven = new.proficiency_demonstrated and full.proficiency_demonstrated
        if event.event_id in ids:
            observations.append((event, qid, proven, previous.next_review_day, previous.review_k))
        previous = new
        if event.event_id == group[-1].event_id:
            break
    return epoch, observations, plan


def _bind_live_epoch(conn, sid, epoch):
    """The v1 SQLite reset recreates its tables and reuses their event IDs."""
    store.ensure_student(conn, sid)
    store.lock_student(conn, sid)
    (previous,) = conn.execute("SELECT live_epoch FROM p2_student WHERE student_id = %s", (sid,)).fetchone()
    if previous == epoch:
        return
    if previous is not None and previous > epoch:
        raise RuntimeError("live evidence belongs to an older reset")
    if previous is not None:
        conn.execute("""DELETE FROM p2_review_shadow WHERE review_id IN
                        (SELECT id FROM p2_answer_log WHERE student_id = %s)""", (sid,))
        for table in ("p2_answer_log", "p2_topic_state", "p2_unit_state", "p2_shadow_verdicts", "p2_trigger_log"):
            conn.execute(f"DELETE FROM {table} WHERE student_id = %s", (sid,))
    conn.execute("UPDATE p2_student SET live_epoch = %s WHERE student_id = %s", (epoch, sid))


def _record_verdict(conn, sid, unit_state, at, event_id, v1, row):
    details = [{"event_id": event_id}, {"event_id": event_id, "theta": unit_state.theta,
                                      "var": unit_state.var, "weight": row["weight"]}]
    with conn.cursor() as cursor:
        cursor.executemany(
            """INSERT INTO p2_shadow_verdicts (student_id, unit_id, at, rule, proven, detail)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            [(sid, unit_state.skill_id, at, rule, verdict, Jsonb(detail))
             for rule, verdict, detail in zip(("v1", "v2"), (v1, unit_state.status == mastery.PROVEN), details)],
        )


def record_submit(world, sid, topic, graded, answers, since, held):
    if not graded:
        return
    epoch, events, plan = _v1_events(world, sid, topic, graded, since, held)
    if not events:
        return
    by_item = {answer.item_id: answer for answer in reversed(answers)}
    in_plan = any(b["micro"] == topic for b in plan["week"]["blocks"])
    with connect() as conn:
        engine = open_engine(conn)
        with conn.transaction():
            _bind_live_epoch(conn, sid, epoch)
            for live, question, v1, review_day, rung in events:
                answer = by_item[live.item_id]
                at = live_at(live.timestamp_days)
                mode = "M4" if live.signal_type == "final_exam" else "M1"
                event = AnswerEvent(f"v1:{epoch}:{sid}:{live.event_id}", sid, question, live.raw_score >= 50, at,
                                    hints=answer.hints, time_spent_s=answer.seconds or None,
                                    expected_time_s=live.expected_time_mins * 60,
                                    source=engine.kg.source(question), mode=mode,
                                    confidence=getattr(answer, "confidence", None))
                due = live_at(review_day) if review_day is not None else None
                recall = conn.execute("SELECT avg(passed::int) FROM p2_review_shadow WHERE rung = %s", (rung,)).fetchone()[0]
                _, units = engine.record(event, {"in_plan": in_plan, "ladder_recall": float(recall) if recall is not None else None,
                                                 "review_due_at": due})
                for state, row in units:
                    _record_verdict(conn, sid, state, at, live.event_id, v1, row)
                if units and due is not None and due <= at:
                    conn.execute(
                        """INSERT INTO p2_review_shadow (review_id, rung, ladder_recall, fsrs_r, passed)
                           SELECT min(id), %s, %s, %s, %s FROM p2_answer_log WHERE event_id = %s""",
                        (rung, recall, units[0][1]["recall_before"], event.correct, event.event_id),
                    )
