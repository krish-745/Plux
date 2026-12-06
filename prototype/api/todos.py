"""Phase L.2 Today cards. Code selects and words cards from the outside-study plan and dated seed rows."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import date, timedelta
from hashlib import sha256
from typing import Literal
from urllib.parse import quote, urlsplit

from fastapi import APIRouter, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, field_validator

from prototype.api import config, db, nudges, outside, progress, source_material, todo_seed
from prototype.api.engine import world

router = APIRouter(prefix="/api/students/{sid}/todos")
OPEN_LIMIT = 3
ABSENCE_DAYS = 7
TERM_DAYS = 120
GRAPH_PREFIX = "graph-material:"
OWN_SOURCE = "student-own"  # placeholder source row that every student-written to-do points at
OWN_LIMIT = 50
OWN_TEXT_MAX = 140

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_todo_sources (
  id text PRIMARY KEY,
  kind text NOT NULL CHECK (kind IN ('resource', 'platform', 'milestone', 'faculty', 'mentor',
    'club', 'place', 'opportunity', 'exam', 'calendar', 'reflection')),
  label text NOT NULL CHECK (char_length(label) BETWEEN 1 AND 100),
  action text NOT NULL CHECK (char_length(action) BETWEEN 1 AND 280),
  source text NOT NULL CHECK (char_length(source) BETWEEN 1 AND 160),
  source_url text,
  skill_tags text[] NOT NULL,
  minutes integer NOT NULL CHECK (minutes > 0),
  eligibility jsonb NOT NULL CHECK (jsonb_typeof(eligibility) = 'object'),
  valid_from date NOT NULL,
  valid_to date NOT NULL CHECK (valid_to >= valid_from),
  last_checked date NOT NULL,
  verified boolean NOT NULL DEFAULT false,
  demo boolean NOT NULL DEFAULT false
);
CREATE TABLE IF NOT EXISTS p1_todos (
  id bigserial PRIMARY KEY,
  student_id text NOT NULL,
  goal_id text NOT NULL,
  skill text,
  source_id text NOT NULL REFERENCES p1_todo_sources(id),
  status text NOT NULL CHECK (status IN ('proposed', 'accepted', 'skipped', 'done', 'expired')),
  reason text,
  suggested_at timestamptz NOT NULL DEFAULT now(),
  changed_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE p1_todos ALTER COLUMN skill DROP NOT NULL;
ALTER TABLE p1_todos ADD COLUMN IF NOT EXISTS origin text NOT NULL DEFAULT 'system';
ALTER TABLE p1_todos ADD COLUMN IF NOT EXISTS own_text text;
CREATE INDEX IF NOT EXISTS p1_todos_student ON p1_todos (student_id, status);
CREATE TABLE IF NOT EXISTS p1_todo_visits (
  student_id text PRIMARY KEY,
  last_visit timestamptz NOT NULL,
  last_day double precision NOT NULL,
  absence_skill text,
  absence_goal text
);
"""

KINDS = {
    "resource": ("learn", "Review this resource"),
    "platform": ("practise", "Try this practice set"),
    "milestone": ("build", "Work on this milestone"),
    "faculty": ("meet", "Ask a faculty member"),
    "mentor": ("meet", "Ask a mentor"),
    "club": ("join", "Explore a student club"),
    "place": ("join", "Explore a campus resource"),
    "opportunity": ("apply", "Review this opportunity"),
    "exam": ("prepare", "Prepare for this exam"),
    "reflection": ("reflect", "Reflect on this activity"),
}
GENERIC_ACTIONS = {
    "faculty": ("Faculty member", "Ask a faculty member how they use this skill."),
    "mentor": ("Mentor", "Ask a mentor how they practise this skill."),
    "club": ("Student club", "Ask a student club about an activity that uses this skill."),
    "place": ("Campus resource", "Ask about an activity that uses this skill."),
}


def _store_source(conn, row):
    conn.execute(
        """INSERT INTO p1_todo_sources
           (id,kind,label,action,source,source_url,skill_tags,minutes,eligibility,valid_from,valid_to,last_checked,verified,demo)
           VALUES (%(id)s,%(kind)s,%(label)s,%(action)s,%(source)s,%(source_url)s,%(skill_tags)s,%(minutes)s,%(eligibility)s,
                   %(valid_from)s,%(valid_to)s,%(last_checked)s,%(verified)s,%(demo)s)
           ON CONFLICT (id) DO NOTHING""",
        {"source_url": None, **row, "eligibility": Jsonb(row["eligibility"])},
    )


