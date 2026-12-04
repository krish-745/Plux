"""Contract tests for T227 (G-5 / KNW-25 weekly habit rollup).

Pure tests run with no database; DB tests use the `client` fixture from conftest.py
(automatically skipping when Postgres on 5433 is down) and clean up S026 before and after.
"""

from __future__ import annotations

import pytest

from prototype.api import context, db
from prototype.api.tests.fixtures import habits_seed as seed

SID = seed.SID

BANNED_STATE_WORDS = (
    "tired",
    "stressed",
    "sad",
    "anxious",
    "lazy",
    "mood",
    "feel",
    "exhausted",
    "distracted",
)

ALLOWED_PATTERN_KINDS = {"said_vs_done", "skip_weekday", "study_time"}

MASTERY_TABLES = (
    "p2_topic_state",
    "p2_unit_state",
    "p2_answer_log",
    "engine.evidence_log",  # the legacy engine's tables live in the Postgres schema `engine` (engine.py:265)
    "engine.student_skill_state",
)


def _nonzero_skip_weekdays(d: dict) -> dict[str, int]:
    return {k: v for k, v in (d or {}).items() if v}


def _assert_no_banned_words(pat: dict) -> None:
    combined = f"{pat.get('line', '')} {pat.get('offer', '')}".lower()
    for word in BANNED_STATE_WORDS:
        assert word not in combined, f"Banned state/feeling word {word!r} appeared in pattern: {pat}"


def _table_counts(tables: tuple[str, ...]) -> dict[str, int]:
    counts: dict[str, int] = {}
    with db.cursor() as cur:
        for table in tables:
            cur.execute("SELECT to_regclass(%s) AS reg", (table,))
            if cur.fetchone()["reg"] is None:
                continue
            cur.execute(f"SELECT count(*) AS n FROM {table}")
            counts[table] = int(cur.fetchone()["n"])
    return counts


# ---------------------------------------------------------------------------
# 1. Pure rollup on the seed + 29-day window edge
# ---------------------------------------------------------------------------

def test_pure_rollup_on_seed_and_window_edge():
    from prototype.api import habits

    assert habits.ALLOWED_KINDS == {"answer_given", "hint_given", "session_started", "session_ended"}

    res = habits.rollup(seed.EVENTS, seed.SESSIONS, seed.NOW_DAYS, weeks=4)
    assert "weeks" in res
    weeks = res["weeks"]
    assert len(weeks) == 4
    assert [w["week"] for w in weeks] == [-3, -2, -1, 0]

    for got, exp in zip(weeks, seed.EXPECTED_WEEKS, strict=True):
        assert got["week"] == exp["week"]
        assert got["sessions"] == exp["sessions"]
        assert got["minutes_done"] == exp["minutes_done"]
        assert got["minutes_planned"] == exp["minutes_planned"]
        assert got["median_session_min"] == exp["median_session_min"]
        assert got["hour_buckets"] == exp["hour_buckets"]
        assert got["active_days"] == exp["active_days"]
        assert got["skipped"] == exp["skipped"]
        assert _nonzero_skip_weekdays(got["skip_weekdays"]) == exp["skip_weekdays"]

    # Window edge: removing the 29-day-old session/events must give the exact same rollup
    recent_sessions = [s for s in seed.SESSIONS if s["id"] != "hab-old-1"]
    recent_events = [e for e in seed.EVENTS if e["session_id"] != "hab-old-1"]
    assert habits.rollup(recent_events, recent_sessions, seed.NOW_DAYS, weeks=4) == res


# ---------------------------------------------------------------------------
# 2. Opt-in gate via client + habits.for_student(sid, conn)
# ---------------------------------------------------------------------------

def test_opt_in_gate_endpoints_and_for_student(client):
    from prototype.api import habits

    seed.clean(SID)
    try:
        seed.insert(SID)

        # Before opt-in: GET returns default off payload, for_student returns None
        r0 = client.get(f"/api/students/{SID}/habits")
        assert r0.status_code == 200
        assert r0.json() == {"opted_in": False, "weeks": [], "line": None}

        with db.connect() as conn:
            assert habits.for_student(SID, conn) is None

        # Opt in: GET returns opted_in=True with 4 weeks; for_student returns dict
        r_on = client.post(f"/api/students/{SID}/habits/opt-in", json={"on": True})
        assert r_on.status_code == 200

        r1 = client.get(f"/api/students/{SID}/habits")
        assert r1.status_code == 200
        body = r1.json()
        assert body["opted_in"] is True
        assert isinstance(body["weeks"], list) and len(body["weeks"]) == 4
        assert [w["week"] for w in body["weeks"]] == [-3, -2, -1, 0]
        assert body["line"] is None or isinstance(body["line"], str)

        with db.connect() as conn:
            fs = habits.for_student(SID, conn)
            assert fs is not None
            assert "weeks" in fs and len(fs["weeks"]) == 4
            assert "pattern" in fs

        # Opt back out: hides again
        r_off = client.post(f"/api/students/{SID}/habits/opt-in", json={"on": False})
        assert r_off.status_code == 200

        r2 = client.get(f"/api/students/{SID}/habits")
        assert r2.status_code == 200
        assert r2.json() == {"opted_in": False, "weeks": [], "line": None}

        with db.connect() as conn:
            assert habits.for_student(SID, conn) is None
    finally:
        seed.clean(SID)


# ---------------------------------------------------------------------------
# 3. Nothing reaches mastery tables
# ---------------------------------------------------------------------------

