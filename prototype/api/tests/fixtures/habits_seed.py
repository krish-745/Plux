"""Seeded 4-week behaviour log for T227 (weekly habit rollup) tests.

Plain Python data (no DB dependency for pure tests) plus small helpers to insert/clean S026 rows
in Postgres (`p1_events`, `p1_sessions`, `p1_clock`, `p1_instructions`).

Calendar alignment (all timestamps use local tz so `.hour` and `.astimezone().hour` agree):
  EPOCH    = 2026-10-31 00:00 (t_days = 0.0)
  NOW_DAYS = 30.0 -> 2026-11-30 00:00 (Mon)

Week windows for `weeks=4` and `now_days=30.0` (half-open `[now - 7*(-w+1), now - 7*(-w))`):
  out-of-window : t_days = 1.0  (Sun 2026-11-01 00:00, 29 days old -> MUST be ignored)
  week -3       : [ 2.0,  9.0)  (Mon 2026-11-02 .. Sun 2026-11-08)
  week -2       : [ 9.0, 16.0)  (Mon 2026-11-09 .. Sun 2026-11-15)
  week -1       : [16.0, 23.0)  (Mon 2026-11-16 .. Sun 2026-11-22)
  week  0       : [23.0, 30.0)  (Mon 2026-11-23 .. Sun 2026-11-29)

Hand-computed expected rollup for `MAIN_SEED` (SESSIONS, EVENTS, NOW_DAYS):
  - Old row (hab-old-1, Sun Nov 1 00:00, t_days=1.0, planned=60, done=60): IGNORED (29 days old).
  - Week -3:
      hab-w3-1: Mon Nov 2 09:00-09:30 (morning),   planned=30, done=30
      hab-w3-2: Wed Nov 4 14:00-14:45 (afternoon), planned=45, done=45
      hab-w3-3: Fri Nov 6 19:00-20:00 (evening),   planned=60, done=60 (+1 hint_given)
      -> sessions=3, minutes_done=135, minutes_planned=135, median_session_min=45,
         hour_buckets={morning:1, afternoon:1, evening:1, night:0},
         active_days=3, skipped=0, skip_weekdays={}
  - Week -2:
      (no sessions, no events)
      -> sessions=0, minutes_done=0, minutes_planned=0, median_session_min=None,
         hour_buckets={morning:0, afternoon:0, evening:0, night:0},
         active_days=0, skipped=0, skip_weekdays={}
  - Week -1:
      hab-w1-1:    Mon Nov 16 01:00-02:00 (night),   planned=60, done=60
      hab-w1-2:    Thu Nov 19 08:00-09:00 (morning), planned=40, done=60
      hab-w1-skip: Tue Nov 17 10:00 (no session_started event), planned=60, ended_at=None -> SKIP (Tue)
      -> sessions=2, minutes_done=120, minutes_planned=160, median_session_min=60,
         hour_buckets={morning:1, afternoon:0, evening:0, night:1},
         active_days=2, skipped=1, skip_weekdays={"Tue": 1}
  - Week 0:
      hab-w0-1:    Mon Nov 23 20:00-20:50 (evening),   planned=40, done=50
      hab-w0-skip: Wed Nov 25 15:00-15:10 (afternoon), planned=60, done=10 (<25% of 60=15) -> SKIP (Wed)
      hab-w0-2:    Thu Nov 26 20:00-20:50 (evening),   planned=40, done=50
      -> sessions=3, minutes_done=110, minutes_planned=140, median_session_min=50 (median of [10, 50, 50]),
         hour_buckets={morning:0, afternoon:1, evening:2, night:0},
         active_days=3, skipped=1, skip_weekdays={"Wed": 1}
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

SID = "S026"
LOCAL_TZ = datetime.now().astimezone().tzinfo
EPOCH = datetime(2026, 10, 31, 0, 0, tzinfo=LOCAL_TZ)
NOW_DAYS = 30.0  # Mon 2026-11-30 00:00 local time


def ts(nov_day: int, hour: int, minute: int = 0) -> datetime:
    """Local-tz datetime for November 2026; exact match with `t_days_of`."""
    return datetime(2026, 11, nov_day, hour, minute, tzinfo=LOCAL_TZ)


def t_days_of(dt: datetime) -> float:
    return (dt - EPOCH).total_seconds() / 86400.0


def _completed_session(
    sid_key: str,
    nov_day: int,
    hour: int,
    planned_min: int,
    done_min: int,
    *,
    with_hint: bool = False,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Build one session dict + matching allowed-kind events whose timestamps and answer seconds all agree."""
    start = ts(nov_day, hour, 0)
    mid = start + timedelta(minutes=done_min / 2)
    end = start + timedelta(minutes=done_min)
    sess = {
        "id": sid_key,
        "planned_minutes": float(planned_min),
        "started_at": start,
        "ended_at": end,
    }
    evs: list[dict[str, Any]] = [
        {
            "session_id": sid_key,
            "t_days": t_days_of(start),
            "kind": "session_started",
            "data": {"planned_minutes": planned_min},
            "created_at": start,
        },
        {
            "session_id": sid_key,
            "t_days": t_days_of(mid),
            "kind": "answer_given",
            "data": {"item": f"item-{sid_key}", "seconds": done_min * 60, "correct": True},
            "created_at": mid,
        },
    ]
    if with_hint:
        evs.append(
            {
                "session_id": sid_key,
                "t_days": t_days_of(mid),
                "kind": "hint_given",
                "data": {"rung": 1},
                "created_at": mid,
            }
        )
    evs.append(
        {
            "session_id": sid_key,
            "t_days": t_days_of(end),
            "kind": "session_ended",
            "data": {"planned_minutes": planned_min},
            "created_at": end,
        }
    )
    return sess, evs


