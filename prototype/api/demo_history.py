"""The walk-through students' last two weeks, replayed through their own routes at reset (DEMO_HISTORY=1).

For each demo student (config.DEMO_STUDENTS) the calendar's day 0 moves 14 days before FUNDA_DEMO_DATE and the
student's clock walks those days, the way the admin time machine moves a clock. On each day the same functions the
routes call do the work:
  * Notebook: a topic's 60-second check (main.topic_check / topic_check_answers, no evidence) with one question
    missed, saved like Today's "Save to notebook" (notebook.save), plus one line the student typed about their topic;
  * checks: CoreLoop's practice routes (core_loop_runtime.next_question / answer) on that day's placed sessions,
    a few evenings skipped. No topic gets more than two answers, so nothing is newly proven, and topics the onboarding
    diagnostic or a claim already speaks for are left alone (their /model states stay as seeded);
  * Arena: rounds on the student's own track through arena's routes (graded by code, no model).
The Notebook and Arena rows those routes write carry the database's time; each is then dated the replayed evening it
belongs to (20:10 India time), so nothing kept or played is dated after the student's today.
Deterministic: every choice comes from a hash of the student, day and topic. No model calls.
"""

from __future__ import annotations

import hashlib
import logging
import os
from datetime import datetime, time as clock_time, timedelta, timezone

log = logging.getLogger("funda.demo_history")

FLAG = "DEMO_HISTORY"
DAYS = 14
# The evening, as a fraction of a clock day: CoreLoop dates an answer 09:00 UTC + the clock (core_loop_runtime.now_for),
# so 5/24 is 14:00 UTC, 19:30 in India, on the same calendar date as the host's floor(clock).
EVENING = 5.0 / 24
SKIPPED = 2  # evenings missed in the two weeks
PER_DAY = 1  # topics answered on a studied evening
MAX_ANSWERS = 8  # answers in the two weeks (each one re-plans, as the route does), on evenings spread over both weeks
PER_TOPIC = 2  # answers per topic in the two weeks: below what proves a topic

# One line each student typed in their Notebook about the topic they are working on.
OWN_WORDS = {
    "N01": ("recursion", "Recursion: write the base case first, then trust the smaller call. The call stack unwinds "
                         "in reverse, which is why the prints come out backwards."),
    "C011": ("linear_algebra", "Eigenvectors are the directions a matrix only stretches. Check one by multiplying it "
                               "back: Av should be a multiple of v."),
    "S037": ("getting_users", "Getting users: pick one channel where the first ten already gather and talk to them "
                              "by hand before building anything that scales."),
}


NOTE_DAYS = (2, 4, 6)  # the evenings the missed questions were kept
OWN_WORDS_DAY = 9
ARENA_DAYS = (10, 13)  # the evenings of the Arena rounds


def _evening_at(day: int, minutes: int = 0) -> datetime:
    """20:10 India time on day `day` of the two weeks (day 0 is 14 days before the demo date), the time a row the
    replay writes carries, so nothing it keeps is dated after the student's today."""
    from prototype.api import calendar_student

    on = calendar_student.today_date() - timedelta(days=DAYS - day)
    return datetime.combine(on, clock_time(14, 40), tzinfo=timezone.utc) + timedelta(minutes=minutes)


def enabled() -> bool:
    return os.environ.get(FLAG, "") == "1"


def _h(*parts) -> int:
    return int(hashlib.sha1("|".join(map(str, parts)).encode()).hexdigest()[:8], 16)


def _left_alone(w, sid: str) -> set[str]:
    """Topics the onboarding diagnostic or a claim already speaks for."""
    p = w.profile(sid)
    return set(p.prior_diagnostic) | set(p.diagnostic_strong) | set(p.self_declared_skills)


