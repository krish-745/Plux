"""T166's economy projection and shop ledger."""

from __future__ import annotations

import math
from bisect import bisect_left
from collections import Counter, defaultdict, deque
from dataclasses import dataclass

from fastapi import APIRouter, HTTPException

from experiments.prototype_1_3 import kt_engine
from experiments.prototype_1_3.schemas import EvidenceEvent
from prototype.api import db, flags, kg_read, progress
from prototype.api.config import get_challenge_settings
from prototype.api.engine import world

router = APIRouter(prefix="/api/students/{sid}/rewards")

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_reward_purchases (
  id bigserial PRIMARY KEY,
  student_id text NOT NULL,
  item text NOT NULL,
  price integer NOT NULL CHECK (price > 0),
  day double precision NOT NULL CHECK (day >= 0)
);
CREATE INDEX IF NOT EXISTS p1_reward_purchases_student ON p1_reward_purchases (student_id, id);
"""

STAMPS = ("First try", "Clutch", "Level up", "Called it", "Beat your ghost", "Week kept", "Comeback")
WEEK_TARGET = 4
STOP_BUDGET_MINUTES = 30  # Matches the default sitting in views.today.
SHOP = (
    {"id": "hint", "t": "A hint on an optional card", "price": 15, "icon": "bulb",
     "limit": "Hints on cards your goal needs stay free"},
    {"id": "second-look", "t": "A second look: 48 more hours on a quest", "price": 40, "icon": "clock",
     "limit": "Quests only"},
    {"id": "pack", "t": "An extra bronze pack", "price": 150, "icon": "pack", "limit": "One a week"},
    {"id": "freeze", "t": "A streak freeze", "price": 200, "icon": "flame", "limit": "Hold at most 2"},
    {"id": "character", "t": "Another role-play character", "price": 500, "icon": "mic"},
    {"id": "theme", "t": "A Board theme or something for Plux to wear", "price": 300, "icon": "spark"},
)
ITEMS = {item["id"]: item for item in SHOP}


def tier_of(total: int) -> dict:
    total = max(0, total)
    tier = min(10, math.isqrt(total // 100))
    stars = (total - 10_000) // 2_000 if tier == 10 else 0
    start = 100 * tier**2 + 2_000 * stars
    end = 100 * (tier + 1)**2 if tier < 10 else start + 2_000
    return {"tier": tier, "stars": stars, "next": end, "to_next": end - total,
            "part": (total - start) / (end - start)}


def week_streak(days: set[int], today: int, target: int = WEEK_TARGET) -> dict:
    """Restore the old count after two proof-days in the three days following a break.

    The prototype clock has no calendar origin, so repair months are 30-day student-clock buckets.
    """
    days = {d for d in days if d <= today}
    proof_by_week = Counter(d // 7 for d in days)
    this_week = today // 7
    streak = kept = 0
    repaired, used_months = [], set()
    for week in range(min(proof_by_week, default=this_week), this_week + 1):
        if proof_by_week[week] >= target:
            kept += 1
            streak += 1
        elif week < this_week and streak:
            boundary = (week + 1) * 7
            window = sorted(days & {boundary, boundary + 1, boundary + 2})
            month = window[1] // 30 if len(window) >= 2 else None
            if month is not None and month not in used_months:
                repaired.append(week)
                used_months.add(month)
            else:
                streak = 0
    return {"streak": streak, "kept_weeks": kept, "repaired_weeks": repaired,
            "repair_available": today // 30 not in used_months,
            "this_week": {"proof_days": proof_by_week[this_week], "target": target,
                          "kept": proof_by_week[this_week] >= target}}


def _study_gap(previous: int, current: int) -> int:
    """Count days since the last proof on the student-clock Monday-Friday schedule."""
    start_week, start_day = divmod(previous, 7)
    end_week, end_day = divmod(current, 7)
    return (end_week - start_week) * 5 + min(end_day, 4) - min(start_day, 4)


def lapse_line(days: list[int], target: int = WEEK_TARGET) -> int:
    recent = sorted(set(days))[-10:]
    gaps = sorted(_study_gap(a, b) for a, b in zip(recent, recent[1:]))
    long_gap = gaps[-2] if len(gaps) >= 5 else math.ceil(7 / target)
    return min(10, max(3, long_gap + 2))


def _weekly_lapse_line(days: list[int], day: int, target: int) -> int:
    end = bisect_left(days, day - day % 7)
    return lapse_line(days[max(0, end - 10):end], target)


def momentum(proof_days: int) -> float:
    return 1 + min(4, max(0, proof_days - 1)) / 10


def comebacks(days: list[int], target: int = WEEK_TARGET) -> list[dict]:
    days = sorted(set(days))
    returns = []
    for i, day in enumerate(days[1:], 1):
        prior = days[i - 1]
        if returns and day - returns[-1]["day"] < 7:
            continue
        if _study_gap(prior, day) < _weekly_lapse_line(days, day, target):
            continue
        if returns and i - returns[-1]["day_index"] <= 3:
            old_momentum = returns[-1]["momentum_cap"]
        else:
            old_momentum = momentum(sum(d >= prior - 6 for d in days[max(0, i - 7):i]))
        returns.append({"day": day, "day_index": i, "momentum_cap": old_momentum})
    return returns


def pass_points(weight: int, probability: float, strength: float, pace: float) -> int:
    return round(10 * weight * (2 - min(0.95, max(0.2, probability))) * strength * pace)


@dataclass(frozen=True)
class Check:
    day: int
    question: str
    node: str
    passed: bool
    probability: float
    strength: float
    level_up: bool = False
    called_it: bool = False
    review_held: bool = False
    unhinted: bool = False
    past_stop: bool = False


def cant_buy(item: str, wallet: int, purchases: list[dict], day: float) -> str | None:
    if item not in ITEMS:
        return "unknown_item"
    if item == "freeze" and sum(p["item"] == item for p in purchases) >= 2:
        return "holding_max"
    if item == "pack" and any(p["item"] == item and p["day"] // 7 == day // 7 for p in purchases):
        return "weekly_limit"
    if wallet < ITEMS[item]["price"]:
        return "short"
    return None


def evaluate(
    checks: list[Check], today: int, weights: dict[str, float], purchases: list[dict],
    target: int = WEEK_TARGET,
) -> dict:
    checks = [c for c in checks if c.day <= today]
    days = sorted({c.day for c in checks if c.passed})
    streak = week_streak(set(days), today, target)
    returns = comebacks(days, target)
    warm = {day: ret["momentum_cap"] for ret in returns
            for day in days[ret["day_index"]:ret["day_index"] + 3]}
    pace = {day: warm.get(day, momentum(sum(d >= day - 6 for d in days[max(0, i - 6):i + 1])))
            for i, day in enumerate(days)}
    stamps = dict.fromkeys(STAMPS, 0)
    stamps.update({"Week kept": streak["kept_weeks"], "Comeback": len(returns)})
    seen, paid, reviews, deck_days = set(), set(), set(), set()
    level_ups = 0
    total = 0
    for check in checks:
        first = check.question not in seen
        seen.add(check.question)
        if not check.passed:
            continue
        weight = progress.weight_tier(weights.get(check.node, 0.4))
        if check.question not in paid:
            paid.add(check.question)
            earned = pass_points(weight, check.probability, check.strength, pace[check.day])
            total += earned // 2 if check.past_stop else earned
            stamps["First try"] += int(first and check.unhinted)
            stamps["Clutch"] += int(check.probability < 0.35)
        review = (check.node, check.day)
        if check.review_held and review not in reviews:
            reviews.add(review)
            earned = 5 * weight
            total += earned // 2 if check.past_stop else earned
        if check.review_held and check.day not in deck_days:
            deck_days.add(check.day)
            total += 10
        if check.level_up:
            stamps["Level up"] += 1
            stamps["Called it"] += int(check.called_it)
            total += (25, 60, 120)[min(level_ups, 2)]
            level_ups += 1

    last_return = returns[-1] if returns else None
    left = max(0, 3 - (len(days) - last_return["day_index"])) if last_return else 0
    lapsed = bool(days) and _study_gap(days[-1], today) >= _weekly_lapse_line(days, today, target)
    wallet = total - sum(p["price"] for p in purchases)
    return {
        "stamps": stamps,
        "chalk": {"total": total, **tier_of(total)},
        "wallet": max(0, wallet),
        "streak": streak,
        "comeback": {
            "count": len(returns),
            "lapsed": lapsed,
            "last_day": last_return["day"] if last_return else None,
            "warm_start": {"proof_days_left": left, "momentum_cap": last_return["momentum_cap"]}
            if left and not lapsed else None,
        },
        "shop": [{**item, "blocked_reason": cant_buy(item["id"], wallet, purchases, today)} for item in SHOP],
        "bought": purchases,
    }


def challenge_awards(days: list[dict], today: int, review_deck_days: set[int] | None = None) -> int:
    """Pay recorded daily challenge completion and solved chocolate cards once per student-day."""
    total = 0
    review_deck_days = review_deck_days or set()
    challenge_deck_days = set()
    for row in days:
        if row["day"] > today:
            continue
        cards = row["cards"] or []
        results = row["results"] or {}
        if (cards and all(card["question_id"] in results for card in cards)
                and row["day"] not in review_deck_days and row["day"] not in challenge_deck_days):
            total += 10
            challenge_deck_days.add(row["day"])
        for card in cards:
            result = results.get(card["question_id"], {})
            if card.get("kind") == "chocolate" and result.get("correct") is True:
                total += 20 if result.get("hinted") is True else 40
    return total


def _hint_times(sid: str) -> dict[str, dict[int, float]]:
    """Earliest logged hint at each rung per question, including the full solution at rung 3."""
    with db.cursor() as cur:
        cur.execute(
            "SELECT data->>'item' AS item, (data->>'rung')::int AS rung, min(t_days) AS day "
            "FROM p1_events WHERE student_id=%s AND kind='hint_given' "
            "AND data->>'item' IS NOT NULL AND data->>'rung' IN ('1', '2', '3') GROUP BY 1, 2",
            (sid,),
        )
        hints: dict[str, dict[int, float]] = {}
        for row in cur.fetchall():
            question = kg_read.question_id(row["item"])
            times = hints.setdefault(question, {})
            rung, day = row["rung"], row["day"]
            times[rung] = min(times.get(rung, day), day)
        cur.execute(
            "SELECT question_id, min(day) AS day FROM p1_shown WHERE student_id=%s GROUP BY question_id", (sid,),
        )
        for row in cur.fetchall():
            times = hints.setdefault(row["question_id"], {})
            times[3] = min(times.get(3, math.inf), row["day"])
        return hints


def _ordinary_practice_budget(sid: str, events: list[EvidenceEvent], now: float) -> tuple[set[int], float]:
    """Return overtime evidence IDs and today's ordinary practice minutes."""
    with db.cursor() as cur:
        cur.execute(
            "SELECT t_days, data FROM p1_events WHERE student_id=%s AND kind='answer_given' "
            "AND data->>'correct' IN ('true', 'false') AND NOT data @> '{\"onboarding\":true}' "
            "ORDER BY t_days, id", (sid,),
        )
        submissions = defaultdict(deque)
        for row in cur.fetchall():
            data = row["data"]
            seconds = data.get("seconds")
            if type(seconds) in (int, float) and math.isfinite(seconds) and not data.get("shown"):
                signature = (data.get("item"), round(seconds / 60, 2), data["correct"])
                submissions[signature].append(row["t_days"])
    spent = Counter()
    overtime = set()
    for event in events:
        if event.signal_type not in ("diagnostic_quiz", "active_exercise") or event.timestamp_days > now:
            continue
        matches = submissions.get((event.item_id, event.time_spent_mins, event.raw_score == 100))
        if not matches:
            continue
        while matches and event.timestamp_days - matches[0] > 2.001:
            matches.popleft()
        if not matches:
            continue
        ticks = (event.timestamp_days - matches[0]) * 100
        # submit_block records the check at 0.01-day increments from the submission.
        if ticks < 0.999 or not math.isclose(ticks, round(ticks), abs_tol=1e-8):
            continue
        day = math.floor(matches.popleft())
        if spent[day] >= STOP_BUDGET_MINUTES * 100:
            overtime.add(event.event_id)
        spent[day] += round(event.time_spent_mins * 100)
    return overtime, spent[math.floor(now)] / 100


