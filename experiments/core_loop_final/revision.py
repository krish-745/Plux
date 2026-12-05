"""Exam revision planner: from an exam timetable, a day-by-day plan of which topics to study before each exam.

Pure code, no model call. Inputs are the timetable (course, start and end time), each course's topics (the
knowledge graph's course -> skill link, `course_topics`), the learner's skill states, minutes free per day and a
target grade. For each exam every topic falls in one group:

  learn   not proven yet: needs study, not just revision
  revise  proven, but FSRS says recall at the exam's start will be below the target
  safe    proven and predicted to stay above the target

Revision is placed first, backwards from each exam (the latest free slot before it), so faded topics the learner
already proved are never crowded out by new learning. Learning then shares out the days by need: each exam's
remaining minutes over the days left before it, and the day before an exam goes to that exam first.
After that, every planned topic is checked with FSRS: the planned sessions are replayed as reviews and recall is
predicted at the exam's start. A topic still below the target gets
a follow-up on the latest free day before the exam (latest keeps it freshest), up to MAX_FOLLOW_UPS.

The target grade sets the recall aimed for (GRADE_TARGETS). It is a planning setting, not a grade prediction:
grades also depend on the paper, the marking and the class.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from datetime import date, datetime, time, timedelta

from pydantic import BaseModel, Field, model_validator

from .core import SkillState
from .fsrs7 import DEFAULT_WEIGHTS
from .reviews import GOOD, Card

GRADE_TARGETS = {"A": 0.90, "B": 0.80, "C": 0.70}  # predicted recall aimed for at each exam's start
LEARN_MINUTES = 30
REVISE_MINUTES = 15
MAX_FOLLOW_UPS = 3
SESSION_AT = time(18)  # planned sessions are assumed in the evening of their day when predicting recall
ASSUMPTIONS = (
    "each planned session ends with a correct recall (a GOOD review)",
    f"a learn session is {LEARN_MINUTES} min, a revision or follow-up {REVISE_MINUTES} min",
    "the target grade sets the recall aimed for on exam day; it does not predict the grade",
)


class Exam(BaseModel):
    id: str = Field(min_length=1)
    course_id: str = Field(min_length=1)
    starts_at: datetime
    ends_at: datetime

    @model_validator(mode="after")
    def times_make_sense(self):
        if self.starts_at.tzinfo is None or self.ends_at.tzinfo is None:
            raise ValueError("exam times need a timezone")
        if self.ends_at <= self.starts_at:
            raise ValueError(f"exam {self.id} ends before it starts")
        return self


def course_topics(kg, course_ids: Iterable[str]) -> dict[str, tuple[str, ...]]:
    """Each course's topics from the knowledge graph (planner.store.KG.course_skills, read from Postgres)."""
    return {c: kg.course_skills(c) for c in sorted(set(course_ids))}


def _recall(history: Sequence, at: datetime, weights) -> float | None:
    return Card(history).recall(at, weights)


def _with_sessions(history: Sequence, days: Iterable[date], tz) -> list:
    """The card history plus one GOOD review on each planned day (a session's first answer)."""
    out = list(history)
    last = datetime.fromisoformat(out[-1][0]).date() if out else None
    for d in sorted(set(days)):
        if last is not None and d <= last:
            continue
        out.append((datetime.combine(d, SESSION_AT, tz).isoformat(), GOOD))
        last = d
    return out