def _responses(qid: str):
    """(right, wrong) responses for a question code can grade, else None."""
    from prototype.api import grading, kg_read

    k = kg_read.key_for(qid)
    if k is None or not k[0].gradable:
        return None
    key, row = k
    if key.format == "numeric":
        right = (f"{key.rational.numerator}/{key.rational.denominator}" if key.rational is not None
                 else f"{key.correct:.{max(0, key.decimals)}f}")
        wrong = str(round(float(key.rational if key.rational is not None else key.correct) * 2 + 7, 2))
        return (right, wrong) if grading.grade(key, right) and grading.grade(key, wrong) is False else None
    if key.format not in ("mcq", "msq"):
        return None
    n = len(row["options"] or [])
    others = [i for i in range(n) if i not in key.correct]
    if not others:
        return None
    if key.format == "mcq":
        return min(key.correct), others[0]
    return sorted(key.correct), [others[0]]


def _week_topics(w, sid: str) -> list[str]:
    from prototype.api import views

    return [b["topic"] for b in views.week(w, sid)["blocks"]]


def _course_of(w, topic: str) -> str | None:
    """The course that teaches a topic most, for the Notebook book it is filed in."""
    best = max(((c.teaches.get(topic, 0), code) for code, c in w.kg.courses.items()), default=(0, None))
    return best[1] if best[0] > 0 else None


# ---------------------------------------------------------------------------------------------- Notebook

def notebook_items(w, sid: str, n_missed: int = 3) -> int:
    """Missed questions from 60-second checks, saved with the right answer, and one line in the student's words."""
    from fastapi import HTTPException

    from prototype.api import db, main, notebook
    from prototype.api.explain import topic_name

    def kept_on(source_id: str, at: datetime) -> None:  # the row the route wrote, dated the evening it was kept
        with db.cursor() as cur:
            cur.execute("UPDATE p1_notebook_versions SET created_at=%s WHERE student_id=%s AND source_id=%s",
                        (at, sid, source_id))

    saved, skip = 0, _left_alone(w, sid)
    for topic in _week_topics(w, sid):
        if saved >= n_missed:
            break
        if topic in skip:
            continue
        try:
            qs = main.topic_check(sid, topic)["questions"]
        except HTTPException:
            continue
        q = next((x for x in qs if _responses(x["question_id"])), None)
        if q is None:
            continue
        _, wrong = _responses(q["question_id"])
        graded = main.topic_check_answers(sid, topic, main.BlockAnswers(answers=[main.Answer(
            item_id=q["item_id"], response=wrong, seconds=40 + _h(sid, topic) % 50)]))
        r = graded["results"][0]
        if r["correct"] is not False:
            continue
        name = topic_name(topic)
        content = {"kind": "question", "text": q["text"], "from": f"Today · a check on {name}",
                   "yours": q["options"][wrong], "right": r["answer"], "options": q["options"]}
        if r.get("solution"):
            content["solution"] = r["solution"]
        home = _course_of(w, topic)
        if home:
            content["home"] = home
        notebook.save(sid, notebook.BlockSave(kind="question", source_id=f"item-{q['question_id']}", skill_id=name,
                                              author="verbatim", content=content))
        kept_on(f"item-{q['question_id']}", _evening_at(NOTE_DAYS[saved % len(NOTE_DAYS)], saved))
        saved += 1
    if sid in OWN_WORDS:
        topic, text = OWN_WORDS[sid]
        content = {"kind": "own", "text": text, "from": "Typed in your Notebook"}
        notebook.save(sid, notebook.BlockSave(kind="own words", source_id=f"own-{sid}-{topic}",
                                              skill_id=topic_name(topic) if topic in w.kg.micro else topic.replace("_", " ").capitalize(),
                                              author="student", content=content))
        kept_on(f"own-{sid}-{topic}", _evening_at(OWN_WORDS_DAY))
        saved += 1
    return saved


# ---------------------------------------------------------------------------------------------- the two weeks

def _start_two_weeks_back(w, sid: str) -> None:
    """Day 0 of the student's calendar becomes 14 days before the demo date, and the clock goes back to day 0."""
    from prototype.api import calendar_student, db

    calendar_student.student_anchor(w, sid)  # the calendar row exists
    with db.cursor() as cur:
        cur.execute("UPDATE p1_calendar_settings SET anchor_date=%s WHERE student_id=%s",
                    (calendar_student.today_date() - timedelta(days=DAYS), sid))
    w.set_clock(sid, 0.0)