def _unstarted_skip_session(sid_key: str, nov_day: int, hour: int, planned_min: int) -> dict[str, Any]:
    """A planned session with no `session_started` event (first skip definition)."""
    return {
        "id": sid_key,
        "planned_minutes": float(planned_min),
        "started_at": ts(nov_day, hour, 0),
        "ended_at": None,
    }


def _build_main_seed() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    sessions: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []

    def add(pair: tuple[dict[str, Any], list[dict[str, Any]]]) -> None:
        s, evs = pair
        sessions.append(s)
        events.extend(evs)

    # Window edge: 29 days old (Sun 2026-11-01 00:00, t_days = 1.0 < 2.0) -> must NOT appear
    add(_completed_session("hab-old-1", 1, 0, planned_min=60, done_min=60))

    # Week -3: [2.0, 9.0) — Mon Nov 2, Wed Nov 4, Fri Nov 6
    add(_completed_session("hab-w3-1", 2, 9, planned_min=30, done_min=30))
    add(_completed_session("hab-w3-2", 4, 14, planned_min=45, done_min=45))
    add(_completed_session("hab-w3-3", 6, 19, planned_min=60, done_min=60, with_hint=True))

    # Week -2: [9.0, 16.0) — empty week

    # Week -1: [16.0, 23.0) — Mon Nov 16 (night), Thu Nov 19 (morning), Tue Nov 17 (unstarted skip)
    add(_completed_session("hab-w1-1", 16, 1, planned_min=60, done_min=60))
    add(_completed_session("hab-w1-2", 19, 8, planned_min=40, done_min=60))
    sessions.append(_unstarted_skip_session("hab-w1-skip", 17, 10, planned_min=60))

    # Week 0: [23.0, 30.0) — Mon Nov 23 (evening), Wed Nov 25 (<25% skip), Thu Nov 26 (evening)
    add(_completed_session("hab-w0-1", 23, 20, planned_min=40, done_min=50))
    add(_completed_session("hab-w0-skip", 25, 15, planned_min=60, done_min=10))
    add(_completed_session("hab-w0-2", 26, 20, planned_min=40, done_min=50))

    return sessions, events


