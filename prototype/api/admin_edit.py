"""p1.1 C1: admin edits that take effect (PS 6.1).

Every edit here goes through the engine, so the students it touches are re-planned with the T7 admin-edit reason,
and every edit leaves one row in `p1_admin_edits` (what, before, after, when, who was re-planned). An invalid edit is
refused with a plain message and changes nothing.

Edits cover a student's profile, a score, a course, a question and an academic record.

Edits made in the database viewer (Adminer) bypass this API, and the planner's graph and the students' beliefs and
plans are derived in memory. So triggers queue each changed value in `p1_edit_queue` (skipped for this module's and the
engine's own writes, which set `funda.api_edit`): kg_courses (name, credits), kg_questions (text), kg_answers (key),
and, since the engine store moved to Postgres (6.4), engine.students (profile_json) and engine.evidence_log
(payload_json, a score). Every API request first checks the queue (`sync_pending`, one indexed query) and, when
something is open, `sync()` reprocesses it before the request reads anything: the same validation, the same re-plan,
the same audit row as the API path. A value that fails validation is put back (T186). Academic-record viewer edits use
the `academic_record_current` view and a student-scoped queue, with the same validation and replan as the record API
(T198).

A reset (admin) restores the engine's own state. Edits written to the kg_* tables are undone by `sync()` too: it
sees that the engine's log no longer holds the edit and writes the `before` value back.
"""

from __future__ import annotations

import json
import math
import threading
import time
from decimal import Decimal

from fastapi import APIRouter, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field, ValidationError

from experiments.prototype_1_3.orchestrator import PlanInvalid

from prototype.api import academic_record, db, grading, kg_read, reasons
from prototype.api.engine import World, world
from prototype.api.pgshim import PgConn

