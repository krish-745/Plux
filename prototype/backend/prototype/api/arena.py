"""Arena (frontend riffs/arena/v1): what the page shows and what a room does, scored by code on the server.

Nothing here asks a model to grade (competition rule): a mock, a past paper and practice are graded against the
question key (`grading.grade`), the talk rooms by a fixed phrase recipe (`studio.marking.mark`), the sprint by its
own seeded key. Every finished run is one row in `p1_arena_runs`; the page's "played" record, its sprint ghost and
the level of each axis on the tape are read back from those rows, so the tape only claims a level for an axis a
graded run has scored (an axis nobody scored is level 0, "Not graded yet").

    GET  /api/students/{sid}/arena                      goal, the track's rooms, levels per axis, played, ghost, next exam
    GET  /api/students/{sid}/arena/practice/{room}      questions of a practice desk (no keys)
    POST /api/students/{sid}/arena/practice/{room}/check   one answer (or "show me"), graded; hints use /api/items/{id}/hint
    POST /api/students/{sid}/arena/practice/{room}/finish  the whole desk re-graded and recorded (never moves a level)
    GET  /api/students/{sid}/arena/paper/{room}         a timed past-paper set (no keys)
    POST /api/students/{sid}/arena/paper/{room}/submit  graded, recorded
    POST /api/students/{sid}/arena/talk/{room}/score    a talk room's rubric, read off what the student said
    POST /api/students/{sid}/arena/sprint               start a sprint (server clock, key stays here)
    POST /api/students/{sid}/arena/sprint/{run}/answer  one answer or skip, forward only
    POST /api/students/{sid}/arena/sprint/{run}/finish  score, ghost, record

The OA mock itself is GET /api/students/{sid}/mock and POST .../mock/answers (main.py); `record_mock` writes its run.
"""

from __future__ import annotations

import logging
import random
import re
import time
from datetime import date
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field

from bank.games.market_making.engine import Game
from prototype.api import arena_studio, db, grading, kg_read
from prototype.api.engine import world
from prototype.api.studio import marking

log = logging.getLogger("arena")
router = APIRouter(prefix="/api/students/{sid}/arena", tags=["arena"])

RECIPE = "arena-1"
LEVEL_CAP_PRACTICE = 3  # a room that counts as practice never lifts an axis past Solid
GOALS = {"goal_software_engineer": "backend", "goal_ai_engineer": "backend", "goal_gate_cs": "backend",
         "goal_quant": "quant", "goal_founder": "founder",
         # the engine's own goal ids (what a student's profile holds), the same three tracks
         "GOAL_SDE": "backend", "GOAL_AI": "backend", "GOAL_GATE_CS": "backend",
         "GOAL_QUANT": "quant", "GOAL_FOUNDER": "founder",
         # nearest of the three tracks; civil services (goal_upsc / GOAL_CIVIL_SERVICES) has none, so it stays null
         "goal_designer": "founder", "goal_ms": "backend", "GOAL_DESIGNER": "founder",
         "GOAL_HIGHER_STUDIES": "backend", "GOAL_FINANCE": "quant"}
# Each room the Arena runs, as the frontend's room catalogue names it (riffs/arena/v2/data.ts ROOMS): minutes and
# kind (test = timed and marked by code, talk = a fixed-rubric conversation, practice = hints free, game = scored play).
ROOMS = {
    "oa": ("Online assessment mock", 20, "test"), "osmid": ("OS mid-sem paper", 25, "test"),
    "tech": ("Technical round", 15, "talk"), "trees": ("Practice: trees", 8, "practice"),
    "viva": ("Project viva", 10, "talk"), "pitch": ("Seed pitch", 15, "talk"), "prof": ("Meet a professor", 10, "talk"),
    "quantpath": ("Dice and expectation", 30, "practice"), "quanttest": ("Quant online test", 60, "test"),
    "sprint": ("Mental maths sprint", 8, "game"), "market": ("Market-making", 6, "game"),
    "customer": ("Customer interview", 12, "talk"),
}
# The rooms each track offers, first offered first (the frontend's OFFERS: up next, first, also; quant adds its test).
TRACK_ROOMS = {
    "backend": ("oa", "tech", "trees", "viva", "osmid"),
    "quant": ("quantpath", "quanttest", "sprint", "market", "trees", "oa"),
    "founder": ("customer", "pitch", "viva", "prof"),
}


# The skill cards (kg/cards.json ids) each room works, as the frontend's ROOM_SKILLS lists them; the quant test is
# its own brief's parts: timed probability and mental-maths sections, then a market-making game.
ROOM_SKILLS = {
    "oa": ("arrays", "graphs", "timed_sets"), "osmid": ("scheduling",), "tech": ("databases", "networks"),
    "trees": ("search_trees", "recursion"), "viva": ("deployed_project", "code_review"),
    "pitch": ("pitching", "unit_economics"), "prof": ("h_research_and_sop",),
    "quantpath": ("q_combinatorics_ev", "probability"),
    "quanttest": ("probability", "q_mental_arithmetic", "q_market_making"),
    "sprint": ("q_mental_arithmetic",), "market": ("q_market_making",), "customer": ("customer_interviews",),
}
# A room that is a paper of the term's own exams: the next one (mid-sem, else end-sem) comes from the academic calendar
ROOM_TERM_EXAM = {"osmid": ("mid_sem_exam", "end_sem_exam")}
_STATE_RANK = {"proven": 0, "review_due": 1, "practising": 2, "you_said_so": 3, "not_started": 4}
_STATE_WORDS = {"proven": "proven", "review_due": "proven, review due", "practising": "practising",
                "you_said_so": "you said so, not checked yet", "not_started": "not started"}


def rooms(track: str | None, sid: str | None = None) -> list[dict]:
    """The rooms of one track, in offer order; none for a goal with no track (civil services). With a student, each
    room says why from their model (its first card not yet proven, and where that card stands) and what is coming up
    on their calendar for it (null when nothing is)."""
    ids = TRACK_ROOMS.get(track or "", ())
    out = [{"id": r, "name": ROOMS[r][0], "minutes": ROOMS[r][1], "kind": ROOMS[r][2], "skills": list(ROOM_SKILLS[r])}
           for r in ids]
    if sid is None or not out:
        return out
    states, upcoming = _card_states(sid), _upcoming_for(sid)
    for room in out:
        room["why"] = _why(room["skills"], states) if states is not None else None
        room["upcoming"] = upcoming(room["id"], room["skills"])
    return out


def _card_states(sid: str) -> dict[str, str] | None:
    """card id -> the best proof state of the student's /model rows on that card; None while they have no plan yet."""
    from prototype.api import views

    try:
        topics = views.model(world(), sid)["topics"]
    except KeyError:  # no plan yet, so no model to read
        return None
    best: dict[str, str] = {}
    for row in topics:
        c, st = row.get("card"), row.get("state")
        if c and st in _STATE_RANK and _STATE_RANK[st] < _STATE_RANK.get(best.get(c, ""), 9):
            best[c] = st
    return best