SESSIONS, EVENTS = _build_main_seed()

# Hand-computed expected values for rollup(EVENTS, SESSIONS, NOW_DAYS, weeks=4)
EXPECTED_WEEKS: list[dict[str, Any]] = [
    {
        "week": -3,
        "sessions": 3,
        "minutes_done": 135,
        "minutes_planned": 135,
        "median_session_min": 45,
        "hour_buckets": {"morning": 1, "afternoon": 1, "evening": 1, "night": 0},
        "active_days": 3,
        "skipped": 0,
        "skip_weekdays": {},
    },
    {
        "week": -2,
        "sessions": 0,
        "minutes_done": 0,
        "minutes_planned": 0,
        "median_session_min": None,
        "hour_buckets": {"morning": 0, "afternoon": 0, "evening": 0, "night": 0},
        "active_days": 0,
        "skipped": 0,
        "skip_weekdays": {},
    },
    {
        "week": -1,
        "sessions": 2,
        "minutes_done": 120,
        "minutes_planned": 160,
        "median_session_min": 60,
        "hour_buckets": {"morning": 1, "afternoon": 0, "evening": 0, "night": 1},
        "active_days": 2,
        "skipped": 1,
        "skip_weekdays": {"Tue": 1},
    },
    {
        "week": 0,
        "sessions": 3,
        "minutes_done": 110,
        "minutes_planned": 140,
        "median_session_min": 50,
        "hour_buckets": {"morning": 0, "afternoon": 1, "evening": 2, "night": 0},
        "active_days": 3,
        "skipped": 1,
        "skip_weekdays": {"Wed": 1},
    },
]

# Planted disallowed kinds that must be completely ignored by rollup()
PLANTED_DISALLOWED_EVENTS: list[dict[str, Any]] = [
    {
        "session_id": "hab-w0-1",
        "t_days": t_days_of(ts(23, 10)),
        "kind": "distress",
        "data": {"text": "overwhelmed", "seconds": 9999},
        "created_at": ts(23, 10),
    },
    {
        "session_id": "hab-fake-mood",
        "t_days": t_days_of(ts(24, 3)),
        "kind": "mood",
        "data": {"mood": "tired", "seconds": 3600},
        "created_at": ts(24, 3),
    },
    {
        "session_id": "hab-fake-unk",
        "t_days": t_days_of(ts(17, 15)),
        "kind": "unknown_x",
        "data": {"minutes": 120, "seconds": 7200},
        "created_at": ts(17, 15),
    },
    {
        "session_id": None,
        "t_days": t_days_of(ts(12, 23)),  # inside empty week -2
        "kind": "distress",
        "data": {"seconds": 1800},
        "created_at": ts(12, 23),
    },
]


def build_said_vs_done_seed(num_weeks: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]], float]:
    """`num_weeks` weeks (from newest backwards) where student plans 8 h (480 min) and does 12 h (720 min).

    Sessions are split evenly across all 4 hour buckets (1 morning, 1 afternoon, 1 evening, 1 night)
    with 0 skips so `said_vs_done` is the only eligible KNW-25 pattern.
    """
    week_mondays = [23, 16, 9, 2][:num_weeks]  # w=0, -1, -2, -3
    sessions: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    # 4 sessions per week: each 120 min planned (total 480 = 8 h), 180 min done (total 720 = 12 h)
    slots = [(0, 8), (1, 13), (3, 18), (5, 1)]  # Mon morning, Tue afternoon, Thu evening, Sat night
    for wi, mon in enumerate(week_mondays):
        for si, (day_off, hour) in enumerate(slots):
            s, evs = _completed_session(
                f"svd-{num_weeks}-w{wi}-s{si}",
                mon + day_off,
                hour,
                planned_min=120,
                done_min=180,
            )
            sessions.append(s)
            events.extend(evs)
    return events, sessions, NOW_DAYS