def plan(exams: Sequence[Exam], topics: Mapping[str, Sequence[str]], states: Mapping[str, SkillState],
         availability: Mapping[date, int], now: datetime, *, target_grade: str = "A",
         weights: Sequence[float] = DEFAULT_WEIGHTS,
         prerequisites: Mapping[str, Sequence[str]] | None = None) -> dict:
    if target_grade not in GRADE_TARGETS:
        raise ValueError(f"target grade must be one of {', '.join(GRADE_TARGETS)}, not {target_grade!r}")
    ids = [e.id for e in exams]
    if len(ids) != len(set(ids)):
        raise ValueError("exam ids must be unique")
    missing = sorted({e.course_id for e in exams} - set(topics))
    if missing:
        raise ValueError(f"no topics given for course(s): {', '.join(missing)}")
    target = GRADE_TARGETS[target_grade]
    if now.tzinfo is None:
        raise ValueError("now needs a timezone")
    # Day maths happen in now's timezone (the learner's), so an exam's day and today's day agree.
    exams = [e.model_copy(update={"starts_at": e.starts_at.astimezone(now.tzinfo),
                                  "ends_at": e.ends_at.astimezone(now.tzinfo)}) for e in exams]
    past = sorted(e.id for e in exams if e.starts_at <= now)
    upcoming = sorted((e for e in exams if e.starts_at > now), key=lambda e: (e.starts_at, e.id))

    # 1. Sort each exam's topics into learn / revise / safe.
    groups: dict[str, dict[str, list[str]]] = {}
    queues: dict[str, list[dict]] = {}
    revisions: dict[str, list[dict]] = {}
    for e in upcoming:
        learn, revise, safe = [], [], []
        for sk in sorted(set(topics[e.course_id])):
            st = states.get(sk)
            if st is None or st.status != "proven":
                learn.append((st.score().score() if st else 0.0, sk))
                continue
            r = _recall(st.card, e.starts_at, weights)
            (revise if r is None or r < target else safe).append((r or 0.0, sk))
        groups[e.id] = {"learn": sorted(sk for _, sk in learn), "revise": sorted(sk for _, sk in revise),
                        "safe": sorted(sk for _, sk in safe)}
        # Learning: weakest first, but never before its prerequisites. A stuck topic is flagged so the session
        # opens with a worked example or a prerequisite. Revision (faded proven topics, weakest recall first) is
        # placed separately, backwards from the exam, so it is never crowded out by learning.
        ordered = _prerequisites_first([sk for _, sk in sorted(learn)], prerequisites or {})
        queues[e.id] = [{"skill_id": sk, "kind": "learn", "minutes": LEARN_MINUTES,
                         **({"stuck": True} if getattr(states.get(sk), "stuck", False) else {})} for sk in ordered]
        revisions[e.id] = [{"skill_id": sk, "kind": "revise", "minutes": REVISE_MINUTES} for _, sk in sorted(revise)]

    # 2. Each day's free minutes, less the time spent sitting exams that day.
    last_day = max((e.starts_at.date() for e in upcoming), default=now.date())
    days = [now.date() + timedelta(days=i) for i in range((last_day - now.date()).days + 1)]
    exam_minutes = {d: 0 for d in days}
    for e in upcoming:
        if e.starts_at.date() in exam_minutes:
            exam_minutes[e.starts_at.date()] += int((e.ends_at - e.starts_at).total_seconds() // 60)
    free = {d: max(0, int(availability.get(d, 0)) - exam_minutes[d]) for d in days}
    planned: dict[date, list[dict]] = {d: [] for d in days}

    def place(d: date, e: Exam, task: dict) -> None:
        planned[d].append({"exam_id": e.id, "course_id": e.course_id, **task})
        free[d] -= task["minutes"]

    # 3. Revision first: a faded topic the learner already proved is the cheapest marks to save. Each exam, in date
    # order, takes the latest free slot before it (late keeps recall high on the day); none left -> unplaced.
    for e in upcoming:
        for task in revisions[e.id]:
            slot = next((d for d in reversed(days) if d < e.starts_at.date() and free[d] >= task["minutes"]), None)
            if slot is None:
                queues[e.id].append(task)
            else:
                place(slot, e, task)

    # 4. Learning: share each day out by need; the eve of an exam belongs to that exam first.
    for d in days:
        given = {e.id: 0 for e in upcoming}
        while True:
            open_exams = [e for e in upcoming if d < e.starts_at.date() and queues[e.id]
                          and queues[e.id][0]["minutes"] <= free[d]]
            if not open_exams:
                break

            e = min(open_exams, key=lambda e, d=d, given=given: _need(e, d, days, free, queues, given))
            task = queues[e.id].pop(0)
            place(d, e, task)
            given[e.id] += task["minutes"]

    # 5. Check each planned topic with FSRS at the exam's start; add follow-ups where it falls short.
    def session_days(sk: str, before: date) -> list[date]:
        return [d for d in days if d < before and any(s["skill_id"] == sk for s in planned[d])]

    exams_out = []
    for e in upcoming:
        tz = e.starts_at.tzinfo
        predicted, below = {}, []
        worked = [t for t in groups[e.id]["learn"] + groups[e.id]["revise"]
                  if session_days(t, e.starts_at.date())]
        for sk in sorted(worked, key=lambda s: (_predict(s, e, states, session_days, weights, tz), s)):
            for _ in range(MAX_FOLLOW_UPS):
                r = _predict(sk, e, states, session_days, weights, tz)
                if r >= target:
                    break
                after = max(session_days(sk, e.starts_at.date()))
                slot = next((d for d in reversed(days) if after < d < e.starts_at.date()
                             and free[d] >= REVISE_MINUTES), None)
                if slot is None:
                    break
                place(slot, e, {"skill_id": sk, "kind": "follow_up", "minutes": REVISE_MINUTES})
        for sk in groups[e.id]["learn"] + groups[e.id]["revise"] + groups[e.id]["safe"]:
            r = _predict(sk, e, states, session_days, weights, tz)
            predicted[sk] = round(r, 3)
            if r < target:
                below.append(sk)
        exams_out.append({
            "exam_id": e.id, "course_id": e.course_id, "starts_at": e.starts_at.isoformat(),
            "ends_at": e.ends_at.isoformat(), "topics": groups[e.id], "predicted_recall": predicted,
            "below_target": sorted(below), "unplaced": queues[e.id],
            "shortfall_minutes": sum(t["minutes"] for t in queues[e.id]),
        })

    return {
        "target_grade": target_grade, "target_recall": target, "assumptions": list(ASSUMPTIONS),
        "past_exams": past, "exams": exams_out, "today": planned.get(now.date(), []),
        "days": [{"date": d.isoformat(), "available_minutes": int(availability.get(d, 0)),
                  "exam_minutes": exam_minutes[d], "planned_minutes": sum(s["minutes"] for s in planned[d]),
                  "sessions": planned[d]} for d in days],
    }


def _prerequisites_first(order: list[str], prerequisites: Mapping[str, Sequence[str]]) -> list[str]:
    """Keep `order`, except a topic waits until its prerequisites in the same list are placed. A cycle is broken
    by taking the earliest waiting topic."""
    todo, done, out = list(order), set(), []
    inside = set(order)
    while todo:
        ready = next((sk for sk in todo if all(p in done or p not in inside for p in prerequisites.get(sk, ()))),
                     todo[0])
        todo.remove(ready)
        done.add(ready)
        out.append(ready)
    return out


def availability_from(row: Mapping | None, start: date, end: date) -> dict[date, int]:
    """Free minutes per day from the weekly-plan availability row (cl_week_availability): an even share of
    weekly_minutes, replaced by any day_overrides entry (ISO date -> minutes)."""
    if row is None:
        return {}
    daily = int(row["weekly_minutes"]) // 7
    overrides = {date.fromisoformat(str(k)[:10]): int(v) for k, v in (row.get("day_overrides") or {}).items()}
    return {start + timedelta(days=i): overrides.get(start + timedelta(days=i), daily)
            for i in range((end - start).days + 1)}


def _need(e: Exam, d: date, days, free, queues, given) -> tuple:
    """Sort key: the eve of an exam first, then the exam furthest behind its pace (minutes left per day left)."""
    eve = (e.starts_at.date() - d).days == 1
    left = sum(free[x] > 0 or x == d for x in days if d <= x < e.starts_at.date())
    remaining = sum(t["minutes"] for t in queues[e.id])
    return (not eve, -(remaining / max(1, left) - given[e.id]), e.starts_at, e.id)


def _predict(sk: str, e: Exam, states, session_days, weights, tz) -> float:
    st = states.get(sk)
    history = _with_sessions(st.card if st else [], session_days(sk, e.starts_at.date()), tz)
    r = _recall(history, e.starts_at, weights)
    return 0.0 if r is None else r
