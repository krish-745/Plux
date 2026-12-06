"""Read-only behaviour summary for one learner: the facts a tutor or planner shows.

Pure: takes the learner's answer-log rows and CoreLoop.states() output, touches no store and no clock.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime

PRACTICE_MODES = ("practice", "confirm")  # the learning flow; review checks are counted apart
RECENT_WINDOW = 6  # "missed N of the last 6" looks at a skill's last 6 answers
MISS_LIMIT = 3
STUCK_WINDOW = 4  # matches the wording of view["stuck"]: no progress in the last 4


def _dt(v):
    return datetime.fromisoformat(v) if isinstance(v, str) else v


def _share(hits: int, total: int) -> float | None:
    return round(hits / total, 3) if total else None


def _minutes(ms: float) -> float:
    return round(ms / 60000, 1)


def behaviour_summary(rows: list[dict], views: list[dict], now: datetime) -> dict:
    rows = sorted(rows, key=lambda r: _dt(r["at"]))
    by_skill: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_skill[r["skill_id"]].append(r)
    view_by = {v["skill_id"]: v for v in views}
    graded = [r for r in rows if r.get("first_correct") is not None]
    last = _dt(rows[-1]["at"]) if rows else None
    totals = {
        "answers": len(rows),
        "practice_answers": sum(r["mode"] in PRACTICE_MODES for r in rows),
        "first_try_right_share": _share(sum(bool(r["first_correct"]) for r in graded), len(graded)),
        "hint_share": _share(sum(bool(r.get("hints")) or bool(r.get("revealed")) for r in rows), len(rows)),
        "rapid_guess_share": _share(sum(bool(r.get("rapid_guess", False)) for r in rows), len(rows)),
        "active_minutes": _minutes(sum(r.get("active_ms") or 0 for r in rows)),
        "days_active": len({_dt(r["at"]).date() for r in rows}),
        "days_since_last_answer": (now - last).days if last else None,
    }

    per_skill, missed = [], []
    for sid in sorted(set(by_skill) | set(view_by)):
        srows = by_skill.get(sid, [])
        view = view_by.get(sid, {})
        sg = [r for r in srows if r.get("first_correct") is not None]
        lapses, stuck = view.get("lapses", 0), bool(view.get("stuck", False))
        per_skill.append({
            "skill_id": sid, "status": view.get("status"), "attempts": len(srows),
            "first_try_right_share": _share(sum(bool(r["first_correct"]) for r in sg), len(sg)),
            "minutes": _minutes(sum(r.get("active_ms") or 0 for r in srows)),
            "lapses": lapses, "stuck": stuck,
        })

        recent = srows[-RECENT_WINDOW:]
        misses = sum(r.get("first_correct") is False for r in recent)
        reasons = []
        if misses >= MISS_LIMIT:
            reasons.append(f"missed {misses} of the last {len(recent)}")
        if lapses >= 1:
            reasons.append("forgot after proving it once" if lapses == 1 else f"forgot after proving it {lapses} times")
        if stuck:
            reasons.append(f"stuck: no progress in the last {STUCK_WINDOW}")
        if reasons:
            severity = misses + 2 * lapses + 2 * stuck
            item = {"skill_id": sid, "status": view.get("status"), "reason": "; ".join(reasons)}
            missed.append((-severity, sid, item))
    repeatedly_missed = [item for _, _, item in sorted(missed, key=lambda t: (t[0], t[1]))]

    qs, mins = [], []
    for v in views:
        if v.get("status") != "proven" or not v.get("proven_at"):
            continue
        cut = _dt(v["proven_at"])
        upto = [r for r in by_skill.get(v["skill_id"], []) if _dt(r["at"]) <= cut]  # includes the proving answer
        qs.append(sum(r["mode"] in PRACTICE_MODES for r in upto))
        mins.append(sum(r.get("active_ms") or 0 for r in upto) / 60000)
    pace = {"questions_to_prove": round(sum(qs) / len(qs), 1) if qs else None,
            "minutes_to_prove": round(sum(mins) / len(mins), 1) if mins else None,
            "n_proven": len(qs)}

    return {"totals": totals, "per_skill": per_skill, "repeatedly_missed": repeatedly_missed, "pace": pace}