def compute(w, sid: str, purchases: list[dict]) -> dict:
    """Replay the live assessment function in memory to recover predictions and proven transitions."""
    now = w.clock(sid)
    today = math.floor(now)
    profile = w.profile(sid)
    goal = w.kg.goals.get(profile.goal_id)
    held = flags.held_questions(sid)
    events = w.store.events(sid)
    settings = get_challenge_settings()
    overtime, spent = _ordinary_practice_budget(sid, events, now) if events else (set(), 0.0)
    hints = _hint_times(sid) if events else {}
    states = w.store.priors(profile) if events else {}
    calib = w.store.calib
    checks, proven = [], set()
    for event in events:
        day = math.floor(event.timestamp_days)
        if event.timestamp_days > now:
            continue
        question = kg_read.question_id(event.item_id) if event.item_id else None
        if question in held:
            continue
        question_hints = hints.get(question, {})
        if question_hints.get(3, math.inf) <= event.timestamp_days:
            continue
        prev = states[event.node_id]
        new = states[event.node_id] = w.store._apply(prev, event, calib)
        if question is None or event.signal_type == "module_completion":
            continue
        passed = event.raw_score >= progress.PASS
        level_up = (
            passed and new.proficiency_demonstrated
            and not prev.proficiency_demonstrated and event.node_id not in proven
        )
        if level_up:
            proven.add(event.node_id)
        unhinted = event.attempts == 1 and all(t > event.timestamp_days for t in question_hints.values())
        strong = unhinted and (event.proof.strong if event.proof else True)
        checks.append(Check(
            day, question, event.node_id, passed,
            kt_engine.sigmoid(prev.elo_theta + calib.item_difficulty.get(event.item_id, 0.0)),
            1.0 if strong else 0.5,
            level_up=level_up,
            called_it=event.node_id in profile.self_declared_skills,
            review_held=new.review_k > prev.review_k,
            unhinted=unhinted,
            past_stop=settings.stop_half and event.event_id in overtime,
        ))
    result = evaluate(checks, today, goal.weights if goal else {}, purchases)
    with db.cursor() as cur:
        cur.execute("SELECT day, cards, results FROM p1_challenge_days WHERE student_id=%s AND day<=%s",
                    (sid, today))
        review_deck_days = {check.day for check in checks if check.review_held}
        result["chalk"]["total"] += challenge_awards(cur.fetchall(), today, review_deck_days)
    result["chalk"].update(tier_of(result["chalk"]["total"]))
    result["wallet"] = max(0, result["chalk"]["total"] - sum(p["price"] for p in purchases))
    result["shop"] = [{**item, "blocked_reason": cant_buy(item["id"], result["wallet"], purchases, now)}
                       for item in SHOP]
    past_stop = spent >= STOP_BUDGET_MINUTES
    result["stop_line"] = {"past": past_stop, "spent_minutes": spent, "budget_minutes": STOP_BUDGET_MINUTES,
                           "ordinary_points_halved": settings.stop_half and past_stop}
    if settings.ghost_run:
        with db.cursor() as cur:
            cur.execute(
                "SELECT count(*) AS stamps FROM p1_challenge_ghosts WHERE student_id=%s AND day<=%s "
                "AND (result->>'beat_ghost')::boolean", (sid, today),
            )
            result["stamps"]["Beat your ghost"] = cur.fetchone()["stamps"]
    return result