def _why(skills: list[str], states: dict[str, str]) -> str | None:
    from prototype.api import card_ids

    names = {c["id"]: c["name"] for c in card_ids.cards()}
    known = [c for c in skills if c in names]
    if not known:
        return None
    card = next((c for c in known if states.get(c, "not_started") not in ("proven", "review_due")), known[0])
    return f"{names[card]} · {_STATE_WORDS[states.get(card, 'not_started')]}"


def _upcoming_for(sid: str):
    """room -> the next exam on this student's calendar for a course they take that teaches the room's cards: an exam
    they added, else (for a room that is a term paper) the term's own exam from the academic calendar."""
    from datetime import date as _date

    from prototype.api import calendar_student

    w = world()
    try:
        p, timeline = w.profile(sid), calendar_student.term_timeline(w, sid)
        exams = calendar_student.personal_exams(sid)
    except Exception:  # noqa: BLE001 - no calendar for this student: nothing is coming up
        log.warning("arena: no calendar for %s", sid, exc_info=True)
        return lambda room, skills: None
    today = _date.fromisoformat(timeline["today"])
    names = kg_read.course_names()

    def at(day: _date) -> dict:
        return {"date": day.isoformat(), "days": (day - today).days}

    def upcoming(room: str, skills: list[str]) -> dict | None:
        topics = {t for c in skills for t in (getattr(w, "c2l", {}) or {}).get(c, ())}
        taking = [c for c in p.registered_courses if c in w.kg.courses and topics & set(w.kg.courses[c].teaches)]
        if not taking:
            return None
        for e in exams:
            if e["course_id"] in taking and e["exam_date"] >= today:
                return {"kind": "exam", "course_id": e["course_id"],
                        "name": names.get(e["course_id"], {}).get("name"), **at(e["exam_date"])}
        kinds = ROOM_TERM_EXAM.get(room, ())
        spans = sorted((s for s in timeline.get("spans", []) if s["kind"] in kinds and s["end"] >= today.isoformat()),
                       key=lambda s: s["start"])
        if not spans:
            return None
        span = spans[0]
        return {"kind": span["kind"], "label": span["label"], "course_id": taking[0],
                "name": names.get(taking[0], {}).get("name") or w.kg.courses[taking[0]].title,
                **at(max(today, _date.fromisoformat(span["start"])))}

    return upcoming


TITLES = {"oa": "Online assessment mock", "osmid": "OS mid-sem paper", "tech": "Technical round", "viva": "Project viva",
          "pitch": "Seed pitch", "prof": "Meet a professor", "trees": "Practice: trees", "sprint": "Mental maths sprint",
          "plan": "Practice: your plan", "market": "Market-making", "customer": "Customer interview",
          "quantpath": "Practice: dice and expectation"}

# Skills each practice desk and past paper draws questions from (seed graph skill ids; the first with questions win).
PRACTICE = {"trees": {"n": 4, "skills": ["x_bst_insert_delete", "trees_properties", "x_trees_and_bst_traversals",
                                         "m_way_search_trees", "x_trees_and_bst_lca", "x_fenwick_tree"]},
            # ROOM_SKILLS' q_combinatorics_ev / probability have no questions; these are the seed skills that do (MCQs: 7, 9, 28, 33, 14)
            "quantpath": {"n": 5, "skills": ["permutations_combinations", "discrete_expectation_linearity", "expectation_variance",
                                             "probability_axioms", "conditional_probability_bayes"]}}
PAPERS = {"osmid": {"n": 5, "minutes": 25, "skills": ["process_concept", "paging", "page_replacement", "deadlock_conditions",
                                                       "mutex_semaphores", "fcfs_sjf_srtf", "tlb", "context_switching",
                                                       "demand_paging", "critical_section_problem"]}}


def _sid(sid: str) -> str:
    if sid not in world().student_ids:
        raise HTTPException(404, f"unknown student {sid}")
    return sid


def _now() -> float:
    return time.time()


# ---------------------------------------------------------------------------------------------- the run record

def record_run(sid: str, *, room: str, kind: str, state: str, headline: str, title: str | None = None,
               score: int | None = None, of: int | None = None, axes: dict | None = None, detail: dict | None = None,
               run_id: UUID | None = None) -> str:
    """One finished run. `state` is what it counted as: counted (adds checks) or practice. `axes` is
    {axis: {level 0..4, note}}, set by the room's own recipe; a practice-state run is capped at Solid."""
    cap = 4 if state == "counted" else LEVEL_CAP_PRACTICE
    clean = {k: {"level": max(0, min(cap, int(v["level"]))), "note": str(v.get("note", ""))} for k, v in (axes or {}).items()}
    rid = run_id or uuid4()
    with db.connect() as conn:
        conn.execute(
            """INSERT INTO p1_arena_runs (id, student_id, room, kind, title, state, score, out_of, headline, axes, detail, finished_at)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s, now())
               ON CONFLICT (id) DO UPDATE SET state=EXCLUDED.state, score=EXCLUDED.score, out_of=EXCLUDED.out_of,
                 headline=EXCLUDED.headline, axes=EXCLUDED.axes, detail=EXCLUDED.detail, finished_at=now()""",
            (rid, sid, room, kind, title or TITLES.get(room, room), state, score, of, headline, Jsonb(clean), Jsonb(detail or {})))
    return str(rid)


def _level_of(fraction: float) -> int:
    return max(0, min(4, round(4 * fraction)))


def record_mock(sid: str, *, right: int, of: int, seconds: float, minutes: int, answered: int | None = None,
                within: bool = True, room: str = "oa") -> None:
    """The OA mock's own run, written by the server that graded it (main.mock_submit). `of` is what was handed in.
    Over time it counts as practice, as the engine's own evidence does; Speed needs every question answered."""
    if of <= 0:
        return
    answered = of if answered is None else answered
    used = seconds / (minutes * 60) if minutes else 1
    speed = 0 if answered == 0 else 4 if used <= 0.5 else 3 if used <= 0.75 else 2 if used <= 1.0 else 1
    if answered < of:
        speed = min(speed, 2)
    wrong = of - right
    head = f"{right} of {of} right." + (" Clean." if not wrong else "") + ("" if within else " Over time, so practice.")
    record_run(sid, room=room, kind="mock", state="counted" if within else "practice", headline=head, score=right, of=of,
               axes={"Problem solving": {"level": _level_of(right / of), "note": f"{right} of {of} right"},
                     "Speed": {"level": speed, "note": f"{round(seconds / 60, 1)} of {minutes} minutes used"}},
               detail={"seconds": round(seconds), "recipe": RECIPE})


# ---------------------------------------------------------------------------------------------- the home read

def _runs(sid: str, limit: int = 60) -> list[dict]:
    with db.cursor() as cur:
        cur.execute("""SELECT id, room, kind, title, state, score, out_of AS of, headline, axes, detail, finished_at
                       FROM p1_arena_runs WHERE student_id=%s AND finished_at IS NOT NULL
                       ORDER BY finished_at DESC LIMIT %s""", (sid, limit))
        return [dict(r) for r in cur.fetchall()]


def _levels(runs: list[dict]) -> dict:
    """Newest graded run that scored an axis names its level and where it came from."""
    out: dict[str, dict] = {}
    for r in runs:  # newest first
        for axis, a in (r["axes"] or {}).items():
            if axis not in out:
                out[axis] = {"level": a["level"], "why": f'{r["title"]}: {a["note"]}' if a.get("note") else r["title"],
                             "room": r["room"], "at": r["finished_at"].isoformat()}
    return out


