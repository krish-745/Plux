"""Points, the streak, the proof heatmap and outside steps (product.md 8.2 PTS, 8.4 OUT), computed in code.

Nothing here is a stored counter: points and the streak are re-derived from the engine's answer record every time,
so a reset, the time machine or an edited score always agree with what the student sees.
- PTS-02/03/05: a passed check earns 10 x weight (core 3, support 2, stretch 1) x the streak multiplier; a hint
  halves it; each question pays once. A shown answer never reaches the engine, so it earns nothing.
- PTS-06: nothing for time, logins, ticks or claims (an outside-step tick earns no points).
- PTS-09/10/12: a day counts when at least one check passes; one missed day a week is a rest day and keeps the run.
  Multipliers 3 days x1.2, 7 days x1.3, 14 days x1.5. A broken run is stated once, calmly, by the screen.
  Confirmed holidays freeze the streak. An exam window does not establish an individual student's exam day.
- OUT-03: ticking an outside step records "you said so" in p1_outside. OUT-04 records the graded result in
  p1_outside_checks as evidence about the step.
"""

from __future__ import annotations

import math

from prototype.api import db

PASS = 60.0  # raw score (0-100) that counts as a passed check
MULT = ((14, 1.5), (7, 1.3), (3, 1.2))

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_outside (
  student_id text NOT NULL,
  skill text NOT NULL,
  day double precision NOT NULL,
  PRIMARY KEY (student_id, skill)
);
-- 'student': ticked in the app; 'profile': a skill claim in the seed profile (prior, self-declared, never checked)
ALTER TABLE p1_outside ADD COLUMN IF NOT EXISTS source text NOT NULL DEFAULT 'student';
-- a seed profile's earlier diagnostic on an outside skill (a real check the student took, not a live one): a strong
-- one at the live proof bar counts as checked; below it, weak evidence only
CREATE TABLE IF NOT EXISTS p1_outside_diagnostic (
  student_id text NOT NULL,
  skill text NOT NULL,
  score double precision NOT NULL,
  strong boolean NOT NULL,
  as_of text,
  PRIMARY KEY (student_id, skill)
);
"""


def _question(item_id: str) -> str:
    try:
        from prototype.api import kg_read

        return kg_read.question_id(item_id)
    except Exception:  # noqa: BLE001 - an id the reader doesn't know still pays once by its own id
        return item_id


def weight_tier(w: float) -> int:
    return 3 if w >= 1.0 else 2 if w >= 0.7 else 1


def multiplier(run: int) -> float:
    return next((m for d, m in MULT if run >= d), 1.0)


def _runs(days: set[int], upto: int, frozen: set[int] | None = None) -> dict[int, int]:
    """Day -> streak length on that day. A single missed day is forgiven once per 7 days (the weekly rest day)."""
    if frozen and days:
        # Frozen days do not consume the weekly rest allowance or add a proof day.
        first = min(days)
        elapsed = 0
        translated = {}
        for day in range(first, upto + 1):
            if day not in frozen or day in days:
                elapsed += 1
            translated[day] = elapsed
        active = {translated[day] for day in days if day in translated}
        compressed = _runs(active, elapsed)
        return {day: compressed.get(index, 0) for day, index in translated.items()}
    out, run, last, rest_used_at = {}, 0, None, -99
    for d in range(min(days, default=upto), upto + 1):
        if d in days:
            if last is None or d - last == 1:
                run += 1
            elif d - last == 2 and d - rest_used_at >= 7:
                run, rest_used_at = run + 1, d
            else:
                run = 1
            last = d
        out[d] = run if last is not None and d - last <= 1 else 0
    return out


def compute(w, sid: str, since_event: int | None = None) -> dict:
    """`since_event`: also report `earned`, the points from events after that id (one pass, for the finish screen)."""
    events = sorted(w.store.events(sid), key=lambda e: e.timestamp_days)
    today = int(math.floor(w.clock(sid)))
    goal = w.kg.goals.get(w.profile(sid).goal_id)
    weights = goal.weights if goal else {}
    passed = [e for e in events if e.raw_score >= PASS and getattr(e, "assessment_edit", None) is None]
    days = {int(math.floor(e.timestamp_days)) for e in passed}
    upto = max([today, *days]) if days else today
    freeze_lookup = getattr(w, "calendar_frozen", None)
    frozen = freeze_lookup(sid, min(days), upto) if days and freeze_lookup else set()
    runs = _runs(days, upto, frozen)
    paid, points, by_day, earned = set(), 0, {}, 0
    for e in passed:
        d = int(math.floor(e.timestamp_days))
        by_day[d] = by_day.get(d, 0) + 1
        q = _question(e.item_id)  # an exercise and a quiz can wrap one question: it pays once (PTS-05)
        if q in paid:
            continue
        paid.add(q)
        base = 10 * weight_tier(weights.get(e.node_id, 0.4)) * (0.5 if e.attempts > 1 else 1.0)
        got = round(base * multiplier(runs.get(d, 1)))
        points += got
        if since_event is not None and getattr(e, "event_id", 0) > since_event:
            earned += got
    run_now = runs.get(today, 0) or runs.get(today - 1, 0)
    longest = max(runs.values(), default=0)
    week0 = (today // 7) * 7
    out = {
        "points": points,
        "streak": run_now,
        "longest": longest,
        "multiplier": multiplier(run_now),
        "studied_today": today in days,
        "broken": bool(days) and run_now == 0 and longest > 0,
        "heatmap": [{"day": d, "checks": by_day.get(d, 0)} for d in range(max(0, today - 27), today + 1)],
        "this_week": {"checks": sum(v for d, v in by_day.items() if d >= week0),
                      "topics": len({e.node_id for e in passed if e.timestamp_days >= week0})},
    }
    return out | ({"earned": earned} if since_event is not None else {})


def outside_status(sid: str) -> tuple[set[str], set[str]]:
    """Outside skills claimed and checked, respectively. Checked: a passed return check, or a strong-source diagnostic
    at the live proof bar (outside_diagnostics says which, for the label)."""
    with db.cursor() as cur:
        cur.execute(
            "SELECT skill, false AS checked FROM p1_outside WHERE student_id = %s "
            "UNION ALL SELECT skill, true FROM p1_outside_checks WHERE student_id = %s AND correct",
            (sid, sid),
        )
        claimed, checked = set(), set()
        for row in cur.fetchall():
            (checked if row["checked"] else claimed).add(row["skill"])
    checked |= {s for s, d in outside_diagnostics(sid).items() if d["proves"]}
    return claimed, checked


def outside_diagnostics(sid: str) -> dict[str, dict]:
    """skill -> {score (0-1), strong, as_of, proves} from the seed profile's earlier diagnostic."""
    from experiments.prototype_1_3 import diagnostic

    with db.cursor() as cur:
        cur.execute("SELECT skill, score, strong, as_of FROM p1_outside_diagnostic WHERE student_id = %s", (sid,))
        return {r["skill"]: {"score": r["score"], "strong": r["strong"], "as_of": r["as_of"],
                             "proves": bool(r["strong"]) and diagnostic.proves(r["score"])} for r in cur.fetchall()}


