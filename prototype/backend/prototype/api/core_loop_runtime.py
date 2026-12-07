"""The live learning engine: tech-2's CoreLoop (experiments/core_loop_final) mounted on the unified backend.

CoreLoop owns, for each (student, topic): which question to ask next, what a graded answer changes, when the topic
is proven (S2 Signal-Elo plus a fresh unaided confirm), and when it comes back for an FSRS-7 review. The host keeps
everything else: students, the catalogue, grading, the semester and week planner, the calendar.

How it is wired (docs: experiments/core_loop_final/README.md and the integration guide):
- Tables: `cl_*` from the package's schema.sql, plus `cl_attempt` (one issued question) here; both in db.migrate().
- Bank: every trusted, gradable, keyed question per topic (onboarding.trusted_items_by_micro), registered at start-up
  as Item("<topic>::<question>", topic, family, ...). Rows that drop out of the bank are deactivated. Whole families
  (one stem, or one standalone question) go to practice or holdout; holdouts are kept for the certifying check.
- Practice: POST /api/students/{sid}/blocks/{topic}/next issues one question (reusing an open one), and
  POST /api/students/{sid}/attempts/{id}/answer grades it on the server and records it once (idempotent on the id).
- One learning state: P1Store.planning_states() overlays CoreLoop's verdict on every topic CoreLoop has seen, so the
  planner, Today, Plan, You and the Professor all read the same "proven" and the same review dates. Topics CoreLoop
  has not seen yet keep their onboarding placement (historical status, never re-certified by the old ladder here).
- Reviews: CoreLoop's due reviews join the week's `reviews_due`.
- Nightly: `core_loop_nightly` (item calibration, FSRS-7 refit; run_if_due, once per night) on the job queue, daily key.

- Evidence from the host's other routes: rapid fire, the mock, the topic check and the daily deck grade as before and
  also call bridge(), which records the answer on the loop once (stable event id).
- Exams: PUT/GET /api/students/{sid}/exams and POST .../revision-plan wrap CoreLoop's exam timetable and revision plan.

P1_LEARNING_ENGINE=d017 turns all of this off (rollback): no overlay, the practice routes answer 409.
P1_PRACTISE=blocks sends the Arena practice desks back to their fixed set of questions (graded, no evidence to the loop
from the desk itself); the bridges and the loop routes stay on.
"""

from __future__ import annotations

import hashlib
import math
import logging
import os
import threading
import uuid
from contextlib import contextmanager
from datetime import UTC, date, datetime, time, timedelta
from typing import Annotated, Literal
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from experiments.core_loop_final import core as clcore
from experiments.core_loop_final.config import LoopConfig
from experiments.core_loop_final.core import AnswerEvent, Item
from experiments.core_loop_final.engine import CoreLoop
from experiments.core_loop_final.store import PgStore

from prototype.api import db

log = logging.getLogger(__name__)
os.environ.setdefault("CORE_LOOP_AUTO_NIGHTLY", "0")  # the host job below is the only nightly runner

SCHEMA = Path(__file__).resolve().parents[2].joinpath("experiments", "core_loop_final", "schema.sql")
ATTEMPT_SCHEMA = """
CREATE TABLE IF NOT EXISTS cl_attempt (
    attempt_id  text PRIMARY KEY,
    learner_id  text NOT NULL,
    skill_id    text NOT NULL,
    item_id     text NOT NULL,          -- CoreLoop item: <topic>::<question>
    resource_id text NOT NULL,          -- the catalogue item the browser renders
    question_id text NOT NULL,
    mode        text NOT NULL,
    model       text,
    p           double precision,
    reason      text,
    issued_at   timestamptz NOT NULL,
    hints       int NOT NULL DEFAULT 0,
    shown       boolean NOT NULL DEFAULT false,
    answered_at timestamptz,
    response    jsonb,
    result      jsonb
);
CREATE UNIQUE INDEX IF NOT EXISTS cl_attempt_one_open ON cl_attempt (learner_id, skill_id) WHERE answered_at IS NULL;
-- What the host said about a topic when CoreLoop first asked on it: a proof from onboarding placement or the old
-- engine is carried as history (never re-certified by CoreLoop, never invented as an FSRS card).
CREATE TABLE IF NOT EXISTS cl_carry (
    learner_id  text NOT NULL,
    skill_id    text NOT NULL,
    host_proven boolean NOT NULL,
    at          timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (learner_id, skill_id)
);
"""
# added after the first release: the kind of each hint shown ("nudge" first, "step" second), and the attempts of a retry
ATTEMPT_COLUMNS = """
ALTER TABLE cl_attempt ADD COLUMN IF NOT EXISTS hint_kinds jsonb NOT NULL DEFAULT '[]';
ALTER TABLE cl_attempt ADD COLUMN IF NOT EXISTS tries int NOT NULL DEFAULT 0;
ALTER TABLE cl_attempt ADD COLUMN IF NOT EXISTS first_response jsonb;
ALTER TABLE cl_attempt ADD COLUMN IF NOT EXISTS first_correct boolean;
ALTER TABLE cl_attempt ADD COLUMN IF NOT EXISTS hints_at_first int;
ALTER TABLE cl_attempt ADD COLUMN IF NOT EXISTS room text;  -- the Arena desk that asked it, so a sitting is recorded from its own attempts
"""
CARRY_DROP = (3, 0.5)  # a carried proof gives way after this many CoreLoop answers with a mastery score under this
HOLDOUT_SHARE = 4  # one family in four is kept for the certifying check, when a topic has at least three families
SEP = "::"


