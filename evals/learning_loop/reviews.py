"""Deterministic review clock and return slice over the prototype engine.

Run with ``PYTHONPATH=. python -m evals.learning_loop.reviews`` to emit JSON that
can be attached to a longer journey report or consumed by a CLI.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from engine import card_state, next_step, schedule_review
from engine.cards import Graph, load_card_map
from engine.review import LADDER_DAYS
from engine.types import Evidence, Journey, StudentSnapshot

DATA = Path(__file__).resolve().parents[2] / "engine" / "data"
PROOF_AT = datetime(2026, 11, 1, 9, 0)
MINUTES = 20


def _prototype():
    graph = Graph.from_graph_json(json.loads((DATA / "graph.sample.json").read_text()))
    cmap = load_card_map(DATA / "cards.sample.json", graph)
    card = cmap.cards["arrays"]
    leaves = sorted(card.leaves)
    evidence = (
        Evidence("proof-1", leaves[0], True, "strong", PROOF_AT, item_id="item-1"),
        Evidence("proof-2", leaves[1], True, "strong", PROOF_AT + timedelta(hours=1),
                 item_id="item-2", unseen=True, alone=True),
    )
    return cmap, card, evidence


def _snapshot(evidence: tuple[Evidence, ...], due: datetime, now: datetime) -> StudentSnapshot:
    return StudentSnapshot("review-clock-eval", (Journey("sde", lead=True),), evidence,
                           {"arrays": due}, now)


def _step(step) -> dict[str, Any]:
    return {"kind": step.kind, "card_id": step.card_id, "minutes": step.minutes,
            "support": step.support, "reason": step.reason, "facts": step.facts}


def evaluate_review_slice() -> dict[str, Any]:
    """Compare steady reviews and missed return from the same proven evidence.

    The returned document is stable JSON data: no database, random input, network,
    wall clock, or mutation of the shared evidence fixture is involved.
    """
    cmap, card, base = _prototype()
    first_due = schedule_review(card, base)
    assert first_due is not None

    def plan(evidence: tuple[Evidence, ...], now: datetime) -> dict[str, Any]:
        due = schedule_review(card, evidence)
        assert due is not None
        snap = _snapshot(evidence, due, now)
        step = next_step(snap, MINUTES, cmap)
        state = card_state(card, evidence, review_due=due <= now)
        return {"now": now.isoformat(), "next_review": due.isoformat(), "proof": state.proof,
                "readiness_value": state.value, "next_plan": _step(step)}

    boundaries = {}
    for key, offset in (("before", -timedelta(seconds=1)), ("at", timedelta(0)),
                        ("after", timedelta(seconds=1))):
        now = first_due + offset
        row = plan(base, now)
        # Repeat a read to make idempotence part of the artifact, not just a test detail.
        row["repeat_read_identical"] = row == plan(base, now)
        boundaries[key] = row

    before_return = plan(base, first_due - timedelta(seconds=1))
    after_return = plan(base, first_due + timedelta(days=21))
    plan_read_refresh = {
        "model": "stateless_engine_recompute",
        "previous_read": before_return["next_plan"],
        "refreshed_read": after_return["next_plan"],
        "changed": before_return["next_plan"] != after_return["next_plan"],
        "evidence_unchanged": [e.id for e in base] == [e.id for e in _prototype()[2]],
        "proof_before": before_return["proof"],
        "proof_after": after_return["proof"],
        "repeat_refreshed_read_identical": after_return == plan(base, first_due + timedelta(days=21)),
    }

    budget_sweep = []
    for available in (5, 10, 20):
        step = next_step(_snapshot(base, first_due, first_due), available, cmap)
        budget_sweep.append({"minutes_available": available, "next_plan": _step(step)})

    steady: list[dict[str, Any]] = []
    evidence = base
    for index, interval in enumerate(LADDER_DAYS[:4]):
        due = schedule_review(card, evidence)
        assert due is not None
        step = next_step(_snapshot(evidence, due, due), MINUTES, cmap)
        review = Evidence(f"steady-pass-{index + 1}", sorted(card.leaves)[0], True, "strong", due,
                          item_id=f"review-item-{index + 1}", kind="review")
        evidence = (*evidence, review)
        next_due = schedule_review(card, evidence)
        assert next_due is not None
        steady.append({"review_at": due.isoformat(), "plan": _step(step),
                       "ladder_interval_days": interval,
                       "next_review": next_due.isoformat(),
                       "proof_after_review": card_state(card, evidence).proof,
                       "rung_after_review": LADDER_DAYS.index((next_due - due).days)
                       if (next_due - due).days in LADDER_DAYS else None})

    # Miss one due cycle: a read at return still offers the unchanged overdue review.
    missed_now = first_due + timedelta(days=21)
    missed = plan(base, missed_now)
    missed["late_days"] = (missed_now - first_due).days
    missed["evidence_count_unchanged"] = len(base) == len(_prototype()[2])
    missed["proof_without_review"] = card_state(card, base).proof

    # A failed assessed review restarts the schedule at one day and removes current proof
    # because the returned failed assessment is actual new evidence.
    failed_review = Evidence("failed-return", sorted(card.leaves)[0], False, "strong", missed_now,
                             item_id="return-item", kind="review")
    failed_evidence = (*base, failed_review)
    failed_due = schedule_review(card, failed_evidence)
    assert failed_due is not None
    failed = {"review_at": missed_now.isoformat(),
              "plan_before_answer": missed["next_plan"],
              "proof_after_failed_assessment": card_state(card, failed_evidence).proof,
              "failing_leaves": list(card_state(card, failed_evidence).failing_leaves),
              "next_review": failed_due.isoformat(),
              "next_plan": _step(next_step(_snapshot(failed_evidence, failed_due, missed_now), MINUTES, cmap))}

    return {"slice": "review_clock_return", "version": 1,
            "fixture": {"proven_card": card.id, "proof_evidence_ids": [e.id for e in base],
                        "proof_at": PROOF_AT.isoformat(), "first_due": first_due.isoformat(),
                        "minutes_available": MINUTES},
            "due_boundaries": boundaries, "plan_read_refresh": plan_read_refresh,
            "available_time_sweep": budget_sweep,
            "steady_schedule": steady,
            "missed_return": missed, "failed_return": failed}


def main() -> None:
    print(json.dumps(evaluate_review_slice(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