router = APIRouter(tags=["admin edits"])  # mounted under /api/admin by admin.router

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_admin_edits (
  id bigserial PRIMARY KEY,
  at timestamptz NOT NULL DEFAULT now(),
  source text NOT NULL,               -- admin (this API) | database (the viewer, via the trigger)
  kind text NOT NULL,                 -- student | score | course | question | record
  target text NOT NULL,
  what text NOT NULL,                 -- one plain line
  before jsonb, after jsonb,
  replans jsonb NOT NULL DEFAULT '[]'::jsonb,   -- [{student, status, version}] for every student checked
  status text NOT NULL DEFAULT 'applied',       -- applied | refused | reverted
  message text
);
CREATE TABLE IF NOT EXISTS p1_edit_queue (
  id bigserial PRIMARY KEY,
  at timestamptz NOT NULL DEFAULT now(),
  table_name text NOT NULL, row_id text NOT NULL, col text NOT NULL,
  old_value text, new_value text,
  processed_at timestamptz
);
CREATE INDEX IF NOT EXISTS p1_edit_queue_open ON p1_edit_queue (id) WHERE processed_at IS NULL;
CREATE TABLE IF NOT EXISTS p1_retired_questions (
  question_id text PRIMARY KEY,
  items jsonb NOT NULL DEFAULT '[]'::jsonb,     -- the catalogue items taken out, so un-retiring puts them back
  at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS p1_feed (               -- the live feed: each event once, in the order it was noticed
  seq bigserial PRIMARY KEY,
  kind text NOT NULL, src_key text NOT NULL, src_n bigint NOT NULL DEFAULT 0,
  student_id text, day double precision,
  at timestamptz NOT NULL DEFAULT now(),
  text text NOT NULL,
  data jsonb NOT NULL DEFAULT '{}'::jsonb,
  UNIQUE (kind, src_key)
);
CREATE OR REPLACE FUNCTION p1_kg_edit_queue() RETURNS trigger AS $f$
DECLARE o jsonb := to_jsonb(OLD); n jsonb := to_jsonb(NEW); c text;
BEGIN
  IF coalesce(current_setting('funda.api_edit', true), '') = 'on' THEN RETURN NEW; END IF;
  FOREACH c IN ARRAY TG_ARGV LOOP
    IF o->c IS DISTINCT FROM n->c THEN
      INSERT INTO p1_edit_queue (table_name, row_id, col, old_value, new_value)
      VALUES (TG_TABLE_NAME, coalesce(n->>'id', n->>'question_id'), c, o->>c, n->>c);
    END IF;
  END LOOP;
  RETURN NEW;
END $f$ LANGUAGE plpgsql;
DROP TRIGGER IF EXISTS p1_kg_courses_edit ON kg_courses;
CREATE TRIGGER p1_kg_courses_edit AFTER UPDATE ON kg_courses FOR EACH ROW EXECUTE FUNCTION p1_kg_edit_queue('name', 'credits');
DROP TRIGGER IF EXISTS p1_kg_questions_edit ON kg_questions;
CREATE TRIGGER p1_kg_questions_edit AFTER UPDATE ON kg_questions FOR EACH ROW EXECUTE FUNCTION p1_kg_edit_queue('question_text');
DROP TRIGGER IF EXISTS p1_kg_answers_edit ON kg_answers;
CREATE TRIGGER p1_kg_answers_edit AFTER UPDATE ON kg_answers FOR EACH ROW EXECUTE FUNCTION p1_kg_edit_queue('answer');
"""

# T186: the engine's store (schema `engine`, 6.4) holds the profiles and the scores. The engine writes through pgshim,
# whose connections set funda.api_edit, so only an outside write (the viewer) is queued. TG_ARGV: (key column, value
# column); NEW is read as jsonb because PL/pgSQL can't name a column one of the two tables lacks. `SET search_path FROM
# CURRENT` pins the queue's schema: Adminer sets its own search_path when you browse schema `engine`.
ENGINE_TRIGGERS = """
CREATE OR REPLACE FUNCTION p1_engine_edit_queue() RETURNS trigger SET search_path FROM CURRENT AS $f$
DECLARE o jsonb := to_jsonb(OLD); n jsonb := to_jsonb(NEW);
BEGIN
  IF coalesce(current_setting('funda.api_edit', true), '') = 'on' THEN RETURN NEW; END IF;
  INSERT INTO p1_edit_queue (table_name, row_id, col, old_value, new_value)
  VALUES (TG_TABLE_SCHEMA || '.' || TG_TABLE_NAME, n->>TG_ARGV[0], TG_ARGV[1], o->>TG_ARGV[1], n->>TG_ARGV[1]);
  RETURN NEW;
END $f$ LANGUAGE plpgsql;
DROP TRIGGER IF EXISTS p1_engine_students_edit ON engine.students;
CREATE TRIGGER p1_engine_students_edit AFTER UPDATE OF profile_json ON engine.students FOR EACH ROW
  WHEN (OLD.profile_json IS DISTINCT FROM NEW.profile_json) EXECUTE FUNCTION p1_engine_edit_queue('student_id', 'profile_json');
DROP TRIGGER IF EXISTS p1_engine_evidence_edit ON engine.evidence_log;
CREATE TRIGGER p1_engine_evidence_edit AFTER UPDATE OF payload_json ON engine.evidence_log FOR EACH ROW
  WHEN (OLD.payload_json IS DISTINCT FROM NEW.payload_json) EXECUTE FUNCTION p1_engine_edit_queue('event_id', 'payload_json');
"""
ENGINE_TRIGGER_NAMES = ("p1_engine_students_edit", "p1_engine_evidence_edit")

_lock = threading.RLock()
_state = {"kg": None, "at": 0.0}
SYNC_EVERY = 1.0  # seconds: how often an admin read looks at the queue


def _world() -> World:
    return world()


def _num(x):
    return float(x) if isinstance(x, Decimal) else x


# ---------------------------------------------------------------- writing kg_* as the API (the trigger stays quiet)

def _pg_write(stmts: list[tuple[str, tuple]]) -> None:
    with db.connect(autocommit=False) as conn:
        conn.execute("SELECT set_config('funda.api_edit', 'on', true)")
        for sql, args in stmts:
            conn.execute(sql, args)
        conn.commit()


def _refresh_caches() -> None:
    """The graph's readers keep rows in memory: let them read again."""
    from prototype.api import onboarding

    kg_read._ROWS = None
    kg_read.course_names.cache_clear()
    onboarding._items_by_micro.cache_clear()


def _ensure_engine_triggers() -> None:
    """Install the engine-table triggers when they are missing: the engine schema appears after db.migrate, and a reset
    drops and rebuilds its tables (and their triggers). One catalogue read when they are there."""
    with db.cursor() as cur:
        cur.execute("SELECT to_regclass('engine.students') IS NOT NULL AND to_regclass('engine.evidence_log') IS NOT NULL AS ok, "
                    "(SELECT count(*) FROM pg_trigger WHERE NOT tgisinternal AND tgname = ANY(%s)) AS n",
                    (list(ENGINE_TRIGGER_NAMES),))
        r = cur.fetchone()
    if r["ok"] and r["n"] < len(ENGINE_TRIGGER_NAMES):
        with db.connect(autocommit=False) as conn:
            conn.execute(ENGINE_TRIGGERS)
            conn.commit()


def sync_pending() -> None:
    """Called before every API request (main.py): one indexed query; the full sync only when a viewer edit is waiting,
    so the request reads the new value. Never raises."""
    try:
        with db.cursor() as cur:
            cur.execute("SELECT EXISTS (SELECT 1 FROM p1_edit_queue WHERE processed_at IS NULL) AS pending, "
                        "(SELECT count(*) FROM pg_trigger WHERE NOT tgisinternal AND tgname = ANY(%s)) AS n",
                        (list(ENGINE_TRIGGER_NAMES),))
            r = cur.fetchone()
        if r["n"] < len(ENGINE_TRIGGER_NAMES):
            _ensure_engine_triggers()
        if r["pending"]:
            sync(force=True)
    except Exception:  # noqa: BLE001 - a request must not fail because the queue check did
        import logging

        logging.getLogger("funda.admin_edit").exception("sync_pending failed")


# ---------------------------------------------------------------- the audit log

def _audit(w: World, source: str, kind: str, target: str, what: str, before, after, replans: dict[str, dict],
           status: str = "applied", message: str | None = None, *, conn: PgConn | None = None) -> dict:
    rows = [{"student": s, "status": r["status"], "version": r.get("version"), **({"error": r["error"]} if r.get("error") else {})}
            for s, r in replans.items()][:300]
    sql = ("INSERT INTO public.p1_admin_edits (source, kind, target, what, before, after, replans, status, message) "
           "VALUES (?,?,?,?,?,?,?,?,?) RETURNING id, at")
    params = (source, kind, target, what, Jsonb(before), Jsonb(after), Jsonb(rows), status, message)
    if conn is None:
        with db.cursor() as cur:
            cur.execute(sql.replace("?", "%s"), params)
            r = cur.fetchone()
    else:
        r = conn.execute(sql, params).fetchone()
    if status == "applied":  # the engine's own log carries the marker, so a reset (which empties it) is noticed
        with w.lock:
            w.store.log_admin("p1_audit", {"audit": r["id"], "kind": kind})
            if conn is None:
                w.store.db.commit()
    return _row({"id": r["id"], "at": r["at"], "source": source, "kind": kind, "target": target, "what": what,
                 "before": before, "after": after, "replans": rows, "status": status, "message": message})


def _row(r: dict) -> dict:
    rp = r.get("replans") or []
    return {"id": r["id"], "at": r["at"].isoformat(timespec="seconds") if hasattr(r["at"], "isoformat") else r["at"],
            "source": r["source"], "kind": r["kind"], "target": r["target"], "what": r["what"],
            "before": r["before"], "after": r["after"], "status": r["status"], "message": r.get("message"),
            "students_checked": len(rp), "students_replanned": sum(1 for x in rp if x["status"] == "replanned"),
            "replans": rp}


def _result(row: dict, replans: dict[str, dict], extra: str = "") -> dict:
    n = row["students_replanned"]
    bad = [s for s, r in replans.items() if r["status"] in ("invalid", "failed")]
    msg = (f"Done. {n} of {len(replans)} student plan{'s' if len(replans) != 1 else ''} changed"
           f" (the reason on each: {reasons.sentence('T7_ADMIN_EDIT')[:-1].lower()})." if replans
           else "Done. No student's plan was affected.")
    if bad:
        msg += f" {len(bad)} plan{'s' if len(bad) != 1 else ''} couldn't be rebuilt and {'were' if len(bad) != 1 else 'was'} kept as it was."
    return {"ok": True, "audit": row, "replanned": n, "checked": len(replans), "message": msg + extra}


def _refuse(msg: str):
    raise HTTPException(422, msg)


# ---------------------------------------------------------------- student profile

class ProfileEdit(BaseModel):
    goal_id: str | None = None
    weekly_hours_available: float | None = None
    year: int | None = None
    current_semester: int | None = None  # 6.4: move straight to a semester; passed semesters' courses count as done
    remaining_open_electives: int | None = None  # 6.4: Adobe case 2, fewer elective slots left
    self_declared_skills: dict[str, float] | None = None
    preferred_modalities: list[str] | None = None  # how she learns: short_video, reading, practice (first leads)
    cgpa: float | None = None  # 0 to 10; sets cgpa_known. Re-plans, so CGPA rules (minor eligibility) follow


def _known(w: World, sid: str) -> None:
    if "~" in sid or sid not in w.student_ids:
        raise HTTPException(404, f"unknown student {sid}")


def _profile_problem(w: World, sid: str, changes: dict) -> str | None:
    """Why a profile change can't be made, or None. Shared by the API and the database viewer (T186)."""
    if not changes:
        return ("Nothing to change: send at least one of goal_id, weekly_hours_available, year, current_semester, "
                "remaining_open_electives, self_declared_skills, preferred_modalities, cgpa.")
    from prototype.api.engine import MAX_WEEKLY_HOURS, MIN_WEEKLY_HOURS

    hrs = changes.get("weekly_hours_available")
    if hrs is not None and not (math.isfinite(hrs) and MIN_WEEKLY_HOURS <= hrs <= MAX_WEEKLY_HOURS):
        # the student's own route clamps to the same range (engine.MIN_WEEKLY_HOURS..MAX_WEEKLY_HOURS)
        return f"Weekly hours must be between {MIN_WEEKLY_HOURS} and {MAX_WEEKLY_HOURS}."
    cg = changes.get("cgpa")
    if cg is not None and not (math.isfinite(cg) and 0 <= cg <= 10):
        return "CGPA must be between 0 and 10."
    sem = changes.get("current_semester")
    if sem is not None and sem > w.profile(sid).current_semester + 1:
        # a forward move marks the passed semesters' planned courses done (simulated): one semester per edit, so each
        # step plans from what the last one left (3 -> 8 in one edit skipped four re-plans)
        return (f"Move forward one semester at a time: {sid} is in semester {w.profile(sid).current_semester}, "
                f"so the next is {w.profile(sid).current_semester + 1}.")
    if "year" in changes and not 1 <= changes["year"] <= (w.profile(sid).last_semester + 1) // 2:
        return f"Year must be between 1 and {(w.profile(sid).last_semester + 1) // 2}."
    if "current_semester" in changes and not 1 <= changes["current_semester"] <= w.profile(sid).last_semester:
        return f"Semester must be between 1 and {w.profile(sid).last_semester}."
    if "remaining_open_electives" in changes and not 0 <= changes["remaining_open_electives"] <= 10:
        return "Elective slots left must be between 0 and 10."
    if "current_semester" in changes and "year" in changes:
        return "Send a semester or a year, not both."
    goals = w.buddy.kg.goals
    if "goal_id" in changes and changes["goal_id"] not in goals:
        return f"Unknown goal {changes['goal_id']!r}. Goals: {', '.join(sorted(goals))}."
    sk = changes.get("self_declared_skills")
    if sk is not None:
        bad = sorted(k for k in sk if k not in w.buddy.kg.micro)
        if bad:
            return f"Not a topic in the catalogue: {', '.join(bad[:5])}."
        if any(not 0 <= v <= 1 for v in sk.values()):
            return "A claimed level is between 0 and 1."
    mods = changes.get("preferred_modalities")
    if mods is not None:
        from experiments.prototype_1_3 import realdata as R

        if not mods or len(set(mods)) != len(mods) or any(m not in R.MODALITIES for m in mods):
            return f"Learning preference is one or more of {', '.join(R.MODALITIES)}, each once."
    old = w.profile(sid)
    if all(getattr(old, k) == v for k, v in changes.items()):
        return "That is already how the profile is. Nothing changed."
    return None


def _profile_what(sid: str, changes: dict, out: dict) -> str:
    return "Profile of " + sid + ": " + "; ".join(
        f"{k.replace('_', ' ')} {_short(out['before'][k])} to {_short(out['after'][k])}" for k in changes)


@router.patch("/edit/student/{sid}")
def edit_student(sid: str, body: ProfileEdit) -> dict:
    """Change a student's goal, weekly hours, year or claimed skills. She is re-planned with the admin-edit reason."""
    with _lock:
        w = _world()
        sync(w)
        _known(w, sid)
        changes = body.model_dump(exclude_none=True)
        problem = _profile_problem(w, sid, changes)
        if problem:
            _refuse(problem)
        if "cgpa" in changes:
            changes["cgpa_known"] = True  # audit before/after carry both: an undisclosed CGPA reads cgpa_known false
        try:
            out = w.admin_set_profile(sid, changes)
        except PlanInvalid as e:
            _refuse(f"Refused: with that change {sid} can't be planned ({str(e)[:160]}). The profile is as it was.")
        except Exception as e:  # noqa: BLE001
            _refuse(f"Refused: {str(e)[:200]}")
        row = _audit(w, "admin", "student", sid, _profile_what(sid, changes, out), out["before"], out["after"], {sid: out["replan"]})
        return _result(row, {sid: out["replan"]})


def _short(v) -> str:
    if isinstance(v, dict):
        return f"{len(v)} topic{'s' if len(v) != 1 else ''}"
    return str(v)


# ---------------------------------------------------------------- academic record

def _apply_record_edit(w: World, sid: str, body: academic_record.RecordEdit, source: str) -> dict:
    result = {}

    def audit_record(before, saved: academic_record.RecordWrite) -> None:
        assert before is not None
        replans = {sid: saved.replan.model_dump()}
        row = _audit(w, source, "record", sid, f"Record for {body.course_code}, term {body.term}",
                     before.model_dump(), saved.row.model_dump(), replans, conn=w.store.db)
        result.update(_result(row, replans))

    _, saved = academic_record.write_record(w, sid, body, source="admin", before_commit=audit_record)
    return {**result, **saved.model_dump()}


@router.patch("/edit/record/{sid}")
def edit_record(sid: str, body: academic_record.RecordEdit) -> dict:
    w = _world()
    sync_record_edits(w, sid)
    with w.lock:
        return _apply_record_edit(w, sid, body, "admin")


def sync_record_edits(w: World, sid: str) -> None:
    """Apply only this student's viewer edits. An empty queue costs one indexed lookup."""
    conn = w.store.db
    pending = conn.execute(
        "SELECT id, term, course_code, expected_revision, changes, tableoid FROM academic_record_pending "
        "WHERE student_id=? ORDER BY id", (sid,)
    ).fetchall()
    if not pending:
        return
    # Reset recreates the table. Its OID also distinguishes identical edits with reused IDs.
    claim = ("DELETE FROM academic_record_pending WHERE id=? AND student_id=? AND term=? AND course_code=? "
             "AND expected_revision=? AND changes=? AND tableoid=?::oid RETURNING id")
    with w.lock:
        for edit_id, term, code, revision, changes, table_oid in pending:
            key = (edit_id, sid, term, code, revision, Jsonb(changes), table_oid)
            try:
                # Commit the claim with the record and the audit, or with the refusal audit alone.
                if conn.execute(claim, key).fetchone() is None:
                    conn.rollback()
                    continue
                try:
                    body = academic_record.RecordEdit(
                        term=term, course_code=code, expected_revision=revision, **changes
                    )
                    _apply_record_edit(w, sid, body, "database")
                except (HTTPException, ValidationError) as exc:
                    conn.rollback()
                    if isinstance(exc, HTTPException) and exc.status_code >= 500:
                        raise
                    detail = exc.detail if isinstance(exc, HTTPException) else exc.errors()[0]["msg"]
                    if conn.execute(claim, key).fetchone() is not None:
                        _audit(w, "database", "record", sid, f"Record for {code}, term {term}", None, changes, {},
                               "refused", str(detail), conn=conn)
                    conn.commit()
            except Exception:
                conn.rollback()
                raise


# ---------------------------------------------------------------- a score

class ScoreIn(BaseModel):
    student_id: str
    event_id: int
    score: float


@router.post("/edit/score")
def edit_score(body: ScoreIn) -> dict:
    """Change one graded answer's score (0 to 100). Her beliefs are replayed and she is re-planned (T7)."""
    with _lock:
        w = _world()
        sync(w)
        _known(w, body.student_id)
        if not (math.isfinite(body.score) and 0 <= body.score <= 100):
            _refuse("A score is between 0 and 100.")
        ev = next((e for e in w.store.events(body.student_id) if e.event_id == body.event_id), None)
        if ev is None:
            _refuse(f"{body.student_id} has no answer number {body.event_id}.")
        if ev.raw_score == body.score:
            _refuse("That score is already what's on record. Nothing changed.")
        try:
            res = w.admin_edit_score(body.student_id, body.event_id, body.score)
        except PlanInvalid as e:
            with w.lock:  # put the score back: a refused edit changes nothing
                w.store.admin_edit_and_replay(body.student_id, body.event_id, ev.raw_score)
            _refuse(f"Refused: with that score the plan can't be rebuilt ({str(e)[:160]}).")
        rp = {body.student_id: {"status": "replanned" if res.get("changed") else "unchanged", "version": res.get("version")}}
        what = f"Score of answer {body.event_id} for {body.student_id}: {ev.raw_score:g} to {body.score:g}"
        row = _audit(w, "admin", "score", body.student_id, what, {"event_id": body.event_id, "score": ev.raw_score},
                     {"event_id": body.event_id, "score": body.score}, rp)
        return _result(row, rp)


# ---------------------------------------------------------------- a course

class CourseEdit(BaseModel):
    name: str | None = None
    credits: float | None = None


def _course_rows(code: str) -> list[dict]:
    with db.cursor() as cur:
        cur.execute("SELECT id, name, credits, course_code FROM kg_courses WHERE course_code=%s OR id=%s", (code, code))
        return [dict(r) for r in cur.fetchall()]


def _apply_course(w: World, code: str, name: str | None, credits: float | None, reason_extra: str = "") -> tuple[dict, dict]:
    """In memory: the planner's graph, then every student who plans this course. Returns (before/after, replans)."""
    if code not in w.buddy.kg.courses:
        return {"before": {}, "after": {}}, {}
    d = w.admin_set_course(code, name, credits)
    _refresh_caches()
    sids = w.students_planning(code)
    ch = [f"{k} {d['before'][k]} to {d['after'][k]}" for k in ("name", "credits") if d["before"][k] != d["after"][k]]
    replans = w.admin_replan(sids, f"admin changed course {code}: " + ", ".join(ch) + reason_extra)
    return d, replans


@router.patch("/edit/course/{code}")
def edit_course(code: str, body: CourseEdit) -> dict:
    """Change a course's name or credits. Written to kg_courses, then the planner's graph, then every student who
    plans the course is re-planned."""
    with _lock:
        w = _world()
        sync(w)
        rows = _course_rows(code)
        if not rows:
            raise HTTPException(404, f"No course {code!r} in the catalogue.")
        if body.credits is not None and not (math.isfinite(body.credits) and 0 < body.credits <= 12):
            _refuse("Credits must be above 0 and at most 12.")
        if body.name is not None and len(body.name) > 160:
            _refuse("A course name is at most 160 characters.")
        name = (body.name or "").strip() or None
        if body.name is not None and name is None:
            _refuse("A course name can't be empty.")
        if name is None and body.credits is None:
            _refuse("Nothing to change: send a name or credits.")
        cur = rows[0]
        if (name is None or name == cur["name"]) and (body.credits is None or float(cur["credits"]) == body.credits):
            _refuse("That is already how the course is. Nothing changed.")
        before = {"name": cur["name"], "credits": _num(cur["credits"])}
        after = {"name": name or cur["name"], "credits": body.credits if body.credits is not None else _num(cur["credits"])}
        _pg_write([("UPDATE kg_courses SET name=%s, credits=%s WHERE course_code=%s OR id=%s",
                    (after["name"], after["credits"], code, code))])
        _, replans = _apply_course(w, cur["course_code"], name, body.credits)
        ch = [f"{k} {before[k]} to {after[k]}" for k in ("name", "credits") if before[k] != after[k]]
        row = _audit(w, "admin", "course", cur["course_code"], f"Course {cur['course_code']}: " + ", ".join(ch),
                     before, after, replans)
        return _result(row, replans)


# ---------------------------------------------------------------- a question

class QuestionEdit(BaseModel):
    question_text: str | None = None
    answer: str | None = None
    retired: bool | None = None


def _question(qid: str) -> dict | None:
    with db.cursor() as cur:
        cur.execute("SELECT q.id, q.format, q.question_text, a.answer, a.options FROM kg_questions q "
                    "LEFT JOIN kg_answers a ON a.question_id = q.id WHERE q.id=%s AND q.kind='question'", (qid,))
        r = cur.fetchone()
    return dict(r) if r else None


def _retired(qid: str) -> dict | None:
    with db.cursor() as cur:
        cur.execute("SELECT question_id, items FROM p1_retired_questions WHERE question_id=%s", (qid,))
        r = cur.fetchone()
    return dict(r) if r else None


def _students_with(w: World, qid: str) -> list[str]:
    """Students who answered this question, or whose plan holds it."""
    out = set()
    for (sid,) in w.store.db.execute("SELECT DISTINCT student_id FROM evidence_log WHERE payload_json LIKE ?", (f"%{qid}%",)):
        out.add(sid)
    for sid in w.student_ids:
        latest = w.store.latest_plan(sid)
        if latest and qid in json.dumps(latest[1], default=str):
            out.add(sid)
    return sorted(s for s in out if s in set(w.student_ids))


def _check_key(q: dict, answer: str) -> str | None:
    if not answer.strip():
        return "An answer key can't be empty."
    before = grading.parse_key(q["format"], q["answer"] or "", q["options"])
    after = grading.parse_key(q["format"], answer, q["options"])
    if before.gradable and not after.gradable:
        return ("That answer key can't be read for this question, so it couldn't be graded any more. "
                + ("Use the letter of an option, like B." if q["format"] == "mcq" else
                   "Use letters like A, C." if q["format"] == "msq" else "Use one number." if q["format"] == "numeric" else ""))
    return None


@router.patch("/edit/question/{qid}")
def edit_question(qid: str, body: QuestionEdit) -> dict:
    """Change a question's text or answer key (written to kg_questions and kg_answers), or retire it (taken out of
    every student's questions and plan) or bring it back. Students who answered it or plan it are re-planned."""
    with _lock:
        w = _world()
        sync(w)
        q = _question(qid)
        if q is None:
            raise HTTPException(404, f"No question {qid!r} in the catalogue.")
        if len(body.question_text or "") > 8000 or len(body.answer or "") > 4000:
            _refuse("That is too long: a question's text is at most 8000 characters, an answer key 4000.")
        text = body.question_text.strip() if body.question_text is not None else None
        if body.question_text is not None and not text:
            _refuse("A question's text can't be empty.")
        if body.answer is not None:
            if q["answer"] is None:
                _refuse("This question has no answer record to change.")
            bad = _check_key(q, body.answer.strip())
            if bad:
                _refuse(bad)
        ret = _retired(qid)
        if body.retired is True and ret:
            _refuse("This question is already retired.")
        if body.retired is False and not ret:
            _refuse("This question isn't retired.")
        t_new = text if text is not None and text != (q["question_text"] or "") else None
        a_new = body.answer.strip() if body.answer is not None and body.answer.strip() != (q["answer"] or "") else None
        if t_new is None and a_new is None and body.retired is None:
            _refuse("Nothing to change.")
        if t_new is None and a_new is None and body.retired is not None and body.retired == bool(ret):
            _refuse("Nothing to change.")
        before, after, parts = {}, {}, []
        stmts = []
        if t_new is not None:
            before["question_text"], after["question_text"] = q["question_text"], t_new
            stmts.append(("UPDATE kg_questions SET question_text=%s WHERE id=%s", (t_new, qid)))
            parts.append("text changed")
        if a_new is not None:
            before["answer"], after["answer"] = q["answer"], a_new
            stmts.append(("UPDATE kg_answers SET answer=%s WHERE question_id=%s", (a_new, qid)))
            parts.append("answer key changed")
        affected = _students_with(w, qid)  # before retiring: the plan still holds it
        if stmts:
            _pg_write(stmts)
        if body.retired is not None:
            before["retired"], after["retired"] = bool(ret), body.retired
            if body.retired:
                items = w.admin_retire_question(qid, True)
                _pg_write([("INSERT INTO p1_retired_questions (question_id, items) VALUES (%s, %s) "
                            "ON CONFLICT (question_id) DO UPDATE SET items=EXCLUDED.items", (qid, Jsonb(items)))])
                parts.append("retired")
            else:
                w.admin_retire_question(qid, False, ret["items"])
                _pg_write([("DELETE FROM p1_retired_questions WHERE question_id=%s", (qid,))])
                parts.append("brought back")
        _refresh_caches()
        replans = w.admin_replan(affected, f"admin edited question {qid}: " + ", ".join(parts))
        row = _audit(w, "admin", "question", qid, f"Question {qid}: " + ", ".join(parts), before, after, replans)
        return _result(row, replans)


# ---------------------------------------------------------------- the audit log, and edits made in the viewer

@router.get("/lookup/courses")
def lookup_courses(q: str = "", limit: int = 20) -> dict:
    """Find courses by code or name, for the edit form. Read only."""
    like = f"%{q.strip()}%"
    with db.cursor() as cur:
        cur.execute("SELECT course_code AS code, name, credits FROM kg_courses WHERE course_code ILIKE %s OR name ILIKE %s "
                    "ORDER BY course_code LIMIT %s", (like, like, max(1, min(limit, 50))))
        rows = [{**dict(r), "credits": float(r["credits"]) if r["credits"] is not None else None} for r in cur.fetchall()]
    return {"count": len(rows), "rows": rows}


@router.get("/lookup/question/{qid}")
def lookup_question(qid: str) -> dict:
    """One question as the edit form shows it: text, answer key, options, retired or not. Read only."""
    qrow = _question(qid)
    if not qrow:
        raise HTTPException(404, "No question with that id.")
    return {**qrow, "retired": _retired(qid) is not None}


@router.get("/lookup/questions")
def lookup_questions(q: str = "", limit: int = 20) -> dict:
    """Find questions by id or words in the text. Read only."""
    like = f"%{q.strip()}%"
    with db.cursor() as cur:
        cur.execute("SELECT id, format, left(question_text, 140) AS text FROM kg_questions WHERE kind='question' AND "
                    "(id ILIKE %s OR question_text ILIKE %s) ORDER BY id LIMIT %s", (like, like, max(1, min(limit, 50))))
        rows = [dict(r) for r in cur.fetchall()]
    return {"count": len(rows), "rows": rows}


@router.get("/edits")
def edits(limit: int = 50, after: int = 0) -> dict:
    """The audit log, newest first. Reads the viewer's queued edits first, so they show up here too."""
    with _lock:
        sync(_world(), force=True)
    limit = max(1, min(limit, 200))
    with db.cursor() as cur:
        cur.execute("SELECT * FROM p1_admin_edits WHERE id > %s ORDER BY id DESC LIMIT %s", (after, limit))
        rows = [_row(dict(r)) for r in cur.fetchall()]
        cur.execute("SELECT count(*) n FROM p1_admin_edits")
        total = cur.fetchone()["n"]
        cur.execute("SELECT count(*) n FROM p1_edit_queue WHERE processed_at IS NULL")
        pending = cur.fetchone()["n"]
    n_re = sum(r["students_replanned"] for r in rows)
    w = _world()
    tag = "Simulated" if all(w.is_seed(s) for s in w.student_ids) else "Mixed"
    return {"title": "What has been edited, and what did it change?", "tag": tag,
            "line": (f"{total} edit{'s' if total != 1 else ''} on record; the last {len(rows)} re-planned {n_re} student plan{'s' if n_re != 1 else ''}."
                     if total else "No edits yet."),
            "students": {"count": len(w.student_ids), "tag": tag},
            "count": total, "pending": pending, "rows": rows,
            "empty": None if total else "Edits to a profile, a score, a course or a question show up here, with the plans they changed."}


def sync(w: World | None = None, force: bool = False) -> None:
    """Make memory match the database: notice a reset, re-apply retired questions, reprocess edits made in the viewer.
    Cheap when nothing is queued; called by the admin reads, at most once a second. Never raises."""
    now = time.monotonic()
    if not force and now - _state["at"] < SYNC_EVERY:
        return
    with _lock:
        _state["at"] = now
        try:
            w = w or _world()
            _ensure_engine_triggers()
            _revert_after_reset(w)
            _reapply_retired(w)
            _drain(w)
        except Exception:  # noqa: BLE001 - an admin read must not fail because the queue did
            import logging

            logging.getLogger("funda.admin_edit").exception("sync failed")


def catalogue_undo(r: dict) -> list[tuple[str, tuple]]:
    """The kg_* writes that undo one applied course or question edit (its `before` value). Student and score edits
    live in the engine's store and have none."""
    b = r["before"] or {}
    stmts: list[tuple[str, tuple]] = []
    if r["kind"] == "course":
        stmts.append(("UPDATE kg_courses SET name=%s, credits=%s WHERE course_code=%s OR id=%s",
                      (b.get("name"), b.get("credits"), r["target"], r["target"])))
    elif r["kind"] == "question":
        if "question_text" in b:
            stmts.append(("UPDATE kg_questions SET question_text=%s WHERE id=%s", (b["question_text"], r["target"])))
        if "answer" in b:
            stmts.append(("UPDATE kg_answers SET answer=%s WHERE question_id=%s", (b["answer"], r["target"])))
        if b.get("retired") is False:
            stmts.append(("DELETE FROM p1_retired_questions WHERE question_id=%s", (r["target"],)))
    return stmts


def _revert_after_reset(w: World) -> None:
    """The engine's log is emptied by a reset. An applied edit whose marker is gone was undone in the engine; undo it
    in kg_* too (the `before` value), and say so in the log."""
    with w.lock:
        marks = {json.loads(r[0]).get("audit") for r in w.store.db.execute("SELECT payload_json FROM admin_log WHERE action='p1_audit'")}
    with db.cursor() as cur:
        cur.execute("SELECT id, kind, target, before FROM p1_admin_edits WHERE status='applied' AND source IN ('admin','database') "
                    "ORDER BY id DESC")
        gone = [dict(r) for r in cur.fetchall() if r["id"] not in marks]
    for r in gone:
        b = r["before"] or {}
        stmts = catalogue_undo(r)
        if r["kind"] == "course":
            if r["target"] in w.buddy.kg.courses and b:
                w.admin_set_course(r["target"], b.get("name"), b.get("credits"))  # memory too; no re-plan, the engine reset
        elif r["kind"] == "question":
            if b.get("retired") is False:
                ret = _retired(r["target"])
                if ret:
                    w.admin_retire_question(r["target"], False, ret["items"])
        if stmts:
            _pg_write(stmts)
            _refresh_caches()
        with db.cursor() as cur:
            cur.execute("UPDATE p1_admin_edits SET status='reverted', message='Undone by a reset.' WHERE id=%s", (r["id"],))
        _state["kg"] = None  # re-apply what is still retired


def _reapply_retired(w: World) -> None:
    """A new in-memory graph (a restart, a reset) has every question back: take the retired ones out again."""
    if _state["kg"] == (id(w.kg), id(w.buddy.kg)):
        return
    with db.cursor() as cur:
        cur.execute("SELECT question_id FROM p1_retired_questions")
        qids = [r["question_id"] for r in cur.fetchall()]
    for qid in qids:
        w.admin_retire_question(qid, True)
    _state["kg"] = (id(w.kg), id(w.buddy.kg))
    if qids:
        _refresh_caches()


def _drain(w: World) -> None:
    with db.cursor() as cur:
        cur.execute("SELECT id, table_name, row_id, col, old_value, new_value FROM p1_edit_queue "
                    "WHERE processed_at IS NULL ORDER BY id")
        q = [dict(r) for r in cur.fetchall()]
    if not q:
        return
    groups: dict[tuple[str, str], list[dict]] = {}
    for r in q:
        groups.setdefault((r["table_name"], r["row_id"]), []).append(r)
    for (table, row_id), items in groups.items():
        try:
            _process(w, table, row_id, items)
        except Exception as e:  # noqa: BLE001
            kind = {"kg_courses": "course", "engine.students": "student", "engine.evidence_log": "score"}.get(table, "question")
            _audit(w, "database", kind, row_id,
                   f"Edit in the database viewer to {table} {row_id}", None, None, {}, "refused",
                   f"Could not be applied: {type(e).__name__}: {str(e)[:160]}")
        with db.cursor() as cur:
            cur.execute("UPDATE p1_edit_queue SET processed_at=now() WHERE id = ANY(%s)", ([i["id"] for i in items],))


def _process(w: World, table: str, row_id: str, items: list[dict]) -> None:
    first = {i["col"]: i["old_value"] for i in reversed(items)}  # the oldest old value per column
    last = {i["col"]: i["new_value"] for i in items}  # the newest new value
    if table == "engine.students":
        _process_profile(w, row_id, first, last)
        return
    if table == "engine.evidence_log":
        _process_score(w, row_id, first, last)
        return
    if table == "kg_courses":
        row = next(iter(_course_rows(row_id)), None)
        if row is None:
            return
        code = row["course_code"]
        name, cr = last.get("name", row["name"]), last.get("credits", row["credits"])
        problem = None
        if not (name or "").strip():
            problem = "a course name can't be empty"
        try:
            if not 0 < float(cr) <= 12:
                problem = problem or "credits must be above 0 and at most 12"
        except (TypeError, ValueError):
            problem = problem or "credits must be a number"
        before = {k: (float(v) if k == "credits" and v is not None else v) for k, v in first.items()}
        if problem:
            _pg_write([("UPDATE kg_courses SET name=%s, credits=%s WHERE id=%s",
                        (first.get("name", row["name"]), first.get("credits", row["credits"]), row_id))])
            _audit(w, "database", "course", code, f"Edit to course {code} in the database viewer", before,
                   {k: last[k] for k in last}, {}, "refused", f"Put back: {problem}.")
            _refresh_caches()
            return
        d, replans = _apply_course(w, code, name.strip(), float(cr), " (made in the database viewer)")
        ch = [f"{k} {d['before'].get(k)} to {d['after'].get(k)}" for k in ("name", "credits") if d["before"].get(k) != d["after"].get(k)]
        _audit(w, "database", "course", code, f"Course {code}: " + (", ".join(ch) or "no change") + " (in the database viewer)",
               d["before"] or before, d["after"] or {k: last[k] for k in last}, replans)
        return
    # kg_questions.question_text or kg_answers.answer
    qid = row_id
    q = _question(qid)
    if q is None:
        return
    if "question_text" in last and not (last["question_text"] or "").strip():
        _pg_write([("UPDATE kg_questions SET question_text=%s WHERE id=%s", (first["question_text"], qid))])
        _audit(w, "database", "question", qid, f"Edit to question {qid} in the database viewer", {"question_text": first["question_text"]},
               {"question_text": last["question_text"]}, {}, "refused", "Put back: a question's text can't be empty.")
        _refresh_caches()
        return
    if "answer" in last:
        old_q = {**q, "answer": first["answer"]}
        bad = _check_key(old_q, (last["answer"] or "").strip())
        if bad:
            _pg_write([("UPDATE kg_answers SET answer=%s WHERE question_id=%s", (first["answer"], qid))])
            _audit(w, "database", "question", qid, f"Edit to question {qid} in the database viewer", {"answer": first["answer"]},
                   {"answer": last["answer"]}, {}, "refused", "Put back: " + bad)
            _refresh_caches()
            return
    _refresh_caches()
    affected = _students_with(w, qid)
    parts = [{"question_text": "text changed", "answer": "answer key changed"}[c] for c in last]
    replans = w.admin_replan(affected, f"admin edited question {qid}: " + ", ".join(parts) + " (made in the database viewer)")
    _audit(w, "database", "question", qid, f"Question {qid}: " + ", ".join(parts) + " (in the database viewer)",
           {c: first[c] for c in last}, {c: last[c] for c in last}, replans)


# ---------------------------------------------------------------- T186: profiles and scores edited in the viewer

PROFILE_FIELDS = set(ProfileEdit.model_fields)


def _put_back(w: World, sql: str, args: tuple) -> None:
    """Write the engine's table as the engine does (pgshim: the trigger stays quiet), on this thread's own connection,
    so it can't wait on a write this thread hasn't committed."""
    with w.lock:
        w.store.db.rollback()
        w.store.db.execute(sql, args)
        w.store.db.commit()


def _lower(msg: str) -> str:
    m = msg.rstrip(".")
    return m[:1].lower() + m[1:]


def _process_profile(w: World, sid: str, first: dict, last: dict) -> None:
    """The viewer changed engine.students.profile_json. Its own changes (oldest old value to newest new value) are
    checked as edit_student checks them; the row is put back to the old values and the change is made through
    World.admin_set_profile, so the re-plan, the reason and the audit row match the API path. A write the engine
    made meanwhile (fields the viewer didn't touch) is kept."""
    old_raw, new_raw = first["profile_json"], last["profile_json"]
    old = json.loads(old_raw)  # written by the engine, so it parses
    out: dict = {}
    with w.lock:
        row = w.store.db.execute("SELECT profile_json FROM students WHERE student_id=?", (sid,)).fetchone()
        if row is None:
            return  # the student is gone (a reset): nothing to apply
        try:
            new, cur = json.loads(new_raw), json.loads(row[0])
            if not isinstance(new, dict) or not isinstance(cur, dict):
                raise ValueError
        except (TypeError, ValueError):
            new = cur = None
        touched = sorted(k for k in set(old) | set(new or {}) if new is None or old.get(k) != new.get(k))
        if new is not None and not touched:
            return  # the same values, written again (a reformatted save): nothing changed
        restore = old_raw if cur is None else json.dumps(
            {**{k: v for k, v in cur.items() if k in old}, **{k: old[k] for k in touched if k in old}})
        problem, changes = None, {}
        if new is None:
            problem = "the profile must stay valid JSON"
        elif [k for k in touched if k not in PROFILE_FIELDS]:
            problem = ("only " + ", ".join(sorted(PROFILE_FIELDS)) + " can be changed here, not "
                       + ", ".join(k for k in touched if k not in PROFILE_FIELDS))
        elif [k for k in touched if new.get(k) is None]:
            problem = "a profile field can't be emptied"
        else:
            try:
                changes = ProfileEdit(**{k: new[k] for k in touched}).model_dump(exclude_none=True)
            except Exception as e:  # noqa: BLE001 - a wrong type, as pydantic says it
                problem = f"a value has the wrong type ({str(e).splitlines()[0][:120]})"
        _put_back(w, "UPDATE students SET profile_json=? WHERE student_id=?", (restore, sid))
        if problem is None:
            p = _profile_problem(w, sid, changes)
            problem = _lower(p) if p else None
        if problem is None:
            try:
                out = w.admin_set_profile(sid, changes)  # on PlanInvalid it has put the old profile back itself
            except PlanInvalid as e:
                problem = f"with that change {sid} can't be planned ({str(e)[:160]})"
            except Exception as e:  # noqa: BLE001
                problem = str(e)[:200]
    if problem:
        _audit(w, "database", "student", sid, f"Edit to profile {sid} in the database viewer",
               {k: old.get(k) for k in touched}, {k: new.get(k) for k in touched} if new is not None else new_raw,
               {}, "refused", f"Put back: {problem}.")
        return
    _audit(w, "database", "student", sid, _profile_what(sid, changes, out) + " (in the database viewer)",
           out["before"], out["after"], {sid: out["replan"]})


def _process_score(w: World, event_id: str, first: dict, last: dict) -> None:
    """The viewer changed engine.evidence_log.payload_json. Only raw_score may change, from 0 to 100, as edit_score
    allows. The change goes through World.admin_edit_score: her beliefs are replayed and she is re-planned (T7)."""
    old_raw, new_raw = first["payload_json"], last["payload_json"]
    eid = int(event_id)
    old = json.loads(old_raw)
    sid, was = old["student_id"], float(old["raw_score"])
    try:
        new = json.loads(new_raw)
        if not isinstance(new, dict):
            raise ValueError
    except (TypeError, ValueError):
        new = None
    problem, score, res = None, None, {}
    if new is None:
        problem = "the answer record must stay valid JSON"
    elif {k: v for k, v in new.items() if k != "raw_score"} != {k: v for k, v in old.items() if k != "raw_score"}:
        problem = "only raw_score can be changed here"
    else:
        try:
            score = float(new.get("raw_score"))
        except (TypeError, ValueError):
            score = None
        if score is None or not (math.isfinite(score) and 0 <= score <= 100):
            problem = "a score is between 0 and 100"
        elif score == was:
            return  # the same score, written again
    with w.lock:
        if problem is None:
            try:
                res = w.admin_edit_score(sid, eid, score)
            except Exception as e:  # noqa: BLE001 - PlanInvalid or another failure: put the score back, as edit_score does
                problem = (f"with that score the plan can't be rebuilt ({str(e)[:160]})" if isinstance(e, PlanInvalid)
                           else str(e)[:200])
                w.store.db.rollback()
                w.store.admin_edit_and_replay(sid, eid, was)
        if problem:
            _put_back(w, "UPDATE evidence_log SET payload_json=? WHERE event_id=?", (old_raw, eid))
    if problem:
        _audit(w, "database", "score", sid, f"Edit to score of answer {eid} in the database viewer",
               {"event_id": eid, "score": was}, {"event_id": eid, "score": new.get("raw_score") if new else new_raw},
               {}, "refused", f"Put back: {problem}.")
        return
    rp = {sid: {"status": "replanned" if res.get("changed") else "unchanged", "version": res.get("version")}}
    _audit(w, "database", "score", sid, f"Score of answer {eid} for {sid}: {was:g} to {score:g} (in the database viewer)",
           {"event_id": eid, "score": was}, {"event_id": eid, "score": score}, rp)