def _ghost(runs: list[dict]) -> dict | None:
    best = None
    for r in runs:
        ticks = (r["detail"] or {}).get("ticks")
        if r["room"] == "sprint" and ticks and (best is None or r["score"] > best["score"]):
            best = {"score": r["score"], "ticks": ticks, "at": r["finished_at"].isoformat()}
    return best


def _solo(runs: list[dict]) -> dict:
    """Across all practice desks: how many answers were right with no hint (R-127)."""
    practice = [r["detail"] or {} for r in runs if r["kind"] == "practice"]
    return {"alone": sum(d.get("alone", 0) for d in practice), "tried": sum(d.get("tried", 0) for d in practice)}


def _upcoming(sid: str) -> dict | None:
    from prototype.api import calendar_student

    today = date.today()
    names = kg_read.course_names()
    for e in calendar_student.personal_exams(sid):
        d = e["exam_date"]
        if d >= today:
            c = names.get(e["course_id"] or "", {})
            return {"course_id": e["course_id"], "name": c.get("name"), "date": d.isoformat(), "days": (d - today).days}
    return None


@router.get("")
def home(sid: str) -> dict:
    """Everything the Arena home reads: the student's goal, a level per scored axis, the record, the sprint ghost."""
    _sid(sid)
    runs = _runs(sid)
    goal_id = getattr(world().profile(sid), "goal_id", None)
    played = [{"id": str(r["id"]), "room": r["room"], "title": r["title"], "state": r["state"], "headline": r["headline"],
               "at": r["finished_at"].isoformat()} for r in reversed(runs[:40])]  # oldest first: one cell each
    track = GOALS.get(goal_id or "")
    return {"goal": track, "goal_id": goal_id, "rooms": rooms(track, sid), "levels": _levels(runs), "played": played,
            "ghost": _ghost(runs), "upcoming": _upcoming(sid), "solo": _solo(runs),
            "plan": _plan_home(sid), "recipe": RECIPE}


def _plan_home(sid: str) -> dict:
    """What the plan desk will draw from, for the roster's line: the first few topic names and how many there are."""
    from prototype.api.explain import topic_name

    skills = _plan_skills(sid)
    return {"topics": [topic_name(t) for t in skills[:3]], "n": len(skills)}


# ---------------------------------------------------------------------------------------------- questions

def _gradable(item_id: str) -> dict | None:
    pub = kg_read.item_public(item_id)
    k = kg_read.key_for(pub["question_id"]) if pub and pub.get("gradable") else None
    return pub if k is not None and k[0].correct is not None else None


def _questions(skills: list[str], n: int, *, past: bool, exclude: list[str]) -> list[dict]:
    """MCQs the server can grade for certain, from the first skills that have any, never two on one question."""
    from prototype.api import retrieve
    from prototype.api.explain import topic_name

    out: list[dict] = []
    seen = set(exclude)
    for kinds in (("pyq", "tutorial", "assignment"), None) if past else (None,):
        for skill in skills:
            graph = retrieve.skill_graph(skill)
            if graph is None:
                continue
            for row in retrieve.questions_for(graph, skill, exclude=list(seen), limit=12, source_kinds=kinds):
                item_id = f"quiz_{row['id']}__{skill}"
                pub = _gradable(item_id)
                if not pub or pub.get("format") != "mcq" or not pub.get("options") or row["id"] in seen:
                    continue
                seen.add(row["id"])
                src = (row.get("sources") or [{}])[0] if row.get("sources") else {}
                out.append({"item_id": item_id, "format": "mcq", "text": pub["text"], "stem": pub.get("stem"),
                            "options": pub["options"], "skill": topic_name(skill),
                            "source": src.get("label") or "Question bank"})
                break
            if len(out) >= n:
                return out
    return out


def _answer_index(answer: str | None, options: list[str]) -> int:
    if not answer:
        return -1
    m = re.match(r"^([A-H])\. ", answer)
    if m:
        return ord(m.group(1)) - 65
    return next((i for i, o in enumerate(options) if o.strip() == answer.strip()), -1)


def _check_one(item_id: str, response, shown: bool) -> dict:
    pub = _gradable(item_id)
    if pub is None:
        raise HTTPException(404, "this question can't be graded here")
    reveal = kg_read.item_reveal(item_id)
    key = kg_read.key_for(kg_read.question_id(item_id))
    correct = None if shown else bool(grading.grade(key[0], response))
    return {"item_id": item_id, "correct": correct, "shown": shown, "answer": reveal.get("answer"),
            "answer_index": _answer_index(reveal.get("answer"), pub["options"]), "solution": reveal.get("solution")}


