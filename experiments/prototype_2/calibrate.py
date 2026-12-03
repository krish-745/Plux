"""Nightly question calibration (ARCHITECTURE.md section 12). Run as a batch job, never during answers:

    python -m experiments.prototype_2.calibrate        # needs DATABASE_URL

Each answer is a small match between a student and a question. A strong student failing a question says it is harder
than we thought; a weak student passing it says easier. Per question:

1. Start from its difficulty in the active version (or its frozen seed) and how unsure we are of it (seed: item_var0).
2. Take every answer logged since the last run. Each log row already holds the student's ability and uncertainty
   before that answer. The student's uncertainty lowers how much the answer can say about the question (the
   Glicko idea, on our scale: a_eff = a / sqrt(1 + pi a^2 var / 8)).
3. A fixed number of Newton steps on the question's difficulty: our 3PL likelihood times a Gaussian prior around its
   old value. Unsure questions move a lot, sure ones barely; never more than item_max_shift in one run.
   Questions get no time noise: a question does not change, only our knowledge of it.
4. Anchor: shift every question by the same amount so the bank's mean difference from the seeds is zero. Questions
   move against each other, never all together, so a student's 0.8 means the same next week.
5. Save as a new numbered version and make it active. The engine reads it from its next start; every log row
   records which version it used, so replays stay exact.

Pure math in `item_update`; the database only in `run`.
"""

from __future__ import annotations

import json
import math
from collections import defaultdict
from dataclasses import dataclass

import psycopg

from experiments.prototype_2 import memory, store
from experiments.prototype_2.belief import EPS, sigmoid
from experiments.prototype_2.config import Config


@dataclass(frozen=True)
class Answer:
    theta: float  # the student's ability just before the answer
    var: float  # the student's uncertainty then, forgetting and process noise included
    y: float
    w: float
    a: float
    c: float


def item_update(b0: float, var0: float, answers: list[Answer], cfg: Config) -> tuple[float, float]:
    """The question's new (difficulty, uncertainty) from its prior and a batch of answers. Order-independent."""
    def grad_info(b: float) -> tuple[float, float]:
        g = info = 0.0
        for x in answers:
            a_eff = x.a / math.sqrt(1 + math.pi * x.a * x.a * x.var / 8)
            L = sigmoid(a_eff * (x.theta - b))
            P = x.c + (1 - x.c) * L
            denom = max(P * (1 - P), EPS)
            slope = -(1 - x.c) * a_eff * L * (1 - L)  # dP/db: a harder question lowers the chance of a right answer
            g += x.w * (x.y - P) * slope / denom
            info += x.w * slope * slope / denom
        return g, info

    b = b0
    for _ in range(cfg.item_newton_steps):
        g, info = grad_info(b)
        b += (g - (b - b0) / var0) / (1 / var0 + info)
        b = min(max(b, b0 - cfg.item_max_shift), b0 + cfg.item_max_shift)
    return b, 1 / (1 / var0 + grad_info(b)[1])


def anchor(rows: dict[str, tuple[float, float, int]], seeds: dict[str, float]) -> tuple[dict, float]:
    """Shift every question equally so the mean of (b - seed) over the whole bank is zero."""
    shift = sum(b - seeds[q] for q, (b, _, _) in rows.items()) / len(rows)
    return {q: (b - shift, v, n) for q, (b, v, n) in rows.items()}, shift


def run(conn: psycopg.Connection) -> dict:
    store.migrate(conn)
    with conn.transaction():
        # Wait for answer writers before choosing the watermark. Serialize nightly runs in this schema.
        conn.execute("SELECT pg_advisory_xact_lock(hashtext('funda.engine2.calibration:' || current_schema()))")
        conn.execute("LOCK TABLE p2_answer_log IN SHARE MODE")
        return _calibrate(conn)


def _calibrate(conn: psycopg.Connection) -> dict:
    cfg = store.active_config(conn)[1]
    store.seed_items(conn, cfg)
    version = store.active_items(conn)
    current, meta = store.item_version(conn, version)
    after = int(meta.get("through_log_id", 0))
    rows = store.calibration_rows(conn, after)
    if not rows:
        return {"action": "skipped", "reason": "no new answers", "version": version}

    configs: dict[int, Config] = {}
    by_q: dict[str, list[Answer]] = defaultdict(list)
    events: dict[str, set[str]] = defaultdict(set)
    for _, event_id, q, y, w, a, c, theta, var, recall, cv in rows:
        rc = configs.get(cv) or configs.setdefault(cv, store.config_version(conn, cv))
        v = min(rc.var_max, memory.var_eff(var, recall, rc) + rc.process_noise)
        by_q[q].append(Answer(theta, v, y, w, a, c))
        events[q].add(event_id)

    seeds = store.item_seeds(conn)
    new = {q: current.get(q, (seeds[q], cfg.item_var0, 0)) for q in seeds}  # the whole bank, so the anchor sees it
    moved = {}
    for q in sorted(by_q):
        b0, v0, n0 = new[q]
        b, v = item_update(b0, v0, by_q[q], cfg)
        new[q] = (b, v, n0 + len(events[q]))
        moved[q] = b - b0
    new, shift = anchor(new, seeds)
    out = {"from_version": version, "answers": sum(map(len, events.values())), "questions_updated": len(by_q),
           "anchor_shift": shift,
           "largest_move": max(moved.values(), key=abs), "through_log_id": rows[-1][0]}
    out["version"] = store.adopt_items(conn, [(q, b, v, n) for q, (b, v, n) in sorted(new.items())],
                                       {"source": "calibrate", **out})
    out["action"] = "adopted"
    return out


if __name__ == "__main__":
    with store.connect() as c:
        print(json.dumps(run(c), indent=1))