def build_skip_weekday_seed(num_weeks: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]], float]:
    """`num_weeks` weeks each with 1 skipped Monday, balanced total planned==done minutes and balanced hours."""
    week_mondays = [23, 16, 9, 2][:num_weeks]
    sessions: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    for wi, mon in enumerate(week_mondays):
        # Mon: unstarted skip (planned 60, done 0)
        sessions.append(_unstarted_skip_session(f"skw-{num_weeks}-w{wi}-mon", mon, 10, planned_min=60))
        # Wed morning + Fri afternoon: total planned 180 == done 180, no dominant hour bucket
        for tag, day_off, hour in (("wed", 2, 9), ("fri", 4, 14)):
            s, evs = _completed_session(f"skw-{num_weeks}-w{wi}-{tag}", mon + day_off, hour, planned_min=60, done_min=90)
            sessions.append(s)
            events.extend(evs)
    return events, sessions, NOW_DAYS


def build_study_time_seed(num_weeks: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]], float]:
    """`num_weeks` weeks with most sessions in the evening bucket, planned==done, 0 skips."""
    week_mondays = [23, 16, 9, 2][:num_weeks]
    sessions: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    for wi, mon in enumerate(week_mondays):
        for tag, day_off, hour in (("mon", 0, 19), ("wed", 2, 20), ("fri", 4, 9)):
            s, evs = _completed_session(f"stm-{num_weeks}-w{wi}-{tag}", mon + day_off, hour, planned_min=45, done_min=45)
            sessions.append(s)
            events.extend(evs)
    return events, sessions, NOW_DAYS


def clean(sid: str = SID, conn: Any = None) -> None:
    """Remove S026's habit test rows (`p1_events`, `p1_sessions`, `p1_clock`, `p1_instructions`)."""
    from prototype.api import db

    def _run(cur: Any) -> None:
        cur.execute("DELETE FROM p1_events WHERE student_id=%s", (sid,))
        cur.execute("DELETE FROM p1_sessions WHERE student_id=%s", (sid,))
        cur.execute("DELETE FROM p1_clock WHERE student_id=%s", (sid,))
        cur.execute("DELETE FROM p1_instructions WHERE student_id=%s", (sid,))

    if conn is not None:
        with conn.cursor() as cur:
            _run(cur)
    else:
        with db.cursor() as cur:
            _run(cur)


def insert(
    sid: str = SID,
    *,
    events: list[dict[str, Any]] = EVENTS,
    sessions: list[dict[str, Any]] = SESSIONS,
    now_days: float = NOW_DAYS,
    conn: Any = None,
) -> None:
    """Insert seeded sessions, events, and sim clock (`p1_clock`) for `sid` into Postgres."""
    from psycopg.types.json import Jsonb

    from prototype.api import db

    def _run(cur: Any) -> None:
        cur.execute(
            "INSERT INTO p1_clock (student_id, now_days) VALUES (%s, %s) "
            "ON CONFLICT (student_id) DO UPDATE SET now_days = EXCLUDED.now_days",
            (sid, float(now_days)),
        )
        for s in sessions:
            cur.execute(
                "INSERT INTO p1_sessions (id, student_id, planned_minutes, started_at, ended_at) "
                "VALUES (%s, %s, %s, %s, %s)",
                (s["id"], sid, s["planned_minutes"], s["started_at"], s["ended_at"]),
            )
        for e in events:
            cur.execute(
                "INSERT INTO p1_events (student_id, session_id, t_days, kind, data, created_at) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (sid, e["session_id"], float(e["t_days"]), e["kind"], Jsonb(e["data"] or {}), e["created_at"]),
            )

    if conn is not None:
        with conn.cursor() as cur:
            _run(cur)
    else:
        with db.cursor() as cur:
            _run(cur)
