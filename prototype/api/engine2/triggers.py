"""Shadow checks record the inputs used to decide each action."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from math import log
from statistics import mean, stdev

from psycopg.types.json import Jsonb

K, H = .1, 1.5


@dataclass(frozen=True)
class Inputs:
    at: datetime
    event_id: str | None = None
    p: float | None = None
    y: float | None = None
    cusum: float = 0.0
    in_plan: bool = False
    ladder_recall: float | None = None
    last_answer_at: datetime | None = None
    exam_week: bool = False
    planned_pause: bool = False
    slow_z: tuple[float, ...] = ()
    risk: tuple[float, ...] = ()
    exam_at: datetime | None = None
    review_due_at: datetime | None = None
    misconception: bool = False
    time_residual: float | None = None


@dataclass(frozen=True)
class Check:
    name: str
    inputs: dict
    action: str | None


def evaluate(i: Inputs) -> list[Check]:
    suppressed = i.exam_week or i.planned_pause

    def check(name: str, inputs: dict, fires: bool, action: str) -> Check:
        return Check(name, {**inputs, "event_id": i.event_id, "suppressed": suppressed},
                     action if fires and not suppressed else None)

    s = i.cusum
    if not suppressed and i.p is not None and i.y is not None:
        s = max(0, s + (i.p - i.y) - K)
    gap = (i.at - i.last_answer_at) / timedelta(days=1) if i.last_answer_at is not None else None
    to_exam = (i.exam_at - i.at) / timedelta(days=1) if i.exam_at is not None else None
    due = i.review_due_at is not None and i.review_due_at <= i.at
    return [
        check("surprise", {"p": i.p, "y": i.y, "previous_s": i.cusum, "s": s, "k": K, "h": H},
              i.cusum <= H < s, "mini_check_3"),
        check("forgetting", {"in_plan": i.in_plan, "ladder_recall": i.ladder_recall, "threshold": .85},
              i.in_plan and i.ladder_recall is not None and i.ladder_recall < .85, "mini_check_3"),
        check("long_gap", {"gap_days": gap, "threshold_days": 21},
              gap is not None and gap >= 21, "mini_check_3"),
        check("slow_but_right", {"z": list(i.slow_z[-5:]), "threshold_sd": 1.5, "min_slow": 3,
                                 "time_residual": i.time_residual, "at": i.at.isoformat()},
              sum(z > 1.5 for z in i.slow_z[-5:]) >= 3, "offer_untimed_practice"),
        check("drifting_away", {"risk": list(i.risk[-2:]), "threshold": .6},
              len(i.risk) >= 2 and min(i.risk[-2:]) > .6, "offer_shorter_practice"),
        check("exam_coming", {"days_to_exam": to_exam, "threshold_days": 21, "in_plan": i.in_plan},
              i.in_plan and to_exam is not None and 0 <= to_exam <= 21, "offer_exam_practice"),
        check("review_due", {"due_at": i.review_due_at.isoformat() if i.review_due_at else None,
                             "at": i.at.isoformat()}, due, "offer_review"),
        check("misconception", {"sure_and_wrong": i.misconception, "delay_days": 1},
              i.misconception, "review_in_1_day"),
    ]


def record(conn, student: str, unit: str, inputs: Inputs) -> None:
    with conn.cursor() as cursor:
        cursor.executemany(
            """INSERT INTO p2_trigger_log (student_id, trigger, unit_id, inputs, fired_at, action)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            [(student, c.name, unit, Jsonb(c.inputs), inputs.at if c.action else None, c.action)
             for c in evaluate(inputs)],
        )


def history(conn, student: str, unit: str, event, row: dict) -> dict:
    surprise = conn.execute(
        """SELECT inputs FROM p2_trigger_log WHERE student_id = %s AND unit_id = %s AND trigger = 'surprise'
           ORDER BY id DESC LIMIT 1""", (student, unit),
    ).fetchone()
    recent = conn.execute(
        """SELECT inputs FROM p2_trigger_log WHERE student_id = %s AND unit_id = %s
           AND trigger = 'slow_but_right' ORDER BY id DESC LIMIT 30""", (student, unit),
    ).fetchall()
    past = recent[0][0] if recent else {}
    residuals = [r["time_residual"] for (r,) in recent if r["time_residual"] is not None and not r["suppressed"]]
    residual = None
    z = tuple(past.get("z", ()))
    if event.correct and row["weight"] > 0 and event.time_spent_s and event.expected_time_s:
        residual = log(event.time_spent_s / event.expected_time_s)
        if len(residuals) >= 5:
            sd = stdev(residuals)
            z = (*z[-4:], (residual - mean(residuals)) / sd if sd > 0 else 0.0)
    previous_s = surprise[0]["s"] if surprise else 0.0
    return {"cusum": previous_s if previous_s <= H else 0.0, "slow_z": z, "time_residual": residual,
            "last_answer_at": datetime.fromisoformat(past["at"]) if "at" in past else None}