def seed_outside_diagnostic(sid: str, rows: dict[str, dict]) -> None:
    """skill -> {score, strong, as_of}: the seed profile's diagnostic on outside skills, written once at reset."""
    if not rows:
        return
    with db.cursor() as cur:
        cur.executemany(
            "INSERT INTO p1_outside_diagnostic (student_id, skill, score, strong, as_of) VALUES (%s,%s,%s,%s,%s) "
            "ON CONFLICT (student_id, skill) DO UPDATE SET score = EXCLUDED.score, strong = EXCLUDED.strong, "
            "as_of = EXCLUDED.as_of",
            [(sid, s, r["score"], r["strong"], r["as_of"]) for s, r in sorted(rows.items())])


def set_outside(sid: str, skill: str, done: bool, day: float) -> None:
    with db.cursor() as cur:
        if done:
            cur.execute("INSERT INTO p1_outside (student_id, skill, day) VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
                        (sid, skill, day))
        else:
            cur.execute("DELETE FROM p1_outside WHERE student_id = %s AND skill = %s", (sid, skill))


def seed_profile_claims(sid: str, skills: list[str]) -> None:
    """A seed profile's self-declared claims on outside skills: claimed (you said so), source 'profile', day 0."""
    if not skills:
        return
    with db.cursor() as cur:
        cur.executemany("INSERT INTO p1_outside (student_id, skill, day, source) VALUES (%s,%s,0,'profile') "
                        "ON CONFLICT DO NOTHING", [(sid, s) for s in skills])


def outside_steps(plan_week: dict, sid: str, day: float) -> list[dict]:
    """The week's outside steps, due at the week's end, with the claim and return-check result."""
    offered = plan_week.get("self_study", [])
    if not offered:
        return []
    claimed, checked = outside_status(sid)
    done = claimed | checked  # the legacy "done" tick remains usable by older clients
    due = (day // 7.0) * 7.0 + 7.0
    return [{**s, "done": s["skill"] in done, "due_day": due,
             "claimed": s["skill"] in claimed, "checked": s["skill"] in checked} for s in offered]