def lock_purchases(cur, sid: str) -> None:
    """Serialize same-student buys across database connections."""
    cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (f"p1_reward_purchases:{sid}",))


def _purchases(cur, sid: str) -> list[dict]:
    cur.execute("SELECT item, price, day FROM p1_reward_purchases WHERE student_id=%s ORDER BY id", (sid,))
    return cur.fetchall()


def _require_student(w, sid: str) -> None:
    if sid not in w.student_ids:
        raise HTTPException(404, f"unknown student {sid}")


@router.get("")
def get_rewards(sid: str) -> dict:
    w = world()
    with w.lock, db.cursor() as cur:
        _require_student(w, sid)
        return compute(w, sid, _purchases(cur, sid))


@router.post("/shop/{item}")
def buy(sid: str, item: str) -> dict:
    w = world()
    with w.lock, db.cursor() as cur, cur.connection.transaction():
        _require_student(w, sid)
        lock_purchases(cur, sid)
        day = w.clock(sid)
        purchases = _purchases(cur, sid)
        result = compute(w, sid, purchases)
        reason = cant_buy(item, result["wallet"], purchases, day)
        if reason:
            raise HTTPException(404 if reason == "unknown_item" else 409, {"reason": reason})
        purchase = {"item": item, "price": ITEMS[item]["price"], "day": day}
        cur.execute(
            "INSERT INTO p1_reward_purchases (student_id, item, price, day) VALUES (%s, %s, %s, %s)",
            (sid, item, purchase["price"], day),
        )
        purchases.append(purchase)
        result["wallet"] -= purchase["price"]
        for entry in result["shop"]:
            entry["blocked_reason"] = cant_buy(entry["id"], result["wallet"], purchases, day)
        return result