def engine_name() -> str:
    return "d017" if os.environ.get("P1_LEARNING_ENGINE", "core_loop").strip().lower() == "d017" else "core_loop"


def enabled() -> bool:
    return engine_name() == "core_loop"


def practise_mode() -> str:
    """P1_PRACTISE=blocks sends the Arena practice desk back to its fixed set of questions (graded, no evidence for
    the loop). Anything else: the desk asks one question at a time through the loop's routes."""
    return "blocks" if os.environ.get("P1_PRACTISE", "loop").strip().lower() == "blocks" else "loop"


def loop_desk() -> bool:
    return enabled() and practise_mode() == "loop"


def migrate(conn) -> None:
    """Called inside db.migrate()'s transaction; it commits."""
    conn.execute(SCHEMA.read_text(encoding="utf-8"))
    conn.execute(ATTEMPT_SCHEMA)
    conn.execute(ATTEMPT_COLUMNS)
    from experiments.core_loop_final.planner import store as planner_store

    planner_store.migrate(conn)  # the planner's own cl_p2_* tables (commits)


_KG_TABLES = ("kg_skill_material", "kg_notes", "kg_resources", "kg_edges")
_kg_ready: bool | None = None


def _catalogue_ok(conn) -> bool:
    """Resources come from the loop (P1_RESOURCES unset or 'loop') when the KG's material tables exist."""
    global _kg_ready
    if os.environ.get("P1_RESOURCES", "loop") != "loop":
        return False
    if _kg_ready is None:
        cols = ", ".join(f"to_regclass('{t}') IS NOT NULL AS {t}" for t in _KG_TABLES)
        row = conn.execute("SELECT " + cols).fetchone()
        _kg_ready = all(row.values()) if isinstance(row, dict) else all(row)
    return _kg_ready


def _plain(item_id):
    return item_id.split(SEP, 1)[-1] if isinstance(item_id, str) else item_id


class _HostLearning(CoreLoop.LearningAdapter):
    """The week planner names questions by their graph id; this host registers them in the loop as
    `<topic>::<question id>` (bank_items). Translate both ways, so the planner's picks match the bank."""

    def snapshot(self, learner_id, skill_ids, at):
        out = super().snapshot(learner_id, skill_ids, at)
        for row in out.values():
            if isinstance(row, dict) and row.get("seen_items"):
                row["seen_items"] = sorted({_plain(i) for i in row["seen_items"]})
        return out

    def pick(self, learner_id, skill_ids, at, *, excluded_item_ids=(), eligible_item_ids=None):
        skills = list(skill_ids)
        excluded = {*excluded_item_ids, *(f"{s}{SEP}{q}" for s in skills for q in excluded_item_ids)}
        eligible = None if eligible_item_ids is None else [f"{s}{SEP}{q}" for s in skills for q in eligible_item_ids]
        got = super().pick(learner_id, skills, at, excluded_item_ids=excluded, eligible_item_ids=eligible)
        if got and got.get("item_id"):
            got = {**got, "item_id": _plain(got["item_id"])}
        return got


class _HostLoop(CoreLoop):
    def learning_adapter(self):
        return _HostLearning(self)


def _make_loop(conn) -> CoreLoop:
    if not _catalogue_ok(conn):
        return _HostLoop(PgStore(conn))
    from experiments.core_loop_final.catalogue import PgCatalogue, prerequisites

    return _HostLoop(PgStore(conn), catalogue=PgCatalogue(conn), prereq_fn=lambda s: prerequisites(conn, s))


@contextmanager
def _loop():
    conn = db.connect(autocommit=False)
    try:
        yield _make_loop(conn), conn
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()


# ---------------------------------------------------------------------------------------------------- the clock
def now_for(w, sid: str) -> datetime:
    """The student's simulated clock (World.clock, in days) as an aware UTC time, anchored on the calendar's day 0,
    so the time machine and the calendar move CoreLoop's reviews too."""
    clock = w.clock(sid)
    with db.cursor() as cur:  # read only: the calendar writes its own row (and picks the cohort) on first use
        cur.execute("SELECT anchor_date FROM p1_calendar_settings WHERE student_id=%s", (sid,))
        r = cur.fetchone()
    if r:
        anchor = r["anchor_date"]
    else:
        from prototype.api import calendar_student

        anchor = calendar_student.today_date() - timedelta(days=math.floor(clock))
    return datetime.combine(anchor, time(9, 0), tzinfo=UTC) + timedelta(days=clock)


def _clock_days(w, sid: str, at: datetime) -> float:
    return w.clock(sid) + (at - now_for(w, sid)).total_seconds() / 86400.0


# ---------------------------------------------------------------------------------------------------- the bank
_bank_lock = threading.Lock()
_resource: dict[str, str] = {}  # CoreLoop item id -> catalogue item id