def _skipped_days(sid: str) -> set[int]:
    order = sorted(range(DAYS), key=lambda d: _h(sid, "skip", d))
    return set(order[:SKIPPED])


def _answer_days(sid: str) -> list[int]:
    """The evenings with answers: MAX_ANSWERS of the studied days, spread evenly over both weeks."""
    studied = [d for d in range(DAYS) if d not in _skipped_days(sid)]
    n = min(MAX_ANSWERS, len(studied))
    return sorted({studied[round(i * (len(studied) - 1) / max(1, n - 1))] for i in range(n)})


def checks(w, sid: str) -> dict:
    """The evenings: CoreLoop questions on each day's placed sessions, mostly right."""
    from fastapi import HTTPException

    from prototype.api import core_loop_runtime as cl, riff_pages

    skip = _left_alone(w, sid)
    answered: dict[str, int] = {}
    out = {"answers": 0, "right": 0, "days": set()}
    for d in _answer_days(sid):
        w.set_clock(sid, d + EVENING)
        today = riff_pages.plan_days(w, sid)
        on = next((x for x in today["days"] if x["on"] == today["today"]), None) or {}
        # today's placed sessions first, then the rest of the week's plan when today's can't take an answer
        topics = list(dict.fromkeys([s["card"] for s in on.get("sessions", [])] + _week_topics(w, sid)))
        done_today = 0
        for topic in topics:
            if out["answers"] >= MAX_ANSWERS:
                break
            if done_today >= PER_DAY:
                break
            if topic in skip or answered.get(topic, 0) >= PER_TOPIC:
                continue
            try:
                q = cl.next_question(sid, topic)
            except HTTPException:
                continue
            if not q.get("attempt_id"):
                continue
            pair = _responses(q["question"]["question_id"]) if q.get("question") else None
            if pair is None:  # one code can't grade: "Just show me" closes it, and it is never evidence
                cl.answer(sid, q["attempt_id"], cl.AttemptAnswer(shown=True, session=f"evening-{sid}-{d}"))
                continue
            k = answered.get(topic, 0)
            right = out["answers"] % 3 != 2  # two right, then one missed
            res = cl.answer(sid, q["attempt_id"], cl.AttemptAnswer(
                response=pair[0] if right else pair[1], seconds=45 + _h(sid, d, topic, "s") % 90,
                session=f"evening-{sid}-{d}"))
            if res.get("recorded"):
                answered[topic] = k + 1
                out["answers"] += 1
                out["right"] += bool(res.get("correct"))
                out["days"].add(d)
                done_today += 1
    out["days"] = sorted(out["days"])
    return out


# ---------------------------------------------------------------------------------------------- Arena