def _own_source_row(today):
    return {
        "id": OWN_SOURCE, "kind": "reflection", "label": "Your own to-do", "action": "Something you wrote yourself.",
        "source": "Written by the student", "source_url": None, "skill_tags": [], "minutes": 1, "eligibility": {},
        "valid_from": today, "valid_to": today, "last_checked": today, "verified": False, "demo": False,
    }


def seed(conn) -> None:
    from prototype.api.calendar_student import today_date

    on = today_date()  # the demo clock's date (FUNDA_DEMO_DATE), else the machine's
    _store_source(conn, _own_source_row(on))
    mode = config.todos_mode()
    for row in todo_seed.rows(mode) + todo_seed.dated_rows(mode, on):
        _store_source(conn, row)


@contextmanager
def _student(sid):
    w = world()
    with w.lock, db.cursor() as cur, cur.connection.transaction():
        if sid not in w.student_ids or "~" in sid:
            raise HTTPException(404, "unknown student")
        cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (f"todos:{sid}",))
        yield w, cur


def _plan(w, sid):
    profile = w.profile(sid)
    _, plan = w.latest(sid)
    steps = plan["week"].get("self_study", [])
    _, checked = progress.outside_status(sid)
    remaining = [step for step in steps if step["skill"] not in checked]
    available = outside.available_skills(w, sid, remaining)
    return profile, {step["skill"]: step for step in remaining if step["skill"] in available}


def _eligible(source, profile):
    rules = source["eligibility"]
    if rules.keys() - {"years", "programmes", "goals", "min_cgpa", "event"}:
        return False
    for key, value in (("years", profile.year), ("programmes", profile.programme), ("goals", profile.goal_id)):
        if key in rules and (not isinstance(rules[key], list) or value not in rules[key]):
            return False
    cgpa = rules.get("min_cgpa", 0)
    if "min_cgpa" in rules and (type(cgpa) not in (float, int) or not profile.cgpa_known or profile.cgpa < cgpa):
        return False
    return source["minutes"] <= profile.weekly_hours_available * 60


def _catalog(cur, profile, steps, mode, today):
    rows = todo_seed.dated_rows(mode, today)
    if mode == "demo":
        cur.execute(
            """SELECT * FROM p1_todo_sources WHERE verified AND id NOT LIKE %s
               AND valid_from <= %s AND valid_to >= %s AND last_checked BETWEEN %s AND %s
               AND (skill_tags && %s OR kind = 'calendar') ORDER BY id""",
            (todo_seed.DATED_PREFIX + "%", today, today, today - timedelta(days=TERM_DAYS), today, list(steps)),
        )
        rows.extend(cur.fetchall())
    rows = [row for row in rows if _eligible(row, profile)]
    if any(row["kind"] == "calendar" and row["eligibility"].get("event") == "exam_week" for row in rows):
        return {}
    if mode == "release":
        rows.extend(row for row in _graph_rows(profile, steps, today) if _eligible(row, profile))
    return {row["id"]: row for row in rows if row["kind"] in KINDS and _copy(row)}


def _graph_rows(profile, steps, today):
    for skill in steps:
        for material in source_material.outside_steps(skill, profile.preferred_modalities):
            key = f"{skill}:{material['resource_id']}"
            yield {
                "id": f"{GRAPH_PREFIX}{material['kind']}:{sha256(key.encode()).hexdigest()[:24]}",
                "kind": "resource" if material["kind"] == "learn" else "platform",
                "label": material["title"][:100], "source": material["citation"][:160],
                "action": material["action"][:280], "source_url": material["url"],
                "skill_tags": [skill], "minutes": material["minutes"], "eligibility": {},
                "valid_from": today, "valid_to": today, "last_checked": today,
                "verified": False, "demo": False, "material": material,
            }


def _copy(source):
    if source["kind"] in GENERIC_ACTIONS:
        return GENERIC_ACTIONS[source["kind"]]
    if nudges._clean(source["label"]) and nudges._clean(source["action"]) and nudges._clean(source["source"]):
        return source["label"], source["action"]
    return None


def _link(url):
    if not url:
        return None
    try:
        parts = urlsplit(url)
        return url if parts.scheme == "https" and parts.hostname and not parts.username and not parts.password else None
    except ValueError:
        return None


