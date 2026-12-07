"""Optional practice. Challenge results stay separate from assessment evidence."""

from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
from math import floor
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field, StrictBool, StrictInt

from prototype.api import db, flags, grading, kg_read, views
from prototype.api.config import get_challenge_settings
from prototype.api.engine import world

router = APIRouter(prefix="/api/students/{sid}/challenges")
MIN_CARDS = 3
MAX_CARDS = 5
CALIBRATION_DAYS = 30


class DayRequest(BaseModel):
    day: int | None = Field(None, ge=0)


class Judgment(BaseModel):
    question_id: str = Field(min_length=1, max_length=256)
    response: StrictInt | list[StrictInt] | str
    sure: StrictBool | None = None


class DeckAnswer(Judgment):
    day: int = Field(ge=0)
    hinted: StrictBool = False


class GhostFinish(BaseModel):
    run_id: UUID
    answers: list[Judgment] = Field(max_length=MAX_CARDS)


def _reject(status: int, reason: str, **detail) -> None:
    raise HTTPException(status, {"reason": reason, **detail})


def _now() -> datetime:
    return datetime.now(timezone.utc)


@contextmanager
def _request(sid, feature, expected_day=None):
    settings = get_challenge_settings()
    if not getattr(settings, feature):
        _reject(403, "disabled", feature=feature)
    w = world()
    with w.lock, db.cursor() as cur, cur.connection.transaction():
        if sid not in w.student_ids:
            _reject(404, "unknown_student")
        cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (f"p1_challenges:{sid}",))
        day = floor(w.clock(sid))
        if expected_day is not None and expected_day != day:
            _reject(409, "day_changed", day=day)
        yield w, cur, day, settings


def _new_cards(w, sid, day, goal_id, unavailable):
    goal = w.kg.goals.get(goal_id)
    if goal is None:
        return []
    profile = w.profile(sid)
    topics = set(goal.targets) - profile.locked_out_nodes
    states = w.states(sid)
    due = {topic for topic in topics if (state := states.get(topic)) and state.proficiency_demonstrated
           and state.next_review_day is not None and state.next_review_day <= day}
    due = sorted(due, key=lambda topic: (len(w.kg.prereqs(topic)), topic))

    def rank(qid):
        return sha256(f"{sid}:{day}:{qid}".encode()).digest()

    def graded(topic_list):
        found = {}
        for topic in topic_list:
            for resource in w.kg.resources_for(topic):
                if resource.activity not in views.ASSESSED:
                    continue
                qid = kg_read.question_id(resource.id)
                key = None if qid in unavailable else kg_read.key_for(qid)
                if key and key[0].gradable:
                    found.setdefault(qid, {})[topic] = key[1]["difficulty"] or 0
        return found

    candidates = graded(sorted(topics))
    ordered = sorted(candidates, key=rank)
    if len(candidates) < MIN_CARDS:
        # the goal's own topics can't fill a deck (an outside-study goal): deal from the graded topics in this
        # week's plan, today's first, after any goal cards
        week = [t for t in plan_topics(w, sid) if t not in topics]
        extra = {qid: by for qid, by in graded(week).items() if qid not in candidates}
        candidates.update(extra)
        ordered += sorted(extra, key=rank)
    first_topic = {qid: next(iter(candidates[qid])) for qid in ordered}
    picks = {}
    for topic in due:
        qid = next((q for q in ordered if q not in picks and topic in candidates[q]), None)
        if qid is not None:
            picks[qid] = {"question_id": qid, "topic": topic, "kind": "recall"}
        if len(picks) == MIN_CARDS:
            break
    hard = [(qid, topic) for qid in ordered if qid not in picks
            for topic, difficulty in candidates[qid].items() if difficulty >= 7
            and topic in states and states[topic].proficiency_demonstrated]
    if hard:
        qid, topic = hard[0]
        picks[qid] = {"question_id": qid, "topic": topic, "kind": "chocolate"}
    for qid in ordered:
        if len(picks) >= MAX_CARDS:
            break
        picks.setdefault(qid, {"question_id": qid, "topic": first_topic[qid], "kind": "practice"})
    for card in picks.values():
        card["from"] = "goal" if card["topic"] in topics else "week"
    return list(picks.values())


def plan_topics(w, sid) -> list[str]:
    """This week's plan topics, today's placed sessions first."""
    from prototype.api import riff_pages

    days = riff_pages.plan_days(w, sid)
    today = next((d for d in days["days"] if d["on"] == days["today"]), {})
    first = [s["card"] for s in today.get("sessions", [])]
    return list(dict.fromkeys(first + [b["topic"] for b in views.week(w, sid)["blocks"]]))


def _unavailable(cur, sid):
    cur.execute("SELECT question_id FROM p1_retired_questions")
    return {r["question_id"] for r in cur.fetchall()} | flags.held_questions(sid)