def test_habits_never_writes_to_mastery_tables(client):
    from prototype.api import habits

    seed.clean(SID)
    try:
        before = _table_counts(MASTERY_TABLES)
        assert before, "Expected at least one mastery table to exist in test DB"

        seed.insert(SID)
        assert client.post(f"/api/students/{SID}/habits/opt-in", json={"on": True}).status_code == 200
        with db.connect() as conn:
            assert habits.for_student(SID, conn) is not None
        r = client.get(f"/api/students/{SID}/habits")
        assert r.status_code == 200
        assert r.json()["opted_in"] is True and len(r.json()["weeks"]) == 4

        after = _table_counts(MASTERY_TABLES)
        assert after == before
    finally:
        seed.clean(SID)


# ---------------------------------------------------------------------------
# 4. Disallowed event kinds ("distress", "mood", "unknown_x") change no number
# ---------------------------------------------------------------------------

def test_disallowed_event_kinds_are_ignored():
    from prototype.api import habits

    assert {"distress", "mood", "unknown_x"}.isdisjoint(habits.ALLOWED_KINDS)

    baseline = habits.rollup(seed.EVENTS, seed.SESSIONS, seed.NOW_DAYS, weeks=4)
    with_planted = habits.rollup(
        seed.EVENTS + seed.PLANTED_DISALLOWED_EVENTS,
        seed.SESSIONS,
        seed.NOW_DAYS,
        weeks=4,
    )
    assert with_planted == baseline


# ---------------------------------------------------------------------------
# 5. KNW-25 pattern rules: >=3 threshold, allowed kinds, no state/feeling words
# ---------------------------------------------------------------------------

def test_knw25_pattern_said_vs_done_threshold_and_banned_words():
    from prototype.api import habits

    # 3+ weeks of plans 8 h/week, does 12 h/week -> said_vs_done with non-empty line & offer
    evs3, sess3, now3 = seed.build_said_vs_done_seed(num_weeks=3)
    roll3 = habits.rollup(evs3, sess3, now3, weeks=4)
    pat3 = habits.pattern(roll3)
    assert pat3 is not None
    assert pat3["kind"] == "said_vs_done"
    assert pat3["kind"] in ALLOWED_PATTERN_KINDS
    assert {"kind", "facts", "line", "offer"}.issubset(pat3.keys())
    assert isinstance(pat3["line"], str) and pat3["line"].strip()
    assert isinstance(pat3["offer"], str) and pat3["offer"].strip()
    _assert_no_banned_words(pat3)

    # Only 2 instances -> must return None
    evs2, sess2, now2 = seed.build_said_vs_done_seed(num_weeks=2)
    roll2 = habits.rollup(evs2, sess2, now2, weeks=4)
    assert habits.pattern(roll2) is None

    # Additional allowed kinds (skip_weekday, study_time): 2 instances -> None, 3 instances -> clean & no banned words
    sk_evs2, sk_sess2, sk_now2 = seed.build_skip_weekday_seed(num_weeks=2)
    assert habits.pattern(habits.rollup(sk_evs2, sk_sess2, sk_now2, weeks=4)) is None
    sk_evs3, sk_sess3, sk_now3 = seed.build_skip_weekday_seed(num_weeks=3)
    sk_pat3 = habits.pattern(habits.rollup(sk_evs3, sk_sess3, sk_now3, weeks=4))
    assert sk_pat3 is not None and sk_pat3["kind"] == "skip_weekday"
    _assert_no_banned_words(sk_pat3)

    st_evs2, st_sess2, st_now2 = seed.build_study_time_seed(num_weeks=2)
    assert habits.pattern(habits.rollup(st_evs2, st_sess2, st_now2, weeks=4)) is None
    st_evs3, st_sess3, st_now3 = seed.build_study_time_seed(num_weeks=3)
    st_pat3 = habits.pattern(habits.rollup(st_evs3, st_sess3, st_now3, weeks=4))
    assert st_pat3 is not None and st_pat3["kind"] == "study_time"
    _assert_no_banned_words(st_pat3)


# ---------------------------------------------------------------------------
# 6. Plux context: Inputs.habits + CAPS["habits"] + header gating
# ---------------------------------------------------------------------------

def _all_rendered_text(msgs: list[dict]) -> str:
    parts: list[str] = []
    for m in msgs:
        c = m.get("content")
        if isinstance(c, str):
            parts.append(c)
        elif isinstance(c, list):
            for b in c:
                if isinstance(b, dict) and "text" in b:
                    parts.append(str(b["text"]))
    return "\n\n".join(parts)


def test_plux_context_habits_block_header_and_cap():
    assert "habits" in context.CAPS and context.CAPS["habits"] > 0

    header = "Habits (context, not proof)"
    long_habits = "Week 0: 4 sessions, 180 min done vs 120 min planned, mostly evening. " * 120

    inp = context.Inputs(habits=long_habits, message="what should I do next?")
    msgs, about = context.build(inp, target=8000)

    # Header must appear in rendered output
    all_text = _all_rendered_text(msgs)
    assert header in all_text

    # The habits block itself must stay within CAPS["habits"]
    sys_blocks = msgs[0]["content"] if msgs and isinstance(msgs[0].get("content"), list) else []
    habit_blocks = [b for b in sys_blocks if isinstance(b, dict) and header in b.get("text", "")]
    if habit_blocks:
        for b in habit_blocks:
            assert context.est(b["text"]) <= context.CAPS["habits"]
            sec_key = b.get("section")
            if sec_key and sec_key in about.get("sections", {}):
                assert about["sections"][sec_key] <= context.CAPS["habits"]
    else:
        # Fallback if habits was placed outside system blocks
        assert "habits" in about.get("sections", {})
        assert about["sections"]["habits"] <= context.CAPS["habits"]

    # When habits is None, the header must be absent
    inp_none = context.Inputs(habits=None, message="what should I do next?")
    msgs_none, _ = context.build(inp_none, target=8000)
    assert header not in _all_rendered_text(msgs_none)