def arena_rounds(w, sid: str) -> list[dict]:
    """Rounds on the student's own track, graded by code: one that went well, one that did not."""
    from prototype.api import arena, kg_read

    track = arena.GOALS.get(w.profile(sid).goal_id)
    rounds = []
    if track == "backend":
        qs = arena.practice_set(sid, "trees")["questions"]
        tries = []
        for q in qs:
            pair = _responses(kg_read.question_id(q["item_id"]))
            if pair:
                tries.append(arena.Pick(item_id=q["item_id"], response=pair[0]))
        if tries:
            rounds.append(arena.practice_finish(sid, "trees", arena.Finish(tries=tries)))
        paper = arena.paper_set(sid, "osmid")
        answers = []
        for i, q in enumerate(paper["questions"]):
            pair = _responses(kg_read.question_id(q["item_id"]))
            if pair:
                answers.append(arena.Pick(item_id=q["item_id"], response=pair[0] if i == 0 else pair[1]))
        if answers:
            rounds.append(arena.paper_submit(sid, "osmid", arena.Paper(answers=answers, seconds=1260)))
    elif track == "quant":
        for k, (rights, wrongs) in enumerate(((34, 4), (22, 7))):  # a first run sets the ghost; the second falls short
            run = arena.sprint_start(sid)
            seed = _sprint_seed(sid, run["run_id"])
            items = arena.sprint_items(seed)
            for i in range(rights + wrongs):
                right = i % ((rights + wrongs) // wrongs) != 0 if wrongs else True
                pick = items[i]["right"] if right else (items[i]["right"] + 1) % len(items[i]["options"])
                arena.sprint_answer(sid, run["run_id"], arena.SprintAnswer(i=i, choice=pick))
            rounds.append(arena.sprint_finish(sid, run["run_id"]))
    elif track == "founder":
        strong = ("Deadline Buddy is an app that lets first-year students stop losing marks to missed deadlines. The "
                  "problem is real: 40 of the 60 students we asked lose marks every term. We built the first version "
                  "for our own hostel. First we sell to clubs at 99 rupees per month, then to whole campuses: two lakh "
                  "students across the colleges near us, a number we counted from hostel lists. We are raising 10 lakh "
                  "rupees, which buys six months of runway to build the campus version. In short, we help students "
                  "keep their own timetable.")
        thin = "We are building an app for students. It will be great and everyone will use it."
        for text in (strong, thin):
            rounds.append(arena.talk_score(sid, "pitch", arena.Talk(turns=[arena.Turn(who="you", text=text)])))
    return rounds


def _date_arena_runs(sid: str) -> None:
    """The rows the rounds wrote, dated the evenings they were played (in order played) rather than the reset's."""
    from prototype.api import db

    with db.cursor() as cur:
        cur.execute("SELECT id, finished_at FROM p1_arena_runs WHERE student_id=%s ORDER BY created_at, finished_at",
                    (sid,))
        rows = cur.fetchall()
        for i, r in enumerate(rows):
            started = _evening_at(ARENA_DAYS[min(i, len(ARENA_DAYS) - 1)], 30 * max(0, i - len(ARENA_DAYS) + 1))
            cur.execute("UPDATE p1_arena_runs SET created_at=%s, finished_at=%s WHERE id=%s",
                        (started, started + timedelta(minutes=21) if r["finished_at"] else None, r["id"]))


def _sprint_seed(sid: str, run_id: str) -> int:
    from prototype.api import db

    with db.cursor() as cur:
        cur.execute("SELECT detail FROM p1_arena_runs WHERE student_id=%s AND id=%s", (sid, run_id))
        return cur.fetchone()["detail"]["seed"]


# ---------------------------------------------------------------------------------------------- one student

def replay(sid: str) -> dict:
    """The two weeks for one demo student. Ends on the demo date's evening (clock day 14)."""
    from prototype.api.engine import world

    import time

    w = world()
    t0 = time.monotonic()
    _start_two_weeks_back(w, sid)
    w.set_clock(sid, 2 + EVENING)
    kept = notebook_items(w, sid)
    t1 = time.monotonic()
    did = checks(w, sid)
    t2 = time.monotonic()
    w.set_clock(sid, DAYS - 1 + EVENING)
    try:
        rounds = arena_rounds(w, sid)
    except Exception:  # noqa: BLE001  (a room that can't serve leaves the rest of the history in place)
        log.warning("demo history: arena rounds for %s failed", sid, exc_info=True)
        rounds = []
    _date_arena_runs(sid)
    w.set_clock(sid, float(DAYS))
    t3 = time.monotonic()
    return {"notebook": kept, "answers": did["answers"], "right": did["right"], "days": did["days"],
            "arena": len(rounds), "seconds": {"notebook": round(t1 - t0, 1), "checks": round(t2 - t1, 1),
                                              "arena": round(t3 - t2, 1)}}


def replay_demo_students() -> dict:
    from prototype.api.config import DEMO_STUDENTS
    from prototype.api.engine import world

    known = set(world().student_ids)
    return {sid: replay(sid) for sid in DEMO_STUDENTS if sid in known}