def _daily_row(cur, w, sid, day, *, draw=True):
    cur.execute("SELECT * FROM p1_challenge_days WHERE student_id=%s AND day=%s", (sid, day))
    row = cur.fetchone()
    if row is None:
        goal_id = w.profile(sid).goal_id
        cards = _new_cards(w, sid, day, goal_id, _unavailable(cur, sid)) if draw else []
        cur.execute(
            "INSERT INTO p1_challenge_days (student_id, day, goal_id, cards) "
            "VALUES (%s,%s,%s,%s) RETURNING *",
            (sid, day, goal_id, Jsonb(cards)),
        )
        row = cur.fetchone()
    return row


def _visible_cards(cur, w, sid, row):
    profile = w.profile(sid)
    if profile.goal_id != row["goal_id"]:
        return []
    unavailable = _unavailable(cur, sid)
    goal = w.kg.goals.get(profile.goal_id)
    topics = set(goal.targets) - profile.locked_out_nodes if goal else set()
    return [card for card in row["cards"] if card["question_id"] not in unavailable
            and (card["topic"] in topics or card.get("from") == "week")
            and (key := kg_read.key_for(card["question_id"])) and key[0].gradable]


def _public_cards(cards):
    return [{**kg_read.item_public(card["question_id"]), **card} for card in cards]


def _daily_view(cur, w, sid, row):
    results = row["results"]
    cards, reason = [], None
    if row["stopped"]:
        status = "stopped"
    elif w.profile(sid).goal_id != row["goal_id"]:
        status = "goal_changed"
    else:
        cards = _visible_cards(cur, w, sid, row)
        if len(cards) < MIN_CARDS:
            status, cards = "insufficient_cards", []
            # Designer, Founder, Civil Services have no graded targets in the kg (outside-study goals): say so, not just "short"
            goal = w.kg.goals.get(w.profile(sid).goal_id)
            reason = "goal_has_no_graded_topics" if goal is None or not goal.targets else "too_few_graded_questions"
        else:
            status = "complete" if all(c["question_id"] in results for c in cards) else "ready"
            if any(c.get("from") == "week" for c in cards):
                reason = "from your courses this week"
    return {
        "day": row["day"], "status": status, "reason": reason, "cards": _public_cards(cards),
        "progress": {"answered": len(results), "correct": sum(r["correct"] for r in results.values()),
                     "total": len(cards) if cards else len(row["cards"])},
        "results": list(results.values()),
    }


def _grade(answer, settings):
    if settings.confidence_bet and answer.sure is None:
        _reject(422, "judgment_required")
    key = kg_read.key_for(answer.question_id)[0]
    response = answer.response
    valid = (
        (key.format == "mcq" and type(response) is int and response >= 0)
        or (key.format == "msq" and isinstance(response, list) and bool(response)
            and all(option >= 0 for option in response))
        or (key.format == "numeric" and grading.is_numeric_response(str(response).strip()))
    )
    if not valid:
        _reject(422, "invalid_response", question_id=answer.question_id)
    return {"question_id": answer.question_id, "correct": grading.grade(key, response),
            "sure": answer.sure if settings.confidence_bet else None}


def _remember_judgments(row, results):
    for result in results:
        if result["sure"] is not None:
            row["judgments"].setdefault(result["question_id"], result)


@router.get("/daily")
def daily(sid: str) -> dict:
    with _request(sid, "daily_challenge") as (w, cur, day, _):
        return _daily_view(cur, w, sid, _daily_row(cur, w, sid, day))


@router.post("/daily/answers")
def answer_daily(sid: str, body: DeckAnswer) -> dict:
    fresh = None
    with _request(sid, "daily_challenge", body.day) as (w, cur, day, settings):
        row = _daily_row(cur, w, sid, day)
        view = _daily_view(cur, w, sid, row)
        if view["status"] not in ("ready", "complete"):
            _reject(409, view["status"])
        qid = body.question_id
        card = next((c for c in view["cards"] if c["question_id"] == qid), None)
        if card is None:
            _reject(409, "card_not_in_deck")
        missed = None
        if qid not in row["results"]:
            result = row["results"][qid] = _grade(body, settings)
            fresh = (card["topic"], qid, result["correct"], day)
            result["hinted"] = body.hinted
            _remember_judgments(row, [result])
            cur.execute(
                "UPDATE p1_challenge_days SET results=%s, judgments=%s WHERE student_id=%s AND day=%s",
                (Jsonb(row["results"]), Jsonb(row["judgments"]), sid, day),
            )
            view = _daily_view(cur, w, sid, row)
            if result["correct"] is False:
                missed = next((c["topic"] for c in row["cards"] if c["question_id"] == qid), None)
        out = {"result": row["results"][qid], "deck": view}
    if missed:  # after the deck's transaction: the miss goes into the notebook under the card's skill
        from prototype.api import explain, notebook_filing

        notebook_filing.file_miss(w, sid, qid, missed, body.response, f"Today · a check on {explain.topic_name(missed)}")
    if fresh:  # graded now (a repeat of the same card is answered from the stored result and sends nothing)
        from prototype.api import core_loop_runtime

        core_loop_runtime.bridge(w, sid, fresh[0], fresh[1], source="daily_deck", correct=fresh[2],
                                 hints=1 if body.hinted else 0, key=f"day{fresh[3]}")
    return out