def _card(w, row, source, step):
    kind, title = KINDS[source["kind"]]
    generic = source["kind"] in GENERIC_ACTIONS
    label, action = _copy(source)
    goal_id = row["goal_id"]
    goal = w.kg.goals[goal_id].name
    source_id = source["id"]
    if generic:
        source_id = "role-" + sha256(source_id.encode()).hexdigest()[:16]
    card = {
        "id": row["id"], "kind": kind, "status": row["status"],
        "title": f"Demo · {title}" if source["demo"] else title,
        "action": action, "minutes": source["minutes"], "by": source["valid_to"],
        "why": {"goal_id": goal_id, "goal": goal, "card": step["name"] if step else label, "skill": row["skill"]},
        "source": {
            "id": source_id, "label": label, "citation": label if generic else source["source"],
            "url": None if generic else _link(source["source_url"]), "demo": source["demo"],
        },
    }
    if material := source.get("material"):
        card["source"].update(id=material["source_id"], licence=material["licence"])
        card.update({key: material[key] for key in (
            "source_id", "page_range", "section", "segment", "solution_url", "solution_title", "solution_licence",
        )
                     if material.get(key) is not None})
    if dated := source.get("dated"):
        title = label
        if source["demo"]:
            title = f"Demo · {title}" if source["verified"] else f"Demo · Unverified · {title}"
        card.update(kind="reminder", title=title)
        card["why"]["reason"] = source["reason"]
        card["source"].update(row_id=dated.id, verified=source["verified"])
        card["schedule"] = {"kind": dated.date_kind, "valid_from": dated.valid_from, "valid_to": dated.valid_to}
        card["eligibility"] = {
            "status": "check eligibility",
            "url": _link(str(dated.eligibility_url)) or _link(source["source_url"]),
        }
    return card


def _offer(sid, skill, reason):
    path = f"/api/students/{quote(sid, safe='')}/outside/{quote(skill, safe='')}/check"
    return {"skill": skill, "reason": reason, "minutes": 2, "start_path": path, "answer_path": f"{path}/answer"}


def _return_offer(cur, sid, goal, steps, mode, absence_skill):
    if steps:
        cur.execute(
            """SELECT t.skill FROM p1_todos t JOIN p1_todo_sources s ON t.source_id=s.id
               WHERE t.student_id=%s AND t.goal_id=%s AND t.status='done' AND t.skill=ANY(%s)
               AND ((%s AND s.verified AND s.id NOT LIKE %s) OR (%s AND s.id LIKE %s))
               ORDER BY t.changed_at DESC, t.id DESC LIMIT 1""",
            (sid, goal, list(steps), mode == "demo", todo_seed.DATED_PREFIX + "%",
             mode == "release", GRAPH_PREFIX + "%"),
        )
        if done := cur.fetchone():
            return _offer(sid, done["skill"], "outside_done")
    return _offer(sid, absence_skill, "absence") if absence_skill else None


def _visit(cur, sid, goal, steps, accepted, day):
    cur.execute(
        """SELECT *, last_visit <= now() - make_interval(days => %s) AS away
           FROM p1_todo_visits WHERE student_id=%s""",
        (ABSENCE_DAYS, sid),
    )
    previous = cur.fetchone()
    skill = None
    if previous:
        if previous["absence_goal"] == goal and previous["absence_skill"] in steps:
            skill = previous["absence_skill"]
        if skill is None and (previous["away"] or day - previous["last_day"] >= ABSENCE_DAYS):
            skill = next((row["skill"] for row in accepted if row["skill"] in steps), next(iter(steps), None))
    cur.execute(
        """INSERT INTO p1_todo_visits (student_id,last_visit,last_day,absence_skill,absence_goal)
           VALUES (%s,now(),%s,%s,%s)
           ON CONFLICT (student_id) DO UPDATE SET last_visit=EXCLUDED.last_visit, last_day=EXCLUDED.last_day,
           absence_skill=EXCLUDED.absence_skill, absence_goal=EXCLUDED.absence_goal""",
        (sid, day, skill, goal if skill else None),
    )
    return skill


def _rank(catalog, steps, today):
    plan_order = {skill: index for index, skill in enumerate(steps)}
    candidates = [
        (source, skill)
        for source in catalog.values()
        for skill in source["skill_tags"] if skill in steps
    ]
    graded = sorted(candidates, key=lambda pair: (
        -steps[pair[1]]["w"], (pair[0]["valid_to"] - today).days,
        plan_order[pair[1]], pair[0]["id"],
    ))
    reminders = sorted(
        (source for source in catalog.values() if "dated" in source),
        key=lambda source: (source["valid_to"], source["id"]),
    )
    return graded + [(source, None) for source in reminders]


def _current_step(source, skill, steps):
    if skill is None:
        return "dated" in source
    return skill in steps and skill in source["skill_tags"]


