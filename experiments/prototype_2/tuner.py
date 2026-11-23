"""Batch re-fit of the FSRS-6 weights from real reviews (ARCHITECTURE.md 5.7). Run as a job, never per answer:

    python -m experiments.prototype_2.tuner          # needs DATABASE_URL

1. Every FSRS review in p2_answer_log, grouped by (student, skill), in time order.
2. Students split by a stable hash: most fit, the rest are held out.
3. engine/fsrs.py fit_pooled fits the weights on the fit group, starting from the active set.
4. engine/fsrs.py adopt_if_better compares on the held-out group: the fit goes live (a new active row in
   p2_fsrs_params) only if it beats both the active weights and the review ladder.
   Cards a finished course started are left out (ONBOARDING.md 4.5).
5. Then each student's stability scale (engine/personal.py) is fitted against the weights now active.
Below `tune_min_reviews` reviews it does nothing.
"""

from __future__ import annotations

import hashlib
import json
import sys
from collections import defaultdict

import psycopg

from engine.fsrs import adopt_if_better, fit_pooled
from engine.personal import student_scale
from engine.review import Review
from experiments.prototype_2 import store


def held_out(student_id: str, share: float) -> bool:
    h = int(hashlib.sha256(student_id.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    return h < share


def histories(conn: psycopg.Connection) -> dict[str, list[list[Review]]]:
    """student -> that student's cards, each a time-ordered list of reviews. A card a finished course started
    (ONBOARDING.md 4.5) is left out: its first logged review is not the card's start, which FSRS's fit assumes."""
    cards: dict[tuple[str, str], list[Review]] = defaultdict(list)
    from_course: set[tuple[str, str]] = set()
    for student, skill, at, passed, grade, event_id, course in store.review_rows(conn):
        if course:
            from_course.add((student, skill))
        cards[(student, skill)].append(Review(at, passed, "answer", grade, event_id))
    for k in from_course:
        del cards[k]
    out: dict[str, list[list[Review]]] = defaultdict(list)
    for (student, _), h in sorted(cards.items()):
        out[student].append(h)
    return out


def tune(conn: psycopg.Connection) -> dict:
    store.migrate(conn)
    cfg = store.active_config(conn)[1]
    version, weights = store.active_fsrs(conn)
    by_student = histories(conn)
    n = sum(len(h) for hs in by_student.values() for h in hs)
    if n < cfg.tune_min_reviews:
        return {"action": "skipped", "reviews": n, "needed": cfg.tune_min_reviews}
    fit_h = [h for s, hs in by_student.items() if not held_out(s, cfg.tune_held_out_share) for h in hs]
    test_h = [h for s, hs in by_student.items() if held_out(s, cfg.tune_held_out_share) for h in hs]
    if not fit_h or not test_h:
        return {"action": "skipped", "reviews": n, "reason": "need students in both the fit and held-out groups"}
    fit = fit_pooled(fit_h, base=weights)
    verdict = adopt_if_better(fit["weights"], test_h, base=weights)
    result = {"reviews": n, "from_version": version, "verdict": verdict, "edge": fit["edge"]}
    if verdict["adopt"]:
        result["new_version"] = store.adopt_fsrs(conn, list(fit["weights"]), {"source": "tuner", "from": version,
                                                                             "reviews": n, "verdict": verdict})
        weights = tuple(fit["weights"])
    with conn.transaction():
        for student, hs in by_student.items():
            store.set_student_scale(conn, student, student_scale(hs, weights))
    result["action"] = "adopted" if verdict["adopt"] else "kept"
    return result


if __name__ == "__main__":
    with store.connect() as c:
        print(json.dumps(tune(c), indent=1, default=str))
    sys.exit(0)