class Pick(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_id: str = Field(max_length=200)
    response: int | None = None
    shown: bool = False
    hints: int = Field(0, ge=0, le=3)


class Finish(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tries: list[Pick] = Field(max_length=20)


PLAN_DESK_N = 5


def _plan_skills(sid: str, limit: int = 12) -> list[str]:
    """The student's own open topics, in plan order: today's step first, then this week's blocks (6 Dec). The plan desk
    draws from these, so the Arena follows what the plan has the student on now, not a fixed topic list."""
    from prototype.api import views

    w = world()
    out: list[str] = []
    try:
        step = (views.today(w, sid, 30) or {}).get("step") or {}
        if step.get("topic"):
            out.append(step["topic"])
    except Exception:  # noqa: BLE001 - no step is a normal state (a holiday, everything done)
        log.debug("arena plan desk: no step for %s", sid, exc_info=True)
    try:
        for b in views.week(w, sid, rolling=True)["blocks"]:
            if b["topic"] not in out:
                out.append(b["topic"])
    except Exception:  # noqa: BLE001 - a student with no plan yet gets no plan desk, never a 500
        log.warning("arena plan desk: no week for %s", sid, exc_info=True)
    return out[:limit]


def _practice(room: str, sid: str | None = None) -> dict:
    if room == "plan" and sid is not None:
        return {"n": PLAN_DESK_N, "skills": _plan_skills(sid)}
    if room not in PRACTICE:
        raise HTTPException(404, "no such practice desk")
    return PRACTICE[room]


def _seen_in_practice(sid: str, room: str) -> list[str]:
    """Question ids this student already finished on this desk, so the next sitting is fresh while the bank lasts."""
    seen: list[str] = []
    for r in _runs(sid):
        if r["room"] == room:
            seen += [kg_read.question_id(i) for i in (r["detail"] or {}).get("items", [])]
    return seen


def _serve(sid: str, room: str, kind: str, items: list[str]) -> UUID:
    """Remember which questions this desk or paper handed out, so a check or a submit can only be about those (the
    answer key never leaves for a question that was not served here). One open set per room; asking again replaces it."""
    rid = uuid4()
    with db.connect(autocommit=False) as conn:
        conn.execute("DELETE FROM p1_arena_runs WHERE student_id=%s AND room=%s AND kind=%s AND finished_at IS NULL", (sid, room, kind))
        conn.execute("""INSERT INTO p1_arena_runs (id, student_id, room, kind, title, state, headline, detail)
                        VALUES (%s,%s,%s,%s,%s,'live','',%s)""",
                     (rid, sid, room, kind, TITLES.get(room, room), Jsonb({"served": items, "served_at": _now()})))
    return rid


def _served(sid: str, room: str, kind: str) -> tuple[UUID, list[str]]:
    with db.cursor() as cur:
        cur.execute("SELECT id, detail FROM p1_arena_runs WHERE student_id=%s AND room=%s AND kind=%s AND finished_at IS NULL "
                    "ORDER BY created_at DESC LIMIT 1", (sid, room, kind))
        row = cur.fetchone()
    if row is None:
        raise HTTPException(409, "open this room first; nothing was served")
    return row["id"], row["detail"]["served"]


def _only_served(items: list[str], ids: list[str]) -> None:
    if not set(ids) <= set(items):
        raise HTTPException(403, "that question was not served in this room")


@router.get("/practice/{room}/loop")
def practice_loop(sid: str, room: str) -> dict:
    """The one-question-at-a-time desk: the core loop's own routes carry the questions, the hints and the answers
    (POST /blocks/{topic}/next?room=, /attempts/{id}/hint, /attempts/{id}/answer). This says how long a sitting is,
    which topic of the room the loop would ask on next, and the room's topics. With P1_PRACTISE=blocks or the core
    loop off it answers 409, and the browser plays the fixed desk (GET /practice/{room})."""
    from prototype.api import core_loop_runtime as cl
    from prototype.api.explain import topic_name

    w = world()
    _sid(sid)
    cfg = _practice(room, sid)
    if not cl.loop_desk():
        raise HTTPException(409, "this desk is the fixed set of questions (P1_PRACTISE=blocks)")
    topics = cfg["skills"]
    return {"room": room, "title": TITLES[room], "loop": True, "n": cfg["n"],
            "topics": [{"topic": t, "name": topic_name(t)} for t in topics], "next_topic": cl.room_next(w, sid, topics)}


@router.get("/practice/{room}")
def practice_set(sid: str, room: str) -> dict:
    _sid(sid)
    cfg = _practice(room, sid)
    qs = _questions(cfg["skills"], cfg["n"], past=False, exclude=_seen_in_practice(sid, room))
    if len(qs) < cfg["n"]:  # the desk has run out of fresh questions: start the bank over rather than go empty
        qs = _questions(cfg["skills"], cfg["n"], past=False, exclude=[])
    _serve(sid, room, "practice", [q["item_id"] for q in qs])
    return {"room": room, "title": TITLES[room], "questions": qs}


@router.post("/practice/{room}/check")
def practice_check(sid: str, room: str, body: Pick) -> dict:
    """One answer, graded by code; `shown` reveals instead (no evidence either way, remembered like main.submit)."""
    _sid(sid)
    if room != "plan":  # the plan desk has no fixed config; what it served is checked below
        _practice(room)
    _only_served(_served(sid, room, "practice")[1], [body.item_id])
    out = _check_one(body.item_id, body.response, body.shown)
    if body.shown:
        with db.cursor() as cur:
            cur.execute("INSERT INTO p1_shown (student_id, question_id, day) VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
                        (sid, kg_read.question_id(body.item_id), world().clock(sid)))
    return out


class LoopFinish(BaseModel):
    model_config = ConfigDict(extra="forbid")
    attempts: list[str] = Field(max_length=20)


@router.post("/practice/{room}/finish-loop")
def practice_finish_loop(sid: str, room: str, body: LoopFinish) -> dict:
    """Record a sitting at the loop desk. The server reads what happened from the attempts themselves (answered,
    the first try, the hints before it, a reveal), so the browser cannot claim more than it did. Same run record as
    the fixed desk, so the Arena levels and the solo rate work as before. Sent twice, it is one run."""
    from uuid import uuid5, NAMESPACE_URL

    _sid(sid)
    _practice(room, sid)
    with db.cursor() as cur:
        cur.execute("SELECT attempt_id, resource_id, hints, hints_at_first, tries, first_correct, shown, result FROM cl_attempt "
                    "WHERE learner_id=%s AND attempt_id = ANY(%s) AND answered_at IS NOT NULL AND room=%s",
                    (sid, body.attempts, room))
        found = {r["attempt_id"]: r for r in cur.fetchall()}
    rows = []
    for a in body.attempts:
        r = found.get(a)
        res = (r or {}).get("result") or {}
        if r is None or res.get("stale"):
            continue
        hints = r["hints_at_first"] if r["tries"] else r["hints"]
        shown = bool(res.get("shown"))
        ok = bool(res.get("first_correct")) and not shown
        rows.append({"item_id": r["resource_id"], "correct": ok, "hints": hints, "shown": shown})
    if not rows:
        raise HTTPException(409, "none of those questions was answered at this desk")
    alone = sum(1 for r in rows if r["correct"] and not r["hints"])
    head = f"{alone} of {len(rows)} alone." + (" Hints cost nothing." if alone < len(rows) else " No nudges needed.")
    run_id = uuid5(NAMESPACE_URL, f"loop-desk:{sid}:{room}:{','.join(sorted(a for a in body.attempts if a in found))}")
    rid = record_run(sid, room=room, kind="practice", state="practice", headline=head, score=alone, of=len(rows), run_id=run_id,
                     detail={"alone": alone, "tried": len(rows), "items": [r["item_id"] for r in rows], "loop": True,
                             "tries": [{"correct": r["correct"], "hints": r["hints"], "shown": r["shown"]} for r in rows]})
    return {"run_id": rid, "alone": alone, "tried": len(rows), "solo": _solo(_runs(sid)),
            "results": [{"item_id": r["item_id"], "correct": r["correct"], "shown": r["shown"], "hints": r["hints"]} for r in rows]}


@router.post("/practice/{room}/finish")
def practice_finish(sid: str, room: str, body: Finish) -> dict:
    """Re-grade the desk from the item ids and picks, record it. Practice never moves a level; it feeds the solo rate."""
    _sid(sid)
    if room != "plan":  # the plan desk has no fixed config; what it served is checked below
        _practice(room)
    served_id, served = _served(sid, room, "practice")
    _only_served(served, [t.item_id for t in body.tries])
    rows = [{**_check_one(t.item_id, t.response, t.shown), "hints": t.hints} for t in body.tries]
    alone = sum(1 for r in rows if r["correct"] and not r["hints"])
    head = f"{alone} of {len(rows)} alone." + (" Hints cost nothing." if alone < len(rows) else " No nudges needed.")
    rid = record_run(sid, room=room, kind="practice", state="practice", headline=head, score=alone, of=len(rows), run_id=served_id,
                     detail={"alone": alone, "tried": len(rows), "items": [t.item_id for t in body.tries],
                             "tries": [{"correct": r["correct"], "hints": r["hints"], "shown": r["shown"]} for r in rows]})
    solo = _solo(_runs(sid))
    return {"run_id": rid, "alone": alone, "tried": len(rows), "solo": solo,
            "results": [{"item_id": r["item_id"], "correct": r["correct"], "shown": r["shown"], "hints": r["hints"]} for r in rows]}


# ---------------------------------------------------------------------------------------------- a timed past paper

def _paper(room: str) -> dict:
    if room not in PAPERS:
        raise HTTPException(404, "no such paper")
    return PAPERS[room]


@router.get("/paper/{room}")
def paper_set(sid: str, room: str) -> dict:
    _sid(sid)
    cfg = _paper(room)
    qs = _questions(cfg["skills"], cfg["n"], past=True, exclude=_seen_in_practice(sid, room))
    if len(qs) < cfg["n"]:
        qs = _questions(cfg["skills"], cfg["n"], past=True, exclude=[])
    _serve(sid, room, "paper", [q["item_id"] for q in qs])
    return {"room": room, "title": TITLES[room], "minutes": cfg["minutes"], "questions": qs,
            "ready": len(qs) > 0, "why": None if qs else "No past-paper question of this paper can be graded by code yet."}


class Paper(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answers: list[Pick] = Field(max_length=20)
    seconds: float = Field(0, ge=0, le=7200)


@router.post("/paper/{room}/submit")
def paper_submit(sid: str, room: str, body: Paper) -> dict:
    """Mark a paper by code. It is recorded as practice: the engine's exam evidence is only written by the OA mock,
    so this paper does not move a skill's proof on its own."""
    _sid(sid)
    cfg = _paper(room)
    served_id, served = _served(sid, room, "paper")
    _only_served(served, [a.item_id for a in body.answers])
    rows = []
    for a in body.answers:
        rows.append(_check_one(a.item_id, a.response, False) if a.response is not None
                    else {**_check_one(a.item_id, None, True), "correct": False})
    right = sum(1 for r in rows if r["correct"])
    used = body.seconds / (cfg["minutes"] * 60)
    rid = record_run(sid, room=room, kind="paper", state="practice", headline=f"{right} of {len(rows)} right.",
                     score=right, of=len(rows), run_id=served_id,
                     axes={"Problem solving": {"level": _level_of(right / max(1, len(rows))), "note": f"{right} of {len(rows)} right"},
                           "Speed": {"level": 4 if used <= 0.5 else 3 if used <= 0.75 else 2 if used <= 1 else 1,
                                     "note": f"{round(body.seconds / 60, 1)} of {cfg['minutes']} minutes used"}},
                     detail={"items": [a.item_id for a in body.answers], "seconds": round(body.seconds), "recipe": RECIPE})
    return {"run_id": rid, "right": right, "of": len(rows),
            "results": [{"item_id": r["item_id"], "correct": r["correct"], "answer": r["answer"],
                         "answer_index": r["answer_index"], "solution": r["solution"]} for r in rows]}


# ---------------------------------------------------------------------------------------------- the talk rooms
# A fixed recipe: each axis has three things code looks for in what the student said; the level is 1 (nothing found)
# plus how many it found, so Thin is one, Solid two, Strong three. The student's own sentence is quoted back.

Check = tuple[str, list[str]]
RUBRICS: dict[str, list[tuple[str, list[Check], str]]] = {
    "tech": [
        ("Problem solving", [("a named mechanism", ["token bucket", "leaky bucket", "sliding window", "fixed window", "counter"]),
                             ("where the state lives", ["redis", "in memory", "per key", "per user", "per api key", "cache"]),
                             ("the rate and the burst", ["per second", "per minute", "refill", "burst", "requests per"])],
         "Name the mechanism, say where its counter lives and give the rate it enforces."),
        ("Trade-offs", [("two options side by side", ["more exact", "cheaper", "versus", "whereas", "instead of", "rather than", "trade off", "tradeoff"]),
                        ("what each costs", ["costs", "memory", "log per", "overhead", "latency", "complexity"]),
                        ("a pick, with a reason", ["i would pick", "i'd pick", "i would choose", "i'd choose", "i would go with", "i'd go with"])],
         "A bucket allows bursts up to its size and costs one counter; a sliding window is exact but keeps a log per key. For shared team keys I'd pick the bucket and size it to the team."),
        ("Clarity", [("a question before designing", ["per user", "per api key", "is the limit", "do we", "who is the", "what is the"]),
                     ("a stated assumption", ["assume", "assuming", "let's say", "say we", "suppose"]),
                     ("an order to the answer", ["first", "then", "finally", "next", "second"])],
         "Ask what the limit is per, state what you assume, then walk through the design in order."),
        ("Edge cases", [("what happens when it fails", ["fail open", "fail closed", "goes down", "is down", "outage", "unavailable", "crashes"]),
                        ("two at once", ["race", "concurrent", "atomic", "lua", "same time", "two requests"]),
                        ("many servers or clocks", ["clock", "skew", "distributed", "multiple servers", "every server", "shared"])],
         "Say what happens when the store is down (fail open or closed, and what each risks) and how two requests at once stay correct."),
    ],
    "viva": [
        ("Clarity", [("what the choice was", ["i chose", "i picked", "i used", "i decided", "we chose"]),
                     ("why", ["because", "so that", "the reason"]),
                     ("in order", ["first", "then", "finally", "next"])],
         "Say the choice, then the reason, in that order."),
        ("Trade-offs", [("an alternative you didn't take", ["instead of", "rather than", "alternative", "could have", "versus", "or i could"]),
                        ("what the choice cost", ["cost", "downside", "drawback", "trade off", "tradeoff", "gave up"]),
                        ("when you would change it", ["if it grew", "at scale", "later", "would change", "next time", "switch to"])],
         "Name the option you left, what your choice cost, and the point where you'd change it."),
        ("Edge cases", [("a failure you thought of", ["fail", "breaks", "crash", "offline", "error", "timeout"]),
                        ("a limit you hit", ["limit", "slow", "bottleneck", "too many", "load"]),
                        ("something you tested", ["tested", "test", "measured", "tried", "benchmark"])],
         "Give one thing that breaks and how you found out."),
        ("Problem solving", [("the problem", ["problem", "needed", "wanted", "goal", "so users"]),
                             ("your part", ["i built", "i wrote", "i designed", "my part", "i did"]),
                             ("the result", ["result", "worked", "users", "it handled", "ended up"])],
         "Say the problem, what you built and what happened."),
    ],
    "pitch": [
        ("Pitching", [("who it is for", ["club", "students", "owners", "customers", "users", "aspirants", "teams"]),
                      ("the problem", ["problem", "lose", "waste", "pain", "struggle", "hard to"]),
                      ("why you", ["i built", "my own", "i started", "we built", "i ran"])],
         "Open with who hurts and why you, then the product."),
        ("Numbers", [("a market size", ["crore", "lakh", "million", "colleges", "campuses", "takers"]),
                     ("a price or cost", ["rupees", "per month", "a month", "per year", "price", "subscription"]),
                     ("where the number comes from", ["from", "source", "survey", "counted", "asked", "data"])],
         "Put a number on the market, one on the price, and say where each comes from."),
        ("Asking", [("an ask", ["raising", "looking for", "asking for", "our ask", "we want"]),
                    ("an amount", ["lakh", "crore", "thousand", "k", "rupees"]),
                    ("what it buys", ["buys", "to hire", "will pay for", "runway", "so we can", "to build"])],
         "Say what you're raising, how much, and what it buys."),
        ("Clarity", [("a plain first line", ["is a", "is an", "we help", "it lets"]),
                     ("an order", ["first", "then", "finally", "next"]),
                     ("a close", ["that is", "so we", "to sum", "in short", "thank"])],
         "One plain line on what it is, then the order: problem, product, ask."),
    ],
    "prof": [
        ("Asking", [("a clear request", ["would you", "could i", "can i", "i would like", "i'd like", "i am asking"]),
                    ("for something specific", ["summer", "project", "internship", "thesis", "reading", "research"]),
                    ("a size to the ask", ["weeks", "months", "hours", "hours a week", "ten weeks"])],
         "Make the request in one line: what, for how long."),
        ("Clarity", [("who you are", ["i am", "i'm", "my name"]),
                     ("why this lab", ["your lab", "your paper", "your work", "your course", "you taught"]),
                     ("an order", ["first", "then", "finally", "next"])],
         "Say who you are, why their lab, then the ask."),
        ("Problem solving", [("something you have done", ["i built", "i wrote", "i implemented", "i read", "i ran", "i did"]),
                             ("a skill they can use", ["python", "c++", "linux", "kernel", "go", "rust", "java"]),
                             ("a first step", ["first step", "i could start", "i can start", "start with", "begin with"])],
         "Name something you've already done that's close to their work, and the first step you'd take."),
        ("Pitching", [("what is in it for them", ["help", "save", "so you can", "for your lab", "take off your plate"]),
                      ("a specific idea", ["idea", "propose", "i would like to try", "i could try"]),
                      ("a way to follow up", ["email", "send", "follow up", "after this", "write to you"])],
         "Say what they get and leave a way to follow up."),
    ],
    # Mom Test style: past behaviour and costs earn marks, pitching and "would you" questions earn none
    "customer": [
        ("Asking", [("about the last time", ["last time", "last week", "yesterday", "walk me through", "tell me about the last"]),
                    ("how often or how much", ["how often", "how much", "how many", "every day", "per day", "a week"]),
                    ("what they do today", ["how do you", "what do you do", "what do you use", "right now", "at the moment"])],
         "Ask about the last time it happened: walk me through your last lunch rush, and how much did you lose?"),
        ("Listening", [("a follow-up why", ["why", "what happened", "what made", "how come"]),
                       ("asking for more", ["tell me more", "go on", "say more", "such as", "for example"]),
                       ("using their words", ["you said", "you mentioned", "earlier you", "you told me"])],
         "Pick up what they said: you mentioned the queue, why does it build up then? Tell me more."),
        ("Numbers", [("a cost or price", ["rupees", "cost", "pay for", "spend", "margin", "price"]),
                     ("a count or rate", ["how many", "per day", "per hour", "a day", "an hour", "percent", "every"]),
                     ("waste or loss", ["waste", "unsold", "throw", "lose", "loss", "left over", "leftover"])],
         "Get the numbers from them: how many plates a day, what does a plate cost you, how much goes unsold."),
        ("Clarity", [("a plain opening", ["i am", "i'm", "thanks for", "thank you for", "i'd like to learn", "i want to learn"]),
                     ("one question at a time", ["what", "how", "when", "who", "where"]),
                     ("a close", ["thank", "that helps", "that's helpful", "one last", "anything else"])],
         "Say why you are here, ask one open question at a time, and close with anything else I should know."),
    ],
}


def _sentences(text: str) -> list[tuple[int, int]]:
    return [(m.start(), m.end()) for m in re.finditer(r"[^.!?\n]+[.!?]?", text) if m.group().strip()]


def _quote(text: str, start: int) -> str:
    for a, b in _sentences(text):
        if a <= start < b:
            return text[a:b].strip()[:200]
    return text[:160].strip()


class Turn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    who: str = Field(pattern="^(you|them)$")
    text: str = Field(max_length=4000)


class Talk(BaseModel):
    model_config = ConfigDict(extra="forbid")
    turns: list[Turn] = Field(max_length=60)


@router.post("/talk/{room}/score")
def talk_score(sid: str, room: str, body: Talk) -> dict:
    """The rubric of a talk room, from what the student said. Same words in, same report out."""
    _sid(sid)
    rubric = RUBRICS.get(room)
    if rubric is None:
        raise HTTPException(404, "no such talk room")
    mine = [t.text for t in body.turns if t.who == "you" and t.text.strip()]
    said = "\n".join(mine)
    spoke = len(marking.WORD.findall(said)) >= 3
    rows = []
    for axis, checks, better in rubric:
        result = marking.mark(said, tuple(marking.Criterion(label, tuple(p)) for label, p in checks)) if spoke else None
        found = [c for c in (result["checks"] if result else []) if c["passed"]]
        level = 1 + len(found) if spoke else 0
        first = min((c["span"]["start"] for c in found), default=None)
        quote = _quote(said, first) if first is not None else (mine[0][:160] if mine else "")
        gaps = [c["criterion_id"] for c in (result["checks"] if result else []) if not c["passed"]]
        why = ("Found " + ", ".join(c["criterion_id"] for c in found) + "." if found else "Nothing here yet.") + (
            " Missing: " + ", ".join(gaps) + "." if gaps and found else "")
        rows.append({"k": axis, "level": level, "quote": quote, "why": why if spoke else "Nothing said to score.",
                     "better": better, "checks": [{"label": c["criterion_id"], "passed": c["passed"]} for c in (result["checks"] if result else [])]})
    low = min(rows, key=lambda r: r["level"]) if rows else None
    for r in rows:
        r["fix"] = r is low and r["level"] < 4
        if not r["fix"]:
            r.pop("better")
    solid = sum(1 for r in rows if r["level"] >= 3)
    head = (f"Solid on {solid} of {len(rows)}. {low['k']} is the one to fix." if low and low["fix"]
            else f"Solid on {solid} of {len(rows)}.")
    rid = record_run(sid, room=room, kind="talk", state="practice", headline=head, score=solid, of=len(rows),
                     axes={r["k"]: {"level": r["level"], "note": f'{r["level"]} of 4'} for r in rows if spoke},
                     detail={"turns": len(mine), "recipe": RECIPE, "words": len(marking.WORD.findall(said))})
    return {"run_id": rid, "headline": head, "solid": solid, "criteria": rows, "turns": len(mine), "recipe": RECIPE}


# ---------------------------------------------------------------------------------------------- the sprint (M21)

SPRINT_N = 80
SPRINT_SECONDS = 480
SPRINT_GRACE = 10  # seconds of slack: the client clock starts after its count-in, the server's at the start call


def sprint_items(seed: int, n: int = SPRINT_N) -> list[dict]:
    """The set for a seed: sums, four options, the key. The same seed always gives the same set."""
    r = random.Random(seed)
    out = []
    for i in range(n):
        kind = i % 5
        if kind == 0:
            x, y = r.randint(24, 96), r.randint(17, 89)
            q, a = f"{x} + {y}", x + y
        elif kind == 1:
            x, y = r.randint(120, 480), r.randint(36, 119)
            q, a = f"{x} − {y}", x - y
        elif kind == 2:
            x, y = r.randint(12, 39), r.randint(3, 9)
            q, a = f"{x} × {y}", x * y
        elif kind == 3:
            y, a = r.randint(3, 9), r.randint(11, 48)
            q = f"{a * y} ÷ {y}"
        else:
            p, x = r.choice([10, 20, 25, 50, 75]), r.randint(2, 18) * 20
            q, a = f"{p}% of {x}", p * x // 100
        near = [v for v in (a + 10, a - 10, a + 1, a - 1, a + 2, a - 9) if v > 0 and v != a]
        wrong: list[int] = []
        while len(wrong) < 3:
            v = r.choice(near)
            if v not in wrong:
                wrong.append(v)
        right = r.randint(0, 3)
        options = list(wrong)
        options.insert(right, a)
        out.append({"q": q, "options": options, "right": right})
    return out


def _sprint_row(conn, sid: str, run: UUID, *, lock: bool = False) -> dict:
    row = conn.execute("SELECT id, detail, finished_at FROM p1_arena_runs WHERE student_id=%s AND id=%s AND room='sprint'"
                       + (" FOR UPDATE" if lock else ""), (sid, run)).fetchone()
    if row is None:
        raise HTTPException(404, "no such sprint")
    return row


@router.post("/sprint", status_code=201)
def sprint_start(sid: str) -> dict:
    """A new run. Any run left open is dropped (a sprint nobody finished never counts or becomes a ghost)."""
    _sid(sid)
    seed = random.SystemRandom().randrange(1, 2**31)
    rid = uuid4()
    with db.connect(autocommit=False) as conn:
        conn.execute("DELETE FROM p1_arena_runs WHERE student_id=%s AND room='sprint' AND finished_at IS NULL", (sid,))
        conn.execute("""INSERT INTO p1_arena_runs (id, student_id, room, kind, title, state, headline, detail)
                        VALUES (%s,%s,'sprint','sprint',%s,'live','',%s)""",
                     (rid, sid, TITLES["sprint"], Jsonb({"seed": seed, "started_at": _now(), "picks": []})))
    items = sprint_items(seed)
    return {"run_id": str(rid), "seconds": SPRINT_SECONDS, "n": SPRINT_N,
            "items": [{"q": it["q"], "options": it["options"]} for it in items], "ghost": _ghost(_runs(sid))}


class SprintAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    i: int = Field(ge=0, lt=SPRINT_N)
    choice: int | None = Field(None, ge=0, le=3)  # None skips


@router.post("/sprint/{run}/answer")
def sprint_answer(sid: str, run: UUID, body: SprintAnswer) -> dict:
    """One answer, forward only: it must be the next sum, and the server's clock must still be running."""
    _sid(sid)
    with db.connect(autocommit=False) as conn:
        row = _sprint_row(conn, sid, run, lock=True)
        d = row["detail"]
        if row["finished_at"] is not None:
            raise HTTPException(409, "this sprint is over")
        if _now() > d["started_at"] + SPRINT_SECONDS + SPRINT_GRACE:
            raise HTTPException(409, "the clock ran out")
        if body.i != len(d["picks"]):
            raise HTTPException(409, "sums go forward only; this is not the next one")
        item = sprint_items(d["seed"])[body.i]
        t = "skip" if body.choice is None else "right" if body.choice == item["right"] else "wrong"
        d["picks"].append(t)
        conn.execute("UPDATE p1_arena_runs SET detail=%s WHERE student_id=%s AND id=%s", (Jsonb(d), sid, run))
    return {"t": t, "i": body.i}


def _band(v: float, steps: tuple[float, float, float, float]) -> int:
    return sum(1 for s in steps if v >= s)


@router.post("/sprint/{run}/finish")
def sprint_finish(sid: str, run: UUID) -> dict:
    """Score the run from what the server saw: +1 right, -1 wrong, 0 skip; sums not reached stay blank."""
    _sid(sid)
    runs_before = _runs(sid)
    ghost = _ghost(runs_before)
    with db.connect(autocommit=False) as conn:
        row = _sprint_row(conn, sid, run, lock=True)
        d = row["detail"]
        if row["finished_at"] is not None:
            raise HTTPException(409, "this sprint is already recorded")
        ticks = d["picks"] + ["blank"] * (SPRINT_N - len(d["picks"]))
    right, wrong = ticks.count("right"), ticks.count("wrong")
    reached = SPRINT_N - ticks.count("blank")
    score = right - wrong
    past = (score - ghost["score"]) if ghost else None
    head = (f"{score}, your first ghost." if ghost is None else
            f"{score}, {past} past your ghost." if past > 0 else f"{score}, level with your ghost." if past == 0
            else f"{score}, {-past} short of your ghost.")
    answered = right + wrong
    acc = right / answered if answered else 0
    rid = record_run(sid, room="sprint", kind="sprint", state="counted", headline=head, score=score, of=SPRINT_N,
                     axes={"Mental maths": {"level": _band(score, (1, 20, 40, 60)), "note": f"score {score}, {right} right of {answered} answered"},
                           "Speed": {"level": _band(reached, (1, 20, 40, 60)), "note": f"{reached} of {SPRINT_N} reached in 8 minutes"}},
                     detail={**d, "ticks": ticks, "right": right, "wrong": wrong, "reached": reached, "accuracy": round(acc, 3)},
                     run_id=run)
    return {"run_id": rid, "score": score, "right": right, "wrong": wrong, "reached": reached, "ticks": ticks,
            "accuracy": round(acc, 3), "headline": head, "ghost": ghost, "past_ghost": past}


# ---------------------------------------------------------------------------------------------- market-making

MARKET_TURNS = 4
MARKET_DICE = 3
# Prices are integer half-points (the engine works in whole ticks): 21 means 10.5, the mean of three dice.
MARKET_START = 21


def _market_scenario(seed: int, dice: list[int]) -> dict:
    """The engine's own scenario shape (bank/games/market_making/scenarios.json), cut to 4 rounds. Round r's quote
    meets a fair value that already holds die r (a jump of 2d-7 half-points off the mean), so informed traders
    know what the die said. volatility adds a small drift the student never sees: that is the hidden part."""
    return {"seed": seed, "description": "Three dice", "start": MARKET_START, "turns": MARKET_TURNS, "trend": 0,
            "volatility": 1, "jumps": {str(i): 2 * d - 7 for i, d in enumerate(dice)}, "informed": 0.4, "traders": 3,
            "limit": 10, "tick_size": 1, "spread_band": [2, 6]}


def _market_game(d: dict) -> Game:
    """Replay the saved quotes through the engine: same seed, same quotes, same fills, nothing else stored."""
    game = Game(_market_scenario(d["seed"], d["dice"]))
    for q in d["quotes"]:
        game.quote(q["bid"], q["ask"], q["size"])
    return game


def _market_public(d: dict, game: Game) -> dict:
    """What the student may see: dice shown so far, their own fills and position. Never the fair value."""
    turn = game.turn
    shown = d["dice"][:min(turn + 1, MARKET_DICE)] if turn < MARKET_TURNS else d["dice"]
    rounds = [{"bid": q["bid"], "ask": q["ask"], "size": q["size"], "fills": [{k: t[k] for k in ("side", "price", "size")} for t in row["trades"]]}
              for q, row in zip(d["quotes"], game.history)]
    return {"turn": min(turn + 1, MARKET_TURNS), "turns": MARKET_TURNS, "done": turn >= MARKET_TURNS, "dice_shown": shown,
            "new_die": None if turn >= MARKET_TURNS or turn >= MARKET_DICE else d["dice"][turn],
            "prior": MARKET_START, "unit": "half-points", "inventory": game.inventory, "inventory_limit": game.scenario["limit"],
            "cash": game.cash, "rounds": rounds}


def _market_row(conn, sid: str, run: UUID, *, lock: bool = False) -> dict:
    row = conn.execute("SELECT id, detail, finished_at FROM p1_arena_runs WHERE student_id=%s AND id=%s AND room='market'"
                       + (" FOR UPDATE" if lock else ""), (sid, run)).fetchone()
    if row is None:
        raise HTTPException(404, "no such market run")
    return row


@router.post("/market", status_code=201)
def market_start(sid: str) -> dict:
    """A new market: three hidden dice and a seed, kept server-side. An unfinished run is dropped, as the sprint does."""
    _sid(sid)
    rng = random.SystemRandom()
    detail = {"seed": rng.randrange(1, 2**31), "dice": [rng.randint(1, 6) for _ in range(MARKET_DICE)], "quotes": [], "started_at": _now()}
    rid = uuid4()
    with db.connect(autocommit=False) as conn:
        conn.execute("DELETE FROM p1_arena_runs WHERE student_id=%s AND room='market' AND finished_at IS NULL", (sid,))
        conn.execute("""INSERT INTO p1_arena_runs (id, student_id, room, kind, title, state, headline, detail)
                        VALUES (%s,%s,'market','market',%s,'live','',%s)""", (rid, sid, TITLES["market"], Jsonb(detail)))
    return {"run_id": str(rid), **_market_public(detail, _market_game(detail))}


class MarketQuote(BaseModel):
    model_config = ConfigDict(extra="forbid")
    bid: int = Field(ge=0, le=100)
    ask: int = Field(ge=0, le=100)
    size: int = Field(1, ge=1, le=5)


@router.post("/market/{run}/quote")
def market_quote(sid: str, run: UUID, body: MarketQuote) -> dict:
    """One round: the engine fills the two-sided quote against its traders. Returns this round's fills and the next state."""
    _sid(sid)
    if body.bid >= body.ask:
        raise HTTPException(422, "the bid must be below the ask")
    with db.connect(autocommit=False) as conn:
        row = _market_row(conn, sid, run, lock=True)
        d = row["detail"]
        if row["finished_at"] is not None:
            raise HTTPException(409, "this market is over")
        if len(d["quotes"]) >= MARKET_TURNS:
            raise HTTPException(409, "all four rounds are quoted; finish the run")
        game = _market_game(d)
        fills = game.quote(body.bid, body.ask, body.size)
        d["quotes"].append({"bid": body.bid, "ask": body.ask, "size": body.size})
        conn.execute("UPDATE p1_arena_runs SET detail=%s WHERE student_id=%s AND id=%s", (Jsonb(d), sid, run))
    return {"fills": fills, **_market_public(d, game)}


@router.post("/market/{run}/finish")
def market_finish(sid: str, run: UUID) -> dict:
    """Score by code from the engine's own metrics, record it, and only now reveal the dice and the true value."""
    _sid(sid)
    with db.connect(autocommit=False) as conn:
        row = _market_row(conn, sid, run, lock=True)
        d = row["detail"]
        if row["finished_at"] is not None:
            raise HTTPException(409, "this market is already recorded")
        if len(d["quotes"]) < MARKET_TURNS:
            raise HTTPException(409, f"quote all {MARKET_TURNS} rounds first")
        game = _market_game(d)
    m = game.scores()
    pnl = m["pnl"]
    in_band = round(m["spread_discipline"] * MARKET_TURNS)
    fair = game.history[-1]["fair"]
    head = f"P&L {'+' if pnl >= 0 else '−'}{abs(pnl)} over {MARKET_TURNS} rounds"
    # A fixed-scenario room: practice, so the record caps it at Solid. Bands are the room's own, in half-points.
    rid = record_run(sid, room="market", kind="market", state="practice", headline=head, score=pnl, of=None,
                     axes={"Probability": {"level": _band(pnl, (1, 5, 9, 13)), "note": f"P&L {pnl} against a hidden sum of {sum(d['dice'])}"},
                           "Numbers": {"level": _band(in_band, (1, 2, 3, 4)), "note": f"{in_band} of {MARKET_TURNS} spreads inside 2 to 6 half-points"}},
                     detail={**d, "metrics": m, "fair": fair, "recipe": RECIPE}, run_id=run)
    return {"run_id": rid, "headline": head, "pnl": pnl, "metrics": m, "dice": d["dice"], "sum": sum(d["dice"]),
            "fair": fair, "fair_value": fair / 2, "rounds": _market_public(d, game)["rounds"]}


# ---------------------------------------------------------------------------------------------- Studio hand-in

STUDIO_WS = {"sheet": "Sheet", "canvas": "Canvas", "pad": "Pad", "talk": "Talk"}


class Handin(BaseModel):
    model_config = ConfigDict(extra="forbid")
    goal: str = Field("backend", max_length=60)  # a track, or a profile goal id: mapped below, never a 422 for a goal
    text: str = Field("", max_length=24_000)  # the Pad's page, or the Talk's pitch
    answers: list[str] = Field(default_factory=list, max_length=8)  # the Talk's replies to the panel
    cells: dict[str, str] = Field(default_factory=dict, max_length=80)  # the Sheet, as typed
    spec: dict[str, str | int | float | bool] = Field(default_factory=dict, max_length=12)  # the Canvas


@router.post("/studio/{ws}/handin")
def studio_handin(sid: str, ws: str, body: Handin) -> dict:
    """What a Studio room handed in, checked again by code here. Practised: it is recorded and moves no level."""
    _sid(sid)
    if ws not in STUDIO_WS:
        raise HTTPException(404, "no such workspace")
    body.goal = body.goal if body.goal in ("backend", "quant", "founder") else GOALS.get(body.goal, "backend")
    if any(len(k) > 4 or len(v) > 600 for k, v in body.cells.items()):
        raise HTTPException(422, "a sheet cell is too long")
    if any(len(a) > 4000 for a in body.answers):
        raise HTTPException(422, "an answer is too long")
    checks = (arena_studio.pad(body.text) if ws == "pad" else arena_studio.canvas(body.spec) if ws == "canvas"
              else arena_studio.pitch(body.goal, body.text, body.answers) if ws == "talk" else arena_studio.sheet(body.cells))
    passed = sum(1 for c in checks if c["pass"])
    rid = record_run(sid, room=ws, kind="studio", state="practice", title=f"Studio: {STUDIO_WS[ws]}",
                     headline=f"{passed} of {len(checks)} checks pass.", score=passed, of=len(checks),
                     detail={"recipe": arena_studio.__name__, "checks": [{"id": c["id"], "pass": c["pass"]} for c in checks]})
    return {"run_id": rid, "status": "Practised", "evidence_weight": 0, "checks": checks, "passed": passed}