def _student_date(w, sid: str) -> date:
    """The student's calendar date: the demo clock (FUNDA_DEMO_DATE + the calendar anchor) plus their clock days,
    never the machine's date, so due dates match Today and the calendar."""
    from prototype.api import calendar_student

    return date.fromisoformat(calendar_student.date_of_day(w, sid, w.clock(sid)))


@router.get("/schedule/{row_id}")
def schedule(sid: str, row_id: str) -> dict:
    if config.todos_mode() == "off":
        return {"status": "disabled"}
    with _student(sid) as (w, _):
        row = todo_seed.schedule_for(row_id, _student_date(w, sid))
        if isinstance(row, str):
            return {"status": row}
        return {"status": row.status, "valid_from": row.valid_from, "valid_to": row.valid_to,
                "source_url": _link(str(row.source_url))}


@router.post("/refresh")
def refresh(sid: str) -> dict:
    """Start or resume Today's to-do list.

    Sourced cards carry a source_id and may include page_range, section, segment or solution_url.
    Refresh writes no claims or assessment results.
    """
    from prototype.api.assessment_formats import assessment_formats

    mode = config.todos_mode()
    if mode == "off":
        return {"status": "disabled"}
    with _student(sid) as (w, cur):
        profile, steps = _plan(w, sid)
        goal = profile.goal_id
        day = w.clock(sid)
        today = _student_date(w, sid)
        catalog = _catalog(cur, profile, steps, mode, today)
        cur.execute(
            """SELECT *, suggested_at >= now() - interval '14 days' AS recent FROM p1_todos
               WHERE student_id=%s AND origin='system' AND (status IN ('proposed','accepted') OR
                   suggested_at >= now() - interval '14 days') ORDER BY id""",
            (sid,),
        )
        active, seen = [], set()
        for row in cur.fetchall():
            source_id = row["source_id"]
            if source_id.startswith(todo_seed.DATED_PREFIX):
                if not source_id.startswith(f"{todo_seed.DATED_PREFIX}{mode}:"):
                    continue
            elif source_id.startswith(GRAPH_PREFIX):
                if mode != "release":
                    continue
            elif mode == "release":
                continue
            source = catalog.get(source_id)
            if row["recent"] or row["status"] in {"proposed", "accepted"}:
                seen.add(source_id)
            if row["status"] not in {"proposed", "accepted"}:
                continue
            if row["goal_id"] == goal and source and _current_step(source, row["skill"], steps):
                active.append(row)
            elif row["status"] == "proposed" and not row["source_id"].startswith(todo_seed.DATED_PREFIX):
                cur.execute("UPDATE p1_todos SET status='expired', changed_at=now() WHERE id=%s", (row["id"],))

        for source, skill in _rank(catalog, steps, today):
            if len(active) >= OPEN_LIMIT:
                break
            if source["id"] in seen:
                continue
            if "dated" in source or "material" in source:
                _store_source(cur.connection, source)
            cur.execute(
                """INSERT INTO p1_todos (student_id,goal_id,skill,source_id,status)
                   VALUES (%s,%s,%s,%s,'proposed') RETURNING *""",
                (sid, goal, skill, source["id"]),
            )
            active.append(cur.fetchone())
            seen.add(source["id"])

        if len(active) > OPEN_LIMIT:
            active = sorted(active, key=lambda row: row["status"] != "accepted")[:OPEN_LIMIT]
        accepted = [row for row in active if row["status"] == "accepted"]
        absence_skill = _visit(cur, sid, goal, steps, accepted, day)
        cards = [_card(w, row, catalog[row["source_id"]], steps.get(row["skill"])) for row in active]
        return {
            "status": "ready", "coming_up": cards, "own": _own_cards(cur, sid),
            "outside_steps": [card for card in cards if card["status"] == "accepted"],
            "return_check": _return_offer(cur, sid, goal, steps, mode, absence_skill),
            **({"assessment_formats": formats} if (formats := assessment_formats(goal, sid)) else {}),
        }


def _own_card(row):
    return {
        "id": row["id"], "kind": "own", "origin": "student", "status": row["status"], "text": row["own_text"],
        "created_at": row["suggested_at"], "counts_as_evidence": False,
    }


def _own_cards(cur, sid):
    cur.execute(
        """SELECT * FROM p1_todos WHERE student_id=%s AND origin='student' AND status IN ('accepted','done')
           ORDER BY id DESC LIMIT %s""",
        (sid, OWN_LIMIT),
    )
    return [_own_card(row) for row in cur.fetchall()]