@router.post("/daily/stop")
def stop_daily(sid: str, body: DayRequest) -> dict:
    with _request(sid, "stop_line", body.day) as (w, cur, day, _):
        row = _daily_row(cur, w, sid, day, draw=False)
        if not row["stopped"]:
            cur.execute("UPDATE p1_challenge_days SET stopped=true WHERE student_id=%s AND day=%s", (sid, day))
            row["stopped"] = True
        return _daily_view(cur, w, sid, row)


@router.post("/ghost/start")
def start_ghost(sid: str, body: DayRequest) -> dict:
    with _request(sid, "ghost_run", body.day) as (w, cur, day, _):
        row = _daily_row(cur, w, sid, day)
        if row["stopped"]:
            _reject(409, "stopped")
        cards = _visible_cards(cur, w, sid, row)
        if len(cards) < MIN_CARDS:
            _reject(409, "insufficient_cards")
        card_set = sorted(card["question_id"] for card in cards)
        cur.execute(
            "SELECT run_id, card_set, best_seconds FROM p1_challenge_ghosts "
            "WHERE student_id=%s AND day=%s AND result IS NULL", (sid, day),
        )
        active = cur.fetchone()
        if active is not None:
            if active["card_set"] != card_set:
                _reject(409, "deck_changed")
            run_id, best = active["run_id"], active["best_seconds"]
        else:
            now = _now()
            cur.execute(
                "SELECT min((result->>'elapsed_seconds')::float8) AS best FROM p1_challenge_ghosts "
                "WHERE student_id=%s AND day<=%s AND card_set=%s AND (result->>'qualified')::boolean "
                "AND started_at + (result->>'elapsed_seconds')::float8 * interval '1 second' <= %s",
                (sid, day, card_set, now),
            )
            best, run_id = cur.fetchone()["best"], uuid4()
            cur.execute(
                "INSERT INTO p1_challenge_ghosts (student_id, day, run_id, cards, card_set, started_at, best_seconds) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (sid, day, run_id, Jsonb(cards), card_set, now, best),
            )
        return {"run_id": run_id.hex, "day": day, "cards": _public_cards(cards), "best_seconds": best}


@router.post("/ghost/finish")
def finish_ghost(sid: str, body: GhostFinish) -> dict:
    with _request(sid, "ghost_run") as (w, cur, day, settings):
        cur.execute(
            "SELECT * FROM p1_challenge_ghosts WHERE student_id=%s AND run_id=%s", (sid, body.run_id),
        )
        run = cur.fetchone()
        if run is None:
            _reject(404, "unknown_run")
        if run["result"] is not None:
            return run["result"]
        if run["day"] != day:
            _reject(409, "day_changed", day=day)
        row = _daily_row(cur, w, sid, day)
        if row["stopped"]:
            _reject(409, "stopped")
        if run["card_set"] != sorted(c["question_id"] for c in _visible_cards(cur, w, sid, row)):
            _reject(409, "deck_changed")
        if run["card_set"] != sorted(a.question_id for a in body.answers):
            _reject(409, "answer_set_mismatch")
        results = [_grade(a, settings) for a in body.answers]
        elapsed = (_now() - run["started_at"]).total_seconds()
        if elapsed <= 0:
            _reject(409, "clock_unavailable")
        best = run["best_seconds"]
        qualified = all(r["correct"] for r in results)
        result = {
            "run_id": body.run_id.hex, "day": day, "elapsed_seconds": elapsed, "best_seconds": best,
            "qualified": qualified, "beat_ghost": qualified and best is not None and elapsed < best,
            "results": results,
        }
        _remember_judgments(row, results)
        cur.execute(
            "UPDATE p1_challenge_days SET judgments=%s WHERE student_id=%s AND day=%s",
            (Jsonb(row["judgments"]), sid, day),
        )
        cur.execute(
            "UPDATE p1_challenge_ghosts SET result=%s WHERE student_id=%s AND run_id=%s",
            (Jsonb(result), sid, body.run_id),
        )
        return result


@router.get("/confidence")
def confidence(sid: str) -> dict:
    with _request(sid, "confidence_bet") as (_, cur, day, settings):
        cur.execute(
            "SELECT judgments FROM p1_challenge_days WHERE student_id=%s AND day BETWEEN %s AND %s",
            (sid, day - CALIBRATION_DAYS + 1, day),
        )
        judgments = [result for row in cur.fetchall() for result in row["judgments"].values()]
        count = len(judgments)
        sure = [result for result in judgments if result["sure"]]
        right = sum(result["correct"] for result in sure)
        return {
            "window_days": CALIBRATION_DAYS,
            "judgments": count,
            "calibration": {"sure": len(sure), "sure_and_right": right,
                            "rate": right / len(sure) if sure else None} if count >= 20 else None,
            "engine_eligible": settings.confidence_engine and count >= 50 and bool(sure),
        }