def _family_of(stems: dict[str, str | None], qid: str) -> str:
    return stems.get(qid) or qid


def _h(s: str) -> str:
    return hashlib.sha1(s.encode()).hexdigest()


def bank_items(w) -> list[Item]:
    from prototype.api import kg_read, onboarding

    per_topic = onboarding.trusted_items_by_micro(w)
    qids = sorted({i.question_id for items in per_topic.values() for i in items})
    stems: dict[str, str | None] = {}
    if qids:
        with db.cursor() as cur:
            cur.execute("SELECT id, stem_id FROM kg_questions WHERE id = ANY(%s)", (qids,))
            stems = {r["id"]: r["stem_id"] for r in cur.fetchall()}
    out: list[Item] = []
    mapping: dict[str, str] = {}
    for topic in sorted(per_topic):
        items = per_topic[topic]
        fams = sorted({_family_of(stems, i.question_id) for i in items}, key=_h)
        hold = set(fams[: max(1, len(fams) // HOLDOUT_SHARE)]) if len(fams) >= 3 else set()
        for i in items:
            k = kg_read.key_for(i.question_id)
            if k is None:
                continue
            row = k[1]
            fmt = row.get("format") or "mcq"
            opts = row.get("options") or []
            fam = _family_of(stems, i.question_id)
            cid = f"{topic}{SEP}{i.question_id}"
            mapping[cid] = i.item_id
            # the time a student should need: only where the graph has one (from the marks or the format's median), not
            # its placeholder; it turns on the loop's slow and rapid-guess signals for this question
            res = w.kg.resources.get(i.item_id)
            expected = res.minutes * 60_000.0 if res and res.time_basis != "default" and res.minutes > 0 else None
            out.append(Item(cid, topic, fam, fmt, len(opts) if fmt in ("mcq", "msq") else None,
                            row.get("difficulty"), "holdout" if fam in hold else "practice", expected))
    with _bank_lock:
        _resource.clear()
        _resource.update(mapping)
    return out


def reconcile(w) -> dict:
    """Register the live bank and deactivate rows that left it. Safe to run again (same inventory)."""
    items = bank_items(w)
    with _loop() as (loop, conn):
        added = loop.register_items(items)
        ids = [i.id for i in items]
        conn.execute("UPDATE cl_item SET active = false WHERE active AND NOT (item_id = ANY(%s))", (ids,))
    log.info("core loop bank: %d items (%d new) on %d topics", len(items), added, len({i.skill_id for i in items}))
    return {"items": len(items), "new": added, "topics": len({i.skill_id for i in items})}


def resource_of(item_id: str) -> str:
    return _resource.get(item_id) or item_id.split(SEP, 1)[-1]


# ---------------------------------------------------------------------------------------------------- one learning state
_gen: dict[str, int] = {}
_views: dict[str, tuple[tuple, dict]] = {}
_learners: set[str] | None = None  # students with any CoreLoop row; everyone else costs no query on a read
_learners_lock = threading.Lock()


def _known(sid: str) -> bool:
    global _learners
    if _learners is None:
        with _learners_lock:
            if _learners is None:
                try:
                    with db.cursor() as cur:
                        cur.execute("SELECT learner_id FROM cl_skill_state UNION SELECT learner_id FROM cl_carry")
                        _learners = {r["learner_id"] for r in cur.fetchall()}
                except Exception:  # noqa: BLE001  (an old database without the tables)
                    return False
    return sid in _learners


def touched(sid: str) -> None:
    """This student's CoreLoop state changed: drop the cached projection."""
    _known(sid)
    if _learners is not None:
        _learners.add(sid)
    _gen[sid] = _gen.get(sid, 0) + 1


def views_for(w, sid: str) -> dict[str, dict]:
    """CoreLoop's view of every topic this student has answered on, keyed by topic."""
    if not enabled() or not _known(sid):
        return {}
    now = now_for(w, sid)
    key = (_gen.get(sid, 0), now.date())
    hit = _views.get(sid)
    if hit and hit[0] == key:
        return hit[1]
    try:
        with _loop() as (loop, conn):
            out = {v["skill_id"]: v for v in loop.states(sid, now)}
            for r in conn.execute("SELECT skill_id, host_proven FROM cl_carry WHERE learner_id=%s", (sid,)).fetchall():
                out.setdefault(r["skill_id"], {"skill_id": r["skill_id"], "status": "new", "answers": 0, "lapses": 0,
                                               "mastery_score": 0.0, "review_due_at": None, "review_due_now": False,
                                               "pending": None})["carried"] = r["host_proven"]
    except Exception:  # noqa: BLE001  (tables missing in an old test DB: the host state stands)
        log.warning("core loop states unavailable", exc_info=True)
        out = {}
    _views[sid] = (key, out)
    return out


def overlay(w, sid: str, states: dict) -> dict:
    """The host's planning states with CoreLoop's verdict on every topic it has asked on. Proven means CoreLoop
    certified it, or the topic was already proven when CoreLoop first asked (onboarding placement, the old engine)
    and CoreLoop has not since seen clear evidence against it (CARRY_DROP) or a lapse. Nothing else certifies: the
    old engine's own proof rule no longer moves a topic CoreLoop has seen. A proven topic's next review is
    CoreLoop's FSRS date."""
    cl = views_for(w, sid)
    if not cl:
        return states
    out = dict(states)
    for topic, v in cl.items():
        s = out.get(topic)
        if s is None:
            continue
        n, bar = CARRY_DROP
        carried = bool(v.get("carried")) and not v["lapses"] and not (v["answers"] >= n and v["mastery_score"] < bar)
        upd = {"proficiency_demonstrated": v["status"] == "proven" or carried}
        if v["status"] == "proven" and v["review_due_at"]:
            upd["next_review_day"] = round(_clock_days(w, sid, datetime.fromisoformat(v["review_due_at"])), 3)
        out[topic] = s.model_copy(update=upd)
    return out


def due_topics(w, sid: str) -> list[str]:
    return [t for t, v in views_for(w, sid).items()
            if v["status"] == "proven" and (v["review_due_now"] or v["pending"] == clcore.REVIEW_CONFIRM)]


# ---------------------------------------------------------------------------------------------------- nightly
NIGHTLY = "core_loop_nightly"


def nightly(key: str, payload: dict) -> dict:
    """The day's jobs (keyed by date), then the next day's run queued. A failure raises, so the queue retries it;
    each job adopts a new version only when its guard passes, so a rerun is safe."""
    from experiments.core_loop_final import nightly as jobs_nightly
    from prototype.api import jobs

    conn = db.connect(autocommit=True)
    try:
        out = jobs_nightly.run_if_due(PgStore(conn))  # takes its own lock and writes a marker row
    finally:
        conn.close()
    cfg = LoopConfig()  # the next run: nightly_hour tomorrow, in nightly_tz (the loop's own night boundary)
    tz = ZoneInfo(cfg.nightly_tz)
    nxt = datetime.now(tz).date() + timedelta(days=1)
    secs = (datetime.combine(nxt, time(cfg.nightly_hour, 0), tzinfo=tz) - datetime.now(tz)).total_seconds()
    jobs.enqueue(NIGHTLY, nxt.isoformat(), delay_s=max(60.0, secs))
    return out


def _register_jobs() -> None:
    from prototype.api import jobs

    jobs.handler(NIGHTLY)(nightly)


_register_jobs()


def start(w) -> None:
    """Start-up, after the world exists: the bank, then the daily job."""
    if not enabled():
        return
    try:
        reconcile(w)
    except Exception:  # noqa: BLE001
        log.exception("core loop bank reconcile failed; practice routes will say so")
    try:
        from prototype.api import jobs

        jobs.enqueue(NIGHTLY, date.today().isoformat(), delay_s=600)
    except Exception:  # noqa: BLE001
        log.warning("core loop nightly not scheduled", exc_info=True)


def status() -> dict:
    out = {"engine": engine_name()}
    if not enabled():
        return out
    try:
        with _loop() as (loop, conn):
            n = conn.execute("SELECT count(*) AS n, count(DISTINCT skill_id) AS t FROM cl_item WHERE active").fetchone()
            f = conn.execute("SELECT count(*) FILTER (WHERE fam >= 3) AS provable, count(*) FILTER (WHERE fam < 2)"
                             " AS thin FROM (SELECT skill_id, count(DISTINCT family) AS fam FROM cl_item WHERE active"
                             " GROUP BY skill_id) x").fetchone()
            # provable: enough families for two clean practice families plus a held-out confirm; thin: one family
            out.update(items=n["n"], topics=n["t"], provable_topics=f["provable"], thin_topics=f["thin"], versions={"items": loop.v.item_version, "fsrs": loop.v.fsrs_version})
    except Exception as e:  # noqa: BLE001
        out["error"] = type(e).__name__
    return out


# ---------------------------------------------------------------------------------------------------- the host's evidence
def hint_kinds_for(hints: int) -> tuple[str, ...]:
    """The kind of each hint rung shown: rung 1 is a nudge, rung 2 a worked step, rung 3 (the solution step) a step."""
    return tuple("nudge" if r == 1 else "step" for r in range(1, max(0, min(hints, 3)) + 1))


def ensure_carry(conn, w, sid: str, topic: str) -> None:
    """Remember what the host said about this topic before CoreLoop first sees it (a proof carried as history)."""
    host = w.states(sid).get(topic)
    conn.execute("INSERT INTO cl_carry (learner_id, skill_id, host_proven) VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
                 (sid, topic, bool(host and host.proficiency_demonstrated)))


def bridge(w, sid: str, topic: str, question_id: str, *, source: str, key: str, correct: bool | None,
           shown: bool = False, hints: int = 0, seconds: float | None = None, mode: str = clcore.PRACTICE,
           timed: bool = False) -> dict | None:
    """Server-side evidence for an answer a host route already graded (rapid fire, mock, topic check, daily deck).
    The event id is the source, the student, the question and `key` (what makes this answer this one, e.g. a digest
    of the response and time), so the same request sent twice lands once. A reveal is recorded as a give-up; a held
    question and a question that is not in the bank record nothing. Never raises: the grade is already saved."""
    if not enabled() or correct is None and not shown:
        return None
    try:
        from prototype.api import flags

        item_id = f"{topic}{SEP}{question_id}"
        now = now_for(w, sid)
        key = f"{key}:d{math.floor(w.clock(sid))}"  # a retake on another student day is a new answer
        with _loop() as (loop, conn):
            conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (f"cl:{sid}",))
            it = conn.execute("SELECT active FROM cl_item WHERE item_id=%s", (item_id,)).fetchone()
            if not it or not it["active"] or question_id in flags.held_questions(sid):
                return None
            ensure_carry(conn, w, sid, topic)
            view = loop.record_answer(AnswerEvent(
                f"bridge:{source}:{sid}:{item_id}:{key}", sid, topic, item_id, now, mode,
                first_correct=False if shown else bool(correct), final_correct=False if shown else bool(correct),
                attempts=0 if shown else 1, hints_before_first=hints, hint_kinds=hint_kinds_for(hints),
                revealed=shown, active_ms=int(seconds * 1000) if seconds else None, timed=timed))
        touched(sid)
        return view
    except Exception:  # noqa: BLE001
        log.warning("core loop: could not record a %s answer", source, exc_info=True)
        return None


def digest(*parts) -> str:
    return _h("|".join(str(p) for p in parts))[:16]


# ---------------------------------------------------------------------------------------------------- rooms
def room_next(w, sid: str, skills: list[str]) -> str | None:
    """The topic the loop would ask on next among these skills (step 4.2): its due reviews first (only those on this
    list), then the first unproven one whose prerequisites on the list are proven or above the bar, a stuck one set aside."""
    import copy

    now = now_for(w, sid)
    with _loop() as (loop, conn):
        have = {r["skill_id"] for r in conn.execute("SELECT DISTINCT skill_id FROM cl_item WHERE active AND skill_id = ANY(%s)",
                                                    (skills,)).fetchall()}
        ordered = [s for s in skills if s in have]
        if not ordered:
            return None
        prereqs = {}
        for s in ordered:
            try:
                prereqs[s] = [p for p in w.kg.prereqs(s) if p in have]
            except Exception:  # noqa: BLE001  (a topic the graph does not know: no prerequisites)
                prereqs[s] = []
        here = copy.copy(loop)
        here.due_reviews = lambda learner, at: [d for d in CoreLoop.due_reviews(loop, learner, at) if d["skill_id"] in have]
        return here.next_skill(sid, ordered, prereqs, now)


# ---------------------------------------------------------------------------------------------------- routes
router = APIRouter(prefix="/api/students", tags=["core-loop"])


def _world_sid(sid: str):
    from prototype.api.main import _sid, world

    return world(), _sid(sid)


def _need_on():
    if not enabled():
        raise HTTPException(409, "the CoreLoop engine is switched off (P1_LEARNING_ENGINE=d017)")


def _allowed(w, sid: str, topic: str, room: str | None = None) -> bool:
    from prototype.api import arena, views

    if topic in views_for(w, sid):  # already asking on it: a pending confirm or review stays reachable
        return True
    if room:  # a practice desk's own topics (the plan desk's are the plan's)
        try:
            if topic in arena._practice(room, sid)["skills"]:
                return True
        except HTTPException:
            pass
    wk = views.week(w, sid)
    return topic in {b["topic"] for b in wk["blocks"]} or topic in set(wk.get("reviews_due") or [])


def _attempt_out(row: dict) -> dict:
    from prototype.api import kg_read

    return {"attempt_id": row["attempt_id"], "topic": row["skill_id"], "mode": row["mode"], "reason": row["reason"],
            "hints": row["hints"], "tries": row["tries"], "retry": row["tries"] > 0,
            "question": kg_read.item_public(row["resource_id"])}


@router.get("/{sid}/learning")
def learning(sid: str) -> dict:
    """CoreLoop's state for every topic this student has answered on, and the reviews due now."""
    from prototype.api.explain import topic_name

    w, sid = _world_sid(sid)
    now = now_for(w, sid)
    vs = views_for(w, sid)
    return {"engine": engine_name(), "now": now.isoformat(),
            "topics": [{**v, "name": topic_name(t)} for t, v in sorted(vs.items())],
            "reviews_due": [{"topic": t, "name": topic_name(t)} for t in due_topics(w, sid)]}


# ---------------------------------------------------------------------------------------------------- exams
class ExamIn(BaseModel):
    id: str = Field(min_length=1, max_length=80)
    course_id: str = Field(min_length=1, max_length=40)
    starts_at: datetime
    ends_at: datetime


class ExamTimetableIn(BaseModel):
    exams: list[ExamIn] = Field(min_length=1, max_length=40)
    target_grade: Literal["A", "B", "C"] | None = None


class RevisionPlanIn(BaseModel):
    target_grade: Literal["A", "B", "C"] | None = None
    available_minutes_by_date: dict[date, Annotated[int, Field(ge=0, le=1440)]] | None = None
    at: datetime | None = None


@contextmanager
def _kg():
    """The knowledge graph on its own connection: KG reads tuple rows, the loop's store reads dict rows."""
    import psycopg
    from psycopg.rows import tuple_row

    from experiments.core_loop_final.planner.store import KG
    from prototype.api.config import get_p1_settings

    with psycopg.connect(get_p1_settings().database_url, row_factory=tuple_row) as kg_conn:
        yield KG(kg_conn)


def _local(at: datetime) -> datetime:
    """A time in the academic calendar's timezone; a naive time is taken to be local already."""
    from experiments.core_loop_final.planner.calendar_plan import TIMEZONE

    return at.replace(tzinfo=TIMEZONE) if at.tzinfo is None else at.astimezone(TIMEZONE)


@router.put("/{sid}/exams")
def save_exams(sid: str, body: ExamTimetableIn) -> dict:
    """Replace the exam timetable (and the target grade, when sent). A time without a zone is the academic calendar's
    local time. Every exam must be on a course the knowledge graph has topics for."""
    from pydantic import ValidationError

    from experiments.core_loop_final.revision import Exam

    _need_on()
    w, sid = _world_sid(sid)
    try:
        exams = [Exam(id=e.id, course_id=e.course_id, starts_at=_local(e.starts_at), ends_at=_local(e.ends_at))
                 for e in body.exams]
    except ValidationError as exc:
        raise HTTPException(422, str(exc)) from exc
    with _kg() as kg:
        known = {c for c in {e.course_id for e in exams} if kg.course_skills(c)}
    with _loop() as (loop, _):
        try:
            return loop.save_exam_timetable(sid, exams, body.target_grade, now_for(w, sid), known_courses=known)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc


@router.get("/{sid}/exams")
def get_exams(sid: str) -> dict:
    _need_on()
    _, sid = _world_sid(sid)
    with _loop() as (loop, _):
        return loop.exam_timetable(sid)


@router.post("/{sid}/revision-plan")
def revision_plan(sid: str, body: RevisionPlanIn) -> dict:
    """The day-by-day revision plan for the saved exams, from the skill states, the target grade and the study time.
    Read-only."""
    from experiments.core_loop_final.revision import course_topics

    _need_on()
    w, sid = _world_sid(sid)
    at = _local(body.at) if body.at else _local(now_for(w, sid))
    with _kg() as kg, _loop() as (loop, _):
        try:
            return loop.revision_plan_for(sid, at, lambda ids: course_topics(kg, ids), prereqs_fn=kg.prereqs,
                                          availability=body.available_minutes_by_date, target_grade=body.target_grade)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc


@router.post("/{sid}/blocks/{topic}/next")
def next_question(sid: str, topic: str, room: str | None = None) -> dict:
    """One question for this topic: the open one if there is one (a reload gets the same question), else CoreLoop's
    pick. `question` is null with a `reason` when there is nothing to ask (proven and not due, or no questions)."""
    _need_on()
    w, sid = _world_sid(sid)
    if not _allowed(w, sid, topic, room):
        raise HTTPException(409, "that topic isn't in this week's plan or due a review; reload the week")
    now = now_for(w, sid)
    with _loop() as (loop, conn):
        conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (f"cl:{sid}",))
        ensure_carry(conn, w, sid, topic)
        row = conn.execute("SELECT * FROM cl_attempt WHERE learner_id=%s AND skill_id=%s AND answered_at IS NULL",
                           (sid, topic)).fetchone()
        if row:
            active = conn.execute("SELECT active FROM cl_item WHERE item_id=%s", (row["item_id"],)).fetchone()
            if active and active["active"]:
                if room and row["room"] is None:
                    conn.execute("UPDATE cl_attempt SET room=%s WHERE attempt_id=%s", (room, row["attempt_id"]))
                return {**_attempt_out(row), "resumed": True}
            # the question left the bank since it was issued: close it without evidence
            conn.execute("UPDATE cl_attempt SET answered_at=%s, result=%s WHERE attempt_id=%s",
                         (now, Jsonb({"stale": True}), row["attempt_id"]))
        touched(sid)
        d = loop.next_question(sid, topic, now)
        if d.item_id is None:
            return {"attempt_id": None, "topic": topic, "mode": d.mode, "reason": d.reason, "question": None}
        rid = resource_of(d.item_id)
        from prototype.api import kg_read

        row = conn.execute(
            "INSERT INTO cl_attempt (attempt_id, learner_id, skill_id, item_id, resource_id, question_id, mode, model,"
            " p, reason, issued_at, room) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *",
            (uuid.uuid4().hex, sid, topic, d.item_id, rid, kg_read.question_id(rid), d.mode, d.model, d.p, d.reason,
             now, room)).fetchone()
        return {**_attempt_out(row), "resumed": False, "resources": _recommend(loop, sid, topic, now)}


def _recommend(loop, sid: str, topic: str, now) -> list[dict]:
    try:
        return loop.recommend(sid, topic, now)
    except Exception:  # noqa: BLE001  (a missing resource never blocks a question)
        log.warning("core loop: no resources for %s", topic, exc_info=True)
        return []


class ResourceActionIn(BaseModel):
    topic: str = Field(min_length=1, max_length=200)
    trigger: str = Field("on_request", max_length=40)
    action: Literal["opened", "completed", "dismissed"]
    event_id: str | None = Field(None, max_length=200)


@router.post("/{sid}/resources/{resource_id}/event")
def resource_event(sid: str, resource_id: str, body: ResourceActionIn) -> dict:
    """The student opened, finished or dismissed a lesson the loop offered. Opened and completed lessons count as help
    on the next answer on that topic; a dismissed one is not offered again. The same event_id twice is logged once."""
    from experiments.core_loop_final.resources import ResourceEvent

    _need_on()
    w, sid = _world_sid(sid)
    now = now_for(w, sid)
    eid = body.event_id or f"{sid}:{body.topic}:{resource_id}:{body.action}:{now.isoformat(timespec='minutes')}"
    with _loop() as (loop, _conn):
        logged = loop.log_resource_action(ResourceEvent(event_id=eid, learner_id=sid, skill_id=body.topic,
                                                        resource_id=resource_id, trigger=body.trigger,
                                                        action=body.action, at=now))
    touched(sid)
    return {"logged": logged, "event_id": eid}


@router.get("/{sid}/learning/behaviour")
def learning_behaviour(sid: str) -> dict:
    """The loop's behaviour summary for this student (totals, per topic, repeated misses, pace to proof)."""
    _need_on()
    w, sid = _world_sid(sid)
    with _loop() as (loop, _conn):
        return loop.behaviour(sid, now_for(w, sid))


class HintReq(BaseModel):
    rung: int = Field(1, ge=1, le=3)


def _hints_of(conn, attempt_id: str, sid: str) -> int:
    r = conn.execute("SELECT hints FROM cl_attempt WHERE attempt_id=%s AND learner_id=%s", (attempt_id, sid)).fetchone()
    return r["hints"] if r else 0


@router.post("/{sid}/attempts/{attempt_id}/hint")
def attempt_hint(sid: str, attempt_id: str, body: HintReq) -> dict:
    """A stored hint (rungs 1-2) or the first solution step (rung 3), counted on the attempt before any answer."""
    from prototype.api import kg_read

    _need_on()
    _, sid = _world_sid(sid)
    with _loop() as (_, conn):
        # the kind of every rung shown so far (nudge, then step), kept beside the count for the mastery rule
        row = conn.execute("UPDATE cl_attempt SET hints = GREATEST(hints, %s), hint_kinds = %s WHERE attempt_id=%s"
                           " AND learner_id=%s AND answered_at IS NULL AND shown = false"
                           " RETURNING *", (body.rung, Jsonb(list(hint_kinds_for(max(body.rung, _hints_of(conn, attempt_id, sid))))),
                                            attempt_id, sid)).fetchone()
    if row is None:
        raise HTTPException(404, "no open question with that id")
    text = kg_read.stored_hint(row["resource_id"], body.rung)
    if not text:
        steps = kg_read.solution_steps(row["resource_id"]) or []
        text = steps[0] if steps else None
    return {"rung": body.rung, "text": text}


class AttemptAnswer(BaseModel):
    response: int | list[int] | str | None = None
    seconds: float = Field(0, ge=0)  # time on this question only, as the page counted it (idle time left out)
    shown: bool = False  # "Show me": the student gave up. Recorded as a reveal, never as a right answer
    session: str | None = None
    changed: bool = False  # the student changed the chosen answer before submitting (a mastery signal)


def _same(a, b) -> bool:
    return (a or None) == (b or None)


def _retry_reply(row: dict, hints: int) -> dict:
    """A wrong first try in practice: the question stays open for one more go. Nothing is recorded yet and the answer
    is not shown."""
    return {"attempt_id": row["attempt_id"], "topic": row["skill_id"], "mode": row["mode"], "correct": False,
            "retry": True, "final": False, "shown": False, "held": False, "recorded": False, "certified": False,
            "state": None, "hints": hints, "tries": 1}


@router.post("/{sid}/attempts/{attempt_id}/answer")
def answer(sid: str, attempt_id: str, body: AttemptAnswer) -> dict:
    """Grade on the server and record the answer once, with every signal the mastery rule reads: the first and the
    final result and the number of tries (a wrong first try in practice may be retried once), the hints before the
    first try and their kinds, a reveal ("show me" is recorded as a give-up with the first try missed), and the
    time on the first try. The same answer sent again returns the first result; a different one for an answered
    question is a 409."""
    from prototype.api import behaviour, flags, grading, kg_read, planlog, views
    from prototype.api.explain import topic_name

    _need_on()
    w, sid = _world_sid(sid)
    now = now_for(w, sid)
    proven_before = views.proven_set(w, sid)
    with _loop() as (loop, conn):
        conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (f"cl:{sid}",))
        row = conn.execute("SELECT * FROM cl_attempt WHERE attempt_id=%s AND learner_id=%s FOR UPDATE",
                           (attempt_id, sid)).fetchone()
        if row is None:
            raise HTTPException(404, "no question with that id")
        if row["answered_at"] is not None:
            if (row["result"] or {}).get("stale"):
                raise HTTPException(409, "that question was retired; ask for the next one")
            if _same((row["response"] or {}).get("response"), body.response):
                return {**row["result"], "duplicate": True}
            raise HTTPException(409, "that question was already answered")
        qid = row["question_id"]
        k = kg_read.key_for(qid)
        held = qid in flags.held_questions(sid)
        shown = body.shown or row["shown"]
        tried = row["tries"] > 0  # one wrong first try is already on the attempt
        first = row["first_response"] or {}
        hints = row["hints_at_first"] if tried else row["hints"]  # hints after the first try are not "before" it
        kinds = tuple((row["hint_kinds"] or [])[:hints])
        first_ms = int((first.get("seconds") if tried else body.seconds) * 1000) or None
        correct = None if (k is None or shown) else grading.grade(k[0], body.response)
        if (correct is not None and tried and not shown and _same(first.get("response"), body.response)
                and body.response is not None):
            return _retry_reply(row, hints)  # the first try sent again: still open for the retry
        if (correct is False and not tried and not held and row["mode"] == clcore.PRACTICE
                and not shown):
            conn.execute("UPDATE cl_attempt SET tries=1, first_correct=false, hints_at_first=hints,"
                         " first_response=%s WHERE attempt_id=%s",
                         (Jsonb({"response": body.response, "seconds": body.seconds}), attempt_id))
            return _retry_reply(row, row["hints"])
        first_ok = False if (shown or tried) else bool(correct)
        view = None
        if (correct is not None or (shown and k is not None)) and not held:
            view = loop.record_answer(AnswerEvent(
                attempt_id, sid, row["skill_id"], row["item_id"], now, row["mode"], first_correct=first_ok,
                final_correct=bool(correct), attempts=row["tries"] + (0 if shown else 1), hints_before_first=hints,
                hint_kinds=kinds, revealed=bool(shown), active_ms=first_ms, answer_changed=body.changed))
        result = {"attempt_id": attempt_id, "topic": row["skill_id"], "mode": row["mode"], "correct": correct,
                  "shown": shown, "held": held, "recorded": view is not None, "retry": False, "final": True,
                  "first_correct": first_ok, "attempts": row["tries"] + (0 if shown else 1),
                  "certified": bool(view and view.get("certified")),
                  "state": {k2: view.get(k2) for k2 in ("status", "retention", "pending", "stage", "mastery_score",
                                                         "review_due_at", "lapses", "level", "advanced_at",
                                                         "advanced_score", "mastery_engine", "stuck")} if view else None,
                  "level": view.get("level") if view else None,
                  "resources": view.get("resources", []) if view else [],
                  **kg_read.item_reveal(row["resource_id"])}
        conn.execute("UPDATE cl_attempt SET answered_at=%s, response=%s, result=%s WHERE attempt_id=%s",
                     (now, Jsonb({"response": body.response, "seconds": body.seconds}), Jsonb(result), attempt_id))
    touched(sid)
    behaviour.record(sid, "answer_given", body.session, item=row["resource_id"], correct=correct, seconds=body.seconds,
                     attempts=row["tries"] + 1, hints=row["hints"], dont_know=False, shown=shown)
    replan = None
    if result["recorded"]:
        from prototype.api import core_loop_planner

        # The core loop's week planner re-plans once for this answer (the attempt id is the event id; a retry does
        # not plan twice). Off or failed, the next week read plans for the new answer.
        core_loop_planner.replan_after_answer(w, sid, attempt_id, row["skill_id"], row["item_id"], body.seconds)
        # The host's planner keeps its own evidence log (minutes, pacing); proof comes from CoreLoop through the overlay.
        try:
            it = {"id": row["resource_id"], "activity": "quiz_item", "minutes": max(1, round(body.seconds / 60))}
            if hasattr(w.store, "forget_cached"):
                w.store.forget_cached(sid)
            replan = w.submit_block(sid, row["skill_id"], [{"item": it, "correct": bool(correct), "attempts": 1 + row["hints"] + row["tries"],
                                                            "minutes": round(body.seconds / 60.0, 2)}])
            planlog.record(w, sid, replan, origin="evidence", kind="evidence", control="log_only")
        except Exception:  # noqa: BLE001  (the grade is saved; the plan catches up on the next answer)
            log.warning("core loop: re-plan after answer failed", exc_info=True)
            replan = {"changed": False, "pending_refresh": True}
    result["changed"] = bool(replan and replan.get("changed"))
    result["version"] = replan.get("version") if replan else None
    result["proven_now"] = [{"id": t, "name": topic_name(t)} for t in sorted(views.proven_set(w, sid) - proven_before)]
    with db.cursor() as cur:
        cur.execute("UPDATE cl_attempt SET result=%s WHERE attempt_id=%s", (Jsonb(result), attempt_id))
    return result


def reset_learners(sids: list[str] | None = None) -> None:
    """Lab reset: clear CoreLoop's learner state, issued questions and answer log (all, or these students)."""
    with db.cursor() as cur:
        for t in ("cl_attempt", "cl_carry", "cl_skill_state", "cl_answer_log", "cl_learner", "cl_resource_event", "cl_week_plan",
              "cl_week_event", "cl_week_session_event", "cl_week_availability", "cl_exam", "cl_revision_target"):
            if sids is None:
                cur.execute(f"DELETE FROM {t}")
            else:
                cur.execute(f"DELETE FROM {t} WHERE learner_id = ANY(%s)", (sids,))
    global _learners
    _gen.clear()
    _views.clear()
    _learners = None