class OwnTodo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=OWN_TEXT_MAX)

    @field_validator("text")
    @classmethod
    def _trimmed(cls, value):
        value = " ".join(value.split())
        if not value:
            raise ValueError("write something")
        return value


@router.get("")
def list_own(sid: str) -> dict:
    """The student's own to-dos. They are notes for the student: never evidence, never a plan change."""
    if config.todos_mode() == "off":
        return {"status": "disabled"}
    with _student(sid) as (_, cur):
        return {"status": "ready", "own": _own_cards(cur, sid)}


@router.post("")
def create_own(sid: str, body: OwnTodo) -> dict:
    if config.todos_mode() == "off":
        return {"status": "disabled"}
    with _student(sid) as (w, cur):
        cur.execute("SELECT count(*) AS n FROM p1_todos WHERE student_id=%s AND origin='student' AND status='accepted'",
                    (sid,))
        if cur.fetchone()["n"] >= OWN_LIMIT:
            raise HTTPException(409, "too many open to-dos of your own")
        _store_source(cur.connection, _own_source_row(_student_date(w, sid)))
        cur.execute(
            """INSERT INTO p1_todos (student_id,goal_id,skill,source_id,status,origin,own_text)
               VALUES (%s,%s,NULL,%s,'accepted','student',%s) RETURNING *""",
            (sid, w.profile(sid).goal_id, OWN_SOURCE, body.text),
        )
        return {"status": "ready", "todo": _own_card(cur.fetchone())}


def _change_own(cur, sid, row, status, reason):
    """A student-written to-do goes accepted -> done, or accepted -> skipped (removed). It writes no claims."""
    if row["status"] != status:
        if row["status"] != "accepted" or status not in {"done", "skipped"}:
            raise HTTPException(409, "that action is unavailable for this to-do")
        cur.execute("UPDATE p1_todos SET status=%s, reason=%s, changed_at=now() WHERE id=%s",
                    (status, reason, row["id"]))
    return {"status": "ready", "todo": {"id": row["id"], "status": status}, "return_check": None}


class Skip(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: Literal["not_relevant", "no_time", "not_interested", "already_done", "other"]


def _change(sid, todo_id, status, reason=None):
    mode = config.todos_mode()
    if mode == "off":
        return {"status": "disabled"}
    with _student(sid) as (w, cur):
        profile, steps = _plan(w, sid)
        cur.execute("SELECT * FROM p1_todos WHERE id=%s AND student_id=%s AND (goal_id=%s OR origin='student')",
                    (todo_id, sid, profile.goal_id))
        row = cur.fetchone()
        if row is None:
            raise HTTPException(404, "no such to-do")
        if row["origin"] == "student":
            return _change_own(cur, sid, row, status, reason)
        is_dated = row["source_id"].startswith(todo_seed.DATED_PREFIX)
        is_graph = row["source_id"].startswith(GRAPH_PREFIX)
        if is_graph and mode != "release":
            raise HTTPException(404, "no such to-do")
        if mode == "release" or is_dated:
            catalog = _catalog(cur, profile, steps, mode, _student_date(w, sid))
            if row["source_id"] not in catalog:
                raise HTTPException(404, "no such to-do")
        if row["status"] != status:
            previous = {"accepted": "proposed", "skipped": "proposed", "done": "accepted"}[status]
            if row["status"] != previous:
                raise HTTPException(409, "that action is unavailable for this to-do")
            if status == "accepted" and not is_dated:
                if mode != "release":
                    catalog = _catalog(cur, profile, steps, mode, _student_date(w, sid))
                source = catalog.get(row["source_id"])
                if not source or not _current_step(source, row["skill"], steps):
                    raise HTTPException(409, "this to-do is no longer available in your plan")
            cur.execute(
                "UPDATE p1_todos SET status=%s, reason=%s, changed_at=now() WHERE id=%s",
                (status, reason, todo_id),
            )
        check = _offer(sid, row["skill"], "outside_done") if status == "done" and row["skill"] in steps else None
        return {"status": "ready", "todo": {"id": todo_id, "status": status}, "return_check": check}


@router.post("/{todo_id}/accept")
def accept(sid: str, todo_id: int) -> dict:
    return _change(sid, todo_id, "accepted")


@router.post("/{todo_id}/skip")
def skip(sid: str, todo_id: int, body: Skip) -> dict:
    return _change(sid, todo_id, "skipped", body.reason)


@router.post("/{todo_id}/done")
def done(sid: str, todo_id: int) -> dict:
    return _change(sid, todo_id, "done")
